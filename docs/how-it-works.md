# How N95 Watch works

This page explains the check rules, alert limits, and the optional report page format.

## How a check works

N95 Watch opens a plain TCP connection to each IPv4 address and port in your list, one connection at a time.

- If the connection succeeds, the phone closes it right away and marks the service **UP**.
- If the connection fails or times out after **10 seconds**, it marks the service **DOWN**.
- It does not read web pages or check app health. If a reverse proxy accepts connections while the app behind it is broken, N95 Watch still reports **UP**.

## Two bad checks before a text

A single missed check does not send a text.

1. Normally, N95 Watch runs a full check every **5 minutes**.
2. When a service changes state (from UP to DOWN, or from DOWN to UP), the phone shortens the next wait to **1 minute**.
3. Only after **two bad checks in a row** does it send a `DOWN:` text. This filters out short blips and quick restarts.
4. When the service answers for **two good checks in a row**, it sends an `UP again:` text. If nothing else is down, the text ends with `All OK.`.

## A whole server is one text

Services that share an IP address belong to one server.

- Inside each server, N95 Watch checks services that answered last time first.
- A failure taking **2.5 seconds or longer** counts as silence (for example, a powered-off machine), rather than a fast refusal. If no service on a server has answered yet and **3 services** go silent, the phone skips the rest of that server so a dead machine does not waste time.
- If a server has more than one service and none of them answer, N95 Watch marks the server **DOWN** and marks its services **OFF**. You get one text such as `DOWN: Media server (5 services).` instead of one text per service.

## Nothing at home answers

Sometimes the power fails, the router restarts, or Wi-Fi drops.

- If you have servers listed, **no service answers**, **the internet check does not answer**, and either the internet check is on or you have more than one server, N95 Watch treats home as unreachable.
- It does not flip every individual service to DOWN.
- After **3 failed checks in a row**, it sends one text:

```text
14:23 Nothing at home answers. Power cut, router or Wi-Fi fault.
```

- Every 3rd failed check (after sending any queued text), the phone stops and restarts its Wi-Fi connection to try to rejoin.
- If the outage lasts longer than 15 checks in a row and no texts are waiting, the phone slows back down to checking every 5 minutes to save battery.
- When answers come back for **2 checks in a row**, it sends `Home answers again.` (plus `All OK.` if everything is up).

## VPS servers are not blamed when home internet is down

Unless you turn the internet check off (`internet = off`), N95 Watch checks two public endpoints: `1.1.1.1:443` first, and if that fails, `8.8.8.8:53`.

- If either one answers, **Internet** is UP. (If only one fails, no alarm is sent.)
- If both fail, **Internet** is DOWN.
- Any server with a public IPv4 address (outside private ranges `10.0.0.0/8`, `127.0.0.0/8`, `192.168.0.0/16`, `169.254.0.0/16`, `172.16.0.0/12`, and `100.64.0.0/10`) that failed is marked **OFF** instead of **DOWN**.
- That way, when your home broadband drops, you get `DOWN: Internet.` and your VPS servers are not falsely blamed.

## 12 texts a day

To stop a flapping fault from draining your SIM credit, N95 Watch sends at most **12 texts in any rolling 24-hour window**.

- The 12th text ends with `Last text today.`.
- Any further texts are dropped and logged until an earlier text is more than 24 hours old.
- Each text waits up to **90 seconds** for the phone to say that it was sent. The phone cannot tell if it was delivered. If a text fails, N95 Watch tries again on the next 1-minute cycle, up to **5 attempts**, before giving up.

## Beeps and quiet hours

When an alarm triggers, N95 Watch lights the screen and can play a short beep (`down.wav` or `up.wav` at one-third volume).

- **Default quiet hours:** `23` to `7` (23:00 to 07:00). Change them in **Options > Settings > Quiet hours**.
- Quiet hours silence **the phone's beeps only**. SMS texts are still sent at night.
- Beeps are also skipped if you turn them off (**Options > Settings > Beeps on or off**) or if the phone's profile is set to **Silent** or **Meeting**.

## Replying to STATUS

Send a text starting with `STATUS` (upper or lower case) from your registered mobile number.

- N95 Watch matches the last 8 digits of the sender's number, so `07...` and `+447...` match each other.
- Texts from any other number are ignored.
- The phone runs a fresh check and replies with the summary and battery percentage, for example:

```text
14:30 All OK, 13 up. Phone battery 71%.
```

If an optional report server returned a status line on that check, up to 60 characters of that line are included before the battery level.

## Background checks, menus, and history

- Pressing the phone's **Menu** key hides the app and keeps checks running. Pressing the right soft key (**Exit**) asks `Stop the alarm?` and exits.
- While a menu dialog or question is open on screen, checks wait until you close it.
- The **Last 24 hours** bar on the details screen is held in memory only and resets when the app closes.
- Errors, sent texts, and beeps are logged to `c:\data\n95watch_log.txt`. The log is cleared and restarted once it passes 60 KB.

## Optional report page

If you want a server on your network to know that the N95 is still alive and see its battery level, add a `report` line to your list file:

```text
report = 192.168.1.10:8080
```

After every check cycle, N95 Watch makes a plain HTTP/1.0 `GET` request to that IPv4 address and port:

```text
GET /b?t=1700000000&n=4&b=71&s=7&r=16777216&f=0&v=3&x=0&w=OK&e= HTTP/1.0
Host: 192.168.1.10
```

### Query parameters

| Key | Meaning | Example |
| :--- | :--- | :--- |
| `t` | Unix timestamp (seconds) when N95 Watch started | `1700000000` |
| `n` | Check number since start (starts at `1`) | `4` |
| `b` | Battery percentage (`0` to `100`, or `-1` if unavailable) | `71` |
| `s` | Mobile signal level (integer, or `-1` if unavailable) | `7` |
| `r` | Free RAM in bytes (or `-1` if unavailable) | `16777216` |
| `f` | Total failed connection attempts since start | `0` |
| `v` | App version string | `3` |
| `x` | Number of texts sent in the last 24 hours | `0` |
| `w` | Summary code: `OK`, `HOME`, or `DOWN<N>` (such as `DOWN1`) | `OK` |
| `e` | Last connection error (alphanumeric and `_`, up to 60 chars; cleared after a good report) | `timeout` |

### Response format

Your server should return:

- HTTP status `200`
- Total response (headers and body) under 20,000 bytes
- Plain-text body with **LF (`\n`)** line endings (not `\r\n`) and at least three lines:
  - **Line 1:** `OK` (exact match)
  - **Line 2:** Short message (up to 90 ASCII characters; up to 60 characters are included in `STATUS` text replies; may be empty)
  - **Line 3:** `END` (or any third line)

Example response body:

```text
OK
All servers OK
END
```

If the report server is down or returns an error, N95 Watch ignores the failure and keeps checking normally.

### Minimal Python 3 example server

```python
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path != "/b":
            self.send_response(404)
            self.end_headers()
            return
        params = {k: v[0] for k, v in parse_qs(parsed.query, keep_blank_values=True).items()}
        print("N95 report:", params)
        body = b"OK\nReport received\nEND\n"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
```
