"""Module to manage rest commands of Wiser hub"""

import asyncio
import enum
import json
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Callable, Optional
from urllib.parse import urlparse

import aiohttp
import aiohttp.client_exceptions
import aiohttp.http_exceptions

from . import _LOGGER
from .const import (
    DEFAULT_BOOST_DELTA,
    REST_RETRY_BACKOFF,
    REST_TIMEOUT,
    WISERHUBDOMAIN,
    WISERHUBSCHEDULES,
    WiserUnitsEnum,
)
from .exceptions import (
    WiserExtraConfigError,
    WiserHubAuthenticationError,
    WiserHubConnectionError,
    WiserHubResponseError,
    WiserHubRESTError,
)
from .helpers.extra_config import _WiserExtraConfig


@dataclass
class WiserAPIParams:
    """Class to hold default values"""

    passive_mode_increment: float = 0.5
    passive_mode_temperature_limiter_provider: Optional[Callable] = None
    passive_mode_lower_temp_provider: Optional[Callable] = None
    passive_mode_upper_temp_provider: Optional[Callable] = None
    stored_manual_target_temperature_alt_source: str = "current"
    boost_temp_delta: int = DEFAULT_BOOST_DELTA
    hw_climate_mode: bool = False
    opentherm_ever_connected: bool = False
    passive_mode_disable_when_away: bool = False
    away_mode_target_temperature: float = 5.0


# Connection info class
class _WiserConnectionInfo(object):
    def __init__(self):
        self.host: str | None = None
        self.secret: str | None = None
        self.port: int | None = None
        self.units = WiserUnitsEnum.metric
        self.extra_config_file: str | None = None
        self.enable_automations: bool = False
        self.require_https: bool = False
        self.https_fingerprint: str | None = None


# Enums
class WiserRestActionEnum(enum.Enum):
    """Enumeration of http methods"""

    GET = "get"
    POST = "post"
    PATCH = "patch"
    DELETE = "delete"


class _WiserRestController(object):
    """
    Class to handle getting data from and sending commands to a wiser hub
    """

    def __init__(
        self,
        timeout: Optional[float] = REST_TIMEOUT,
        wiser_connection_info: Optional[_WiserConnectionInfo] = None,
    ):
        self._wiser_connection_info = wiser_connection_info
        self._api_parameters = WiserAPIParams()
        self._timeout = aiohttp.ClientTimeout(total=timeout)
        self._hub_name = None
        self._extra_config_file = None
        self._extra_config: _WiserExtraConfig = None

        self._last_exception = None
        self._tls_verification: bool | aiohttp.Fingerprint = False
        if wiser_connection_info is not None:
            if wiser_connection_info.https_fingerprint is not None:
                fingerprint = wiser_connection_info.https_fingerprint.replace(":", "")
                if not re.fullmatch(r"[0-9a-fA-F]{64}", fingerprint):
                    raise ValueError("Expected a SHA-256 HTTPS certificate fingerprint")
                self._tls_verification = aiohttp.Fingerprint(bytes.fromhex(fingerprint))
            elif wiser_connection_info.require_https:
                self._tls_verification = True
        self.use_https = bool(self._tls_verification)

    def remove_control_characters(self, data: str):
        """Remove control charactwers from string."""
        return re.sub(r"[\x00-\x1f]", "", data)

    async def _do_hub_action(
        self,
        action: WiserRestActionEnum,
        url: str,
        data: object | None = None,
        raise_for_endpoint_error: bool = True,
    ):
        """Function to retry on response errors due to inconsistant isues reading from the hub."""
        http_version = aiohttp.HttpVersion11
        self._last_exception = None

        for i in range(5):
            if i > 0:
                await asyncio.sleep(REST_RETRY_BACKOFF[i])
            try:
                start_time = datetime.now()
                _LOGGER.debug(
                    "URL: %s, Attempt: %i, Http: %s",
                    url.format(
                        self._wiser_connection_info.host,
                        self._wiser_connection_info.port,
                    ),
                    i + 1,
                    http_version,
                )
                response = await self._execute_request(
                    action,
                    url,
                    data,
                    raise_for_endpoint_error,
                    http_version,
                )
                _LOGGER.debug(
                    "Request successful and took %ss",
                    (datetime.now() - start_time).total_seconds(),
                )

            except WiserHubRESTError as ex:
                # if json error try http1.1
                _LOGGER.debug("%s. Retrying in %.1fs", ex, REST_RETRY_BACKOFF[i])
                self._last_exception = ex
                http_version = aiohttp.HttpVersion11
            except WiserHubResponseError as ex:
                # If response error try http1.0
                _LOGGER.debug("%s. Retrying in %.1fs", ex, REST_RETRY_BACKOFF[i])
                self._last_exception = ex
                http_version = aiohttp.HttpVersion10
            except WiserHubConnectionError as ex:
                # Connection timed out or failed.  Try it again
                _LOGGER.debug("%s. Retrying in %.1fs", ex, REST_RETRY_BACKOFF[i])
                self._last_exception = ex
            except Exception as ex:
                # Unknown error
                _LOGGER.debug("%s. Retrying in %.1fs", ex, REST_RETRY_BACKOFF[i])
                self._last_exception = ex
            else:
                return response

        raise WiserHubConnectionError(self._last_exception)

    async def _execute_request(
        self,
        action: WiserRestActionEnum,
        url: str,
        data: object | None = None,
        raise_for_endpoint_error: bool = True,
        http_version=aiohttp.HttpVersion11,
    ):
        """Send request to hub and raise errors if fails.

        param url: url of hub rest api endpoint
        param patchData: json object containing command and values to set
        return: boolean
        """

        # Set correct http(s) prefix
        if self.use_https or self._tls_verification:
            port = self._wiser_connection_info.port
            url = "https://" + url.format(
                self._wiser_connection_info.host, 443 if port == 80 else port
            )
        else:
            url = "http://" + url.format(
                self._wiser_connection_info.host,
                self._wiser_connection_info.port,
            )

        kwargs = {}
        kwargs["headers"] = {
            "SECRET": self._wiser_connection_info.secret,
            "Accept-Encoding": "gzip, deflate, br",
            "Accept": "*/*",
            "User-Agent": "HomeAssistant",
        }

        if data is not None:
            kwargs["data"] = json.dumps(data, ensure_ascii=False).encode("utf8")
            kwargs["headers"].update(
                {
                    "Content-Type": "application/json",
                }
            )
        if self._timeout is not None:
            kwargs["timeout"] = self._timeout
        # Inspect redirects ourselves so an HTTPS redirect can change the
        # protocol without following a Location header that may contain the
        # hub's private address.
        kwargs["allow_redirects"] = False

        try:
            async with aiohttp.ClientSession(
                version=http_version,
                connector=aiohttp.TCPConnector(ssl=self._tls_verification),
            ) as session:
                async with session.request(action.value, url, **kwargs) as response:
                    await asyncio.sleep(0)
                    content = await response.read()
                    # aiohttp reports 3xx responses as ``ok``. Redirects must
                    # still be processed so an HTTP-to-HTTPS redirect is not
                    # parsed as a successful JSON response.
                    if not self._response_is_successful(response):
                        self._process_nok_response(
                            response,
                            url,
                            data,
                            raise_for_endpoint_error,
                            content.decode("utf-8", "ignore"),
                        )
                    else:
                        if len(content) > 0:
                            response = content.decode("utf-8", "ignore")
                            try:
                                return json.loads(
                                    self.remove_control_characters(response),
                                )
                            except json.decoder.JSONDecodeError as ex:
                                raise WiserHubRESTError(
                                    f"""JSON decoding error from {url}. Error is - {ex}.
                                    Data is - {content}""",
                                ) from ex
                        else:
                            return {}
                    return {}

        except asyncio.TimeoutError as ex:
            raise WiserHubConnectionError(
                f"Connection timeout trying to communicate with Wiser Hub "
                f"{self._wiser_connection_info.host} for url {url}"
            ) from ex
        except ConnectionResetError as ex:
            raise WiserHubConnectionError(
                f"Connection was reset by the hub during communication "
                f"{self._wiser_connection_info.host} for url {url}.  Error is {ex}"
            ) from ex
        except aiohttp.ClientResponseError as ex:
            raise WiserHubResponseError(
                f"Response error trying to communicate with Wiser Hub "
                f"{self._wiser_connection_info.host} for url {url}.  Error is {ex}"
            ) from ex
        except aiohttp.ClientConnectorError as ex:
            raise WiserHubConnectionError(
                f"Connection error trying to communicate with Wiser Hub "
                f"{self._wiser_connection_info.host} for url {url}.  Error is {ex}"
            ) from ex
        except (
            aiohttp.client_exceptions.ClientPayloadError,
            aiohttp.http_exceptions.TransferEncodingError,
        ) as ex:
            raise WiserHubConnectionError(
                f"Response payload incomplete error trying to communicate with Wiser Hub "
                f"{self._wiser_connection_info.host} for url {url}.  Error is {ex}"
            ) from ex

    @staticmethod
    def _response_is_successful(response: aiohttp.ClientResponse) -> bool:
        """Return whether a response can be handled as successful JSON."""
        return response.ok and not 300 <= response.status < 400

    @staticmethod
    def _response_requires_https(
        response: aiohttp.ClientResponse, response_body: str
    ) -> bool:
        """Return whether an HTTP response specifically requires HTTPS."""
        location = response.headers.get("Location", "")
        if 300 <= response.status < 400 and urlparse(location).scheme == "https":
            return True

        if response.status != 400:
            return False

        normalized_body = " ".join(response_body.lower().split())
        return bool(
            re.search(
                r"(?:plain )?http request (?:was )?sent to (?:an )?https port",
                normalized_body,
            )
        )

    def _process_nok_response(
        self,
        response: aiohttp.ClientResponse,
        url: str,
        data: dict,
        raise_for_endpoint_error: bool = True,
        response_body: str = "",
    ):
        status = response.status

        if not self.use_https and self._response_requires_https(
            response, response_body
        ):
            self.use_https = True
            raise WiserHubRESTError(
                f"Hub requires HTTPS for REST API requests to {url}"
            )

        if status == 400:
            _LOGGER.debug("400 error")
        if status == 401:
            raise WiserHubAuthenticationError(
                f"Error authenticating to Wiser Hub "
                f"{self._wiser_connection_info.host}. Check your secret key"
            )
        elif status == 404 and raise_for_endpoint_error:
            raise WiserHubRESTError(
                f"Rest endpoint not found on Wiser Hub "
                f"{self._wiser_connection_info.host} for url {url}"
            )
        elif status == 408:
            raise WiserHubConnectionError(
                f"Connection timed out trying to communicate with Wiser Hub "
                f"{self._wiser_connection_info.host} for url {url}"
            )
        elif raise_for_endpoint_error:
            raise WiserHubRESTError(
                f"Unknown error communicating with Wiser Hub "
                f"{self._wiser_connection_info.host} for url {url} with data {data}. "
                f"Error code is: {status}"
            )

    async def get_hub_data(self, url: str, raise_for_endpoint_error: bool = True):
        """Get data from hub"""
        return await self._do_hub_action(
            WiserRestActionEnum.GET,
            url,
            raise_for_endpoint_error=raise_for_endpoint_error,
        )

    async def get_extra_config_data(self):
        # Load extra config file

        if self._extra_config_file:
            try:
                self._extra_config = _WiserExtraConfig(
                    self._extra_config_file, self._hub_name.lower()
                )
                await self._extra_config.async_load_config()
            except WiserExtraConfigError:
                _LOGGER.error(
                    "Your config file is corrupted and needs to be fixed "
                    "to maintain all the functionality of this integration."
                )
                self._extra_config = None

    async def _send_command(
        self,
        url: str,
        command_data: object,
        method: WiserRestActionEnum = WiserRestActionEnum.PATCH,
    ):
        """
        Send control command to hub and raise errors if fails
        param url: url of hub rest api endpoint
        param patchData: json object containing command and values to set
        return: boolean
        """
        url = WISERHUBDOMAIN + url
        _LOGGER.debug(
            "Sending command to url: %s with parameters %s", url, command_data
        )

        return await self._do_hub_action(method, url, command_data)

    async def _do_schedule_action(
        self, action: WiserRestActionEnum, url: str, schedule_data: dict = None
    ):
        """
        Perform schedule action to hub and raise errors if fails
        param url: url of hub rest api endpoint
        param patchData: json object containing schedule values to set
        return: boolean
        """
        url = WISERHUBSCHEDULES + url
        _LOGGER.debug(
            "Actioning schedule to url: %s with action %s and data %s",
            url,
            action.value,
            schedule_data,
        )

        return await self._do_hub_action(action, url, schedule_data)

    async def _send_schedule_command(
        self,
        action: str,
        schedule_data: dict,
        schedule_id: int = 0,
        schedule_type: str = None,
    ) -> bool:
        """
        Send schedule data to Wiser Hub
        param schedule_data: json schedule data
        param id: schedule id
        return: boolen - true = success, false = failed
        """
        if action == "UPDATE":
            result = await self._do_schedule_action(
                WiserRestActionEnum.PATCH,
                f"{schedule_type}/{schedule_id}",
                schedule_data,
            )

        elif action == "CREATE":
            result = await self._do_schedule_action(
                WiserRestActionEnum.POST,
                "Assign",
                schedule_data,
            )

        elif action == "ASSIGN":
            result = await self._do_schedule_action(
                WiserRestActionEnum.PATCH,
                "Assign",
                schedule_data,
            )

        elif action == "DELETE":
            result = await self._do_schedule_action(
                WiserRestActionEnum.DELETE,
                f"{schedule_type}/{schedule_id}",
                schedule_data,
            )
        else:
            result = None
        return result
