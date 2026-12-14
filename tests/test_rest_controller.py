"""Tests for Wiser REST protocol handling."""

import unittest
from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp
from aioWiserHeatAPI.exceptions import WiserHubRESTError
from aioWiserHeatAPI.rest_controller import (
    _WiserConnectionInfo,
    _WiserRestController,
    WiserRestActionEnum,
)
from aioWiserHeatAPI.wiserhub import WiserAPI


class WiserRestControllerHTTPSTest(unittest.TestCase):
    """Test detection of hubs that require HTTPS."""

    def setUp(self) -> None:
        """Create a controller with valid connection information."""
        connection_info = _WiserConnectionInfo()
        connection_info.host = "wiser.example.com"
        connection_info.port = 8443
        connection_info.secret = "secret"
        self.controller = _WiserRestController(
            wiser_connection_info=connection_info
        )

    @staticmethod
    def _response(status: int, location: str = "") -> MagicMock:
        """Create the response fields used by error processing."""
        response = MagicMock()
        response.status = status
        response.headers = {"Location": location} if location else {}
        return response

    def test_https_redirect_enables_https(self) -> None:
        """An aiohttp-ok HTTPS redirect enables HTTPS for the retry."""
        response = self._response(
            301, "https://192.168.1.10/data/domain/"
        )
        response.ok = True

        self.assertFalse(self.controller._response_is_successful(response))
        with self.assertRaisesRegex(WiserHubRESTError, "requires HTTPS"):
            self.controller._process_nok_response(
                response, "http://wiser.example.com:8443/data/domain/", None
            )

        self.assertTrue(self.controller.use_https)

    def test_http_redirect_does_not_enable_https(self) -> None:
        """An unrelated HTTP redirect must not change the protocol."""
        response = self._response(
            301, "http://wiser.example.com:8443/login"
        )

        with self.assertRaises(WiserHubRESTError):
            self.controller._process_nok_response(
                response, "http://wiser.example.com:8443/data/domain/", None
            )

        self.assertFalse(self.controller.use_https)

    def test_https_port_error_enables_https(self) -> None:
        """The known HTTPS-port response enables HTTPS for the retry."""
        response = self._response(400)

        with self.assertRaisesRegex(WiserHubRESTError, "requires HTTPS"):
            self.controller._process_nok_response(
                response,
                "http://wiser.example.com:8443/data/domain/",
                None,
                response_body=(
                    "The plain HTTP request was sent to an HTTPS port"
                ),
            )

        self.assertTrue(self.controller.use_https)

    def test_generic_bad_request_does_not_enable_https(self) -> None:
        """An ordinary bad request must not change the protocol."""
        response = self._response(400)

        with self.assertRaises(WiserHubRESTError):
            self.controller._process_nok_response(
                response,
                "http://wiser.example.com:8443/data/domain/",
                None,
                response_body="Invalid request payload",
            )

        self.assertFalse(self.controller.use_https)


class VerifiedHubHTTPSTest(unittest.IsolatedAsyncioTestCase):
    def test_rejects_a_malformed_fingerprint(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            WiserAPI("wiser.example.com", "secret", https_fingerprint="ab")

    async def test_first_request_verifies_https_without_following_redirects(self):
        for settings in (
            {"require_https": True},
            {"https_fingerprint": ":".join(["aB"] * 32)},
        ):
            with self.subTest(settings=settings):
                api = WiserAPI("wiser.example.com", "secret", **settings)
                controller = api._wiser_rest_controller
                self.assertTrue(controller.use_https)
                # A protocol selection flag cannot downgrade verified mode.
                controller.use_https = False
                session = MagicMock()
                request = session.request
                response = request.return_value.__aenter__.return_value
                response.status = 200
                response.ok = True
                response.read = AsyncMock(return_value=b"{}")
                with (
                    patch("aioWiserHeatAPI.rest_controller.aiohttp.TCPConnector") as connector,
                    patch("aioWiserHeatAPI.rest_controller.aiohttp.ClientSession") as client,
                ):
                    client.return_value.__aenter__.return_value = session
                    await controller._execute_request(
                        WiserRestActionEnum.GET, "{0}:{1}/data/domain/"
                    )
                ssl = connector.call_args.kwargs["ssl"]
                if "require_https" in settings:
                    self.assertIs(ssl, True)
                else:
                    self.assertIsInstance(ssl, aiohttp.Fingerprint)
                    self.assertEqual(ssl.fingerprint, b"\xab" * 32)
                self.assertEqual(request.call_args.args[1], "https://wiser.example.com:443/data/domain/")
                self.assertFalse(request.call_args.kwargs["allow_redirects"])


if __name__ == "__main__":
    unittest.main()
