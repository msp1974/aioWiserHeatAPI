# Drayton Wiser Hub API Async

An asynchronous Python API for the Drayton Wiser heating system used in the UK.
It supports one-, two-, and three-channel HeatHubs, Smart Plugs, shutters, lights,
and other Wiser devices.

## Requirements

Python 3.12 or later.

## Installation

```sh
python -m pip install aioWiserHeatAPI
```

## Hub setup

### 1. Find your HeatHub secret key

1. Press the setup button on your HeatHub. The light will start flashing.
2. Connect your computer or phone to the Wi-Fi network named `WiserHeatXXXXXX`,
   where `XXXXXX` is the last six digits of the hub's MAC address.
3. Open `http://192.168.8.1/secret` in a browser. Save the returned string as your
   hub's secret key.
4. Press the setup button again to return the HeatHub to normal operation.

See the [HeatHub connection guide](https://it.knightnet.org.uk/kb/nr-qa/drayton-wiser-heating-control/#controlling-the-system)
for more information.

### 2. Find your HeatHub IP address

Use your router's connected-device list to find the HeatHub's IP address. The hub
usually identifies itself as `WiserHeatXXXXXX`.

Hub discovery is also available through the API; see
[discovery.py](aioWiserHeatAPI/discovery.py).

### 3. Verify the HTTPS connection on supported hubs

Pass `require_https=True` to `WiserAPI` to start with HTTPS and verify the
hub certificate using the system trust store. The host must match the
certificate. For a hub with a self-signed certificate, pass
`https_fingerprint` with the certificate's SHA-256 fingerprint obtained
through a trusted channel. A fingerprint also requires HTTPS. The default
port of 80 maps to 443 in HTTPS mode.

Verified mode fails if the hub cannot establish a trusted HTTPS connection.
Default connection behavior continues to support older HTTP-only hubs.

## Documentation

- [API documentation](docs/info.md)
- [API implementation](aioWiserHeatAPI/wiserhub.py)
- [Release history](CHANGELOG.md)
