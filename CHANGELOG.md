# Changelog

## 3.0.2

First public version.

- Monitors up to 50 TCP services on IPv4 addresses over Wi-Fi from a Nokia S60 3rd Edition phone.
- Sends SMS alerts from the phone's own SIM after two failed checks in a row, with recovery texts and a 12-text limit per 24 hours.
- Groups services by server IP so one dead server sends one text.
- Detects when nothing at home answers and attempts to rejoin Wi-Fi.
- Checks internet connectivity (`1.1.1.1:443` and `8.8.8.8:53`) so VPS servers are not blamed when home internet is down.
- Replies to `STATUS` SMS messages from the owner's number with status and battery level.
- Supports adding and editing services on the phone or loading a list file from the memory card or a local HTTP address.
- Includes optional beeps with quiet hours and an optional HTTP heartbeat (`report`).
- Ships with Docker build script (`build.sh`) and 37 automated tests in Python 2.2 (`test/run.sh`).
