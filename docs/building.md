# Building and testing

You can build `n95watch.sisx` and run the full test suite on Linux using Docker. No real Nokia phone is needed for building or testing.

## Build n95watch.sisx

### Requirements

- **Docker**
- A local copy of **[Ensymble](https://github.com/essaic/ensymble)** (by Jussi Ylanen, GPL-2.0-or-later)

Put Ensymble in `tools/ensymble/` inside this repository (so `tools/ensymble/ensymble.py` exists). Both `tools/` and `dist/` are listed in `.gitignore`.

### Run the build

Pass the version number to `build.sh`:

```bash
./build.sh 3.0.2
```

If Ensymble is stored somewhere else, pass its folder in `ENSYMBLE`:

```bash
ENSYMBLE=/path/to/ensymble ./build.sh 3.0.2
```

The built installer is written to `dist/n95watch.sisx` (about 130 KB, self-signed).

### What build.sh does

1. Starts a `python:2.7-slim` Docker container with `--network none`.
2. Copies Ensymble and `phone/` into a temporary folder inside the container.
3. Patches one line in Ensymble's `cryptutil.py` in that temporary copy so OpenSSL arguments are passed as a list instead of one combined string.
4. Runs `ensymble.py py2sis` with:
   - App name `N95Watch`, caption `N95 Watch`
   - Icon `design/icon.svg`
   - Extra assets from `phone/extras/` (installed to `c:\data\n95watch\`)
   - Drive `C`, heap size `100k,4M`
   - Capabilities: `NetworkServices`, `LocalServices`, `ReadUserData`, `WriteUserData`, `UserEnvironment`
5. Renames the output to `dist/n95watch.sisx`.

### Screen graphics and sounds

The pre-rendered PNG images, WAV beeps, and `design/icon.svg` are already stored in `phone/extras/data/n95watch/` and `design/`. Normal builds do not need to regenerate them. If you edit `design/shapes.html`, `design/make_art.py` regenerates those files using Python 3 and a local Playwright headless Chromium binary.

## Run the tests

The test suite runs **37 checks** inside real **Python 2.2.3**, which matches the Python 2.2 interpreter inside PyS60 1.4.5. This catches syntax or library features that do not exist on the phone.

### Step 1: Build the Python 2.2 Docker image (once)

```bash
docker build -t n95py22:1 test/py22
```

`test/py22/Dockerfile` downloads Python 2.2.3 from python.org and compiles it with `test/py22/b.sh` inside `debian:bookworm-slim`.

### Step 2: Run the test suite

```bash
./test/run.sh
```

The run takes about 30 seconds, uses `--network none`, and sends no real texts. Each check prints `PASS` or `FAIL`, and the script exits with `0` only if all 37 checks pass.

## How the pretend phone works

`test/fake_phone.py` loads `phone/default.py` and runs it against stub implementations of the PyS60 phone modules:

- **`e32`**: event loop (`Ao_lock`, `Ao_timer`, `ao_sleep`) and screen-wake counter (`reset_inactivity`).
- **`socket`**: asynchronous TCP connect, send, and receive callbacks, fake Wi-Fi access point (`select_access_point`, `access_point`), and simulated HTTP responses for list loading and the `/b?` report endpoint.
- **`_messaging` and `inbox`**: captures outgoing SMS texts (checking they are Unicode, pure ASCII, and at most 160 characters), simulates send failures or a silent mobile network, and injects incoming SMS texts such as `STATUS`.
- **`appuifw` and `graphics`**: simulates the canvas, soft keys, navigation keys, menus, and dialogs, checks that UI strings are Unicode, and verifies PNG headers on asset files.
- **`audio` and `sysinfo`**: records beeps played and returns fixed phone stats (71% battery, 7 signal bars, 16 MB free RAM, `general` profile).

### Speeding up time

When `test/fake_phone.py` loads `phone/default.py`, it replaces the wait constants in memory so tests finish in seconds instead of hours:

| Constant | Real phone | Pretend phone |
| :--- | :--- | :--- |
| `EVERY` | 300 s | 0.6 s |
| `RETRY` | 60 s | 0.3 s |
| `GIVE_UP` | 10 s | 0.05 s |
| `SLOW` | 2.5 s | 0.04 s |
| `SMS_WAIT` | 90 s | 0.3 s |

It also redirects `c:\data\` to `/tmp/n95/` inside the container and replaces `time` with a mock clock so quiet-hour tests can set any hour of the day.

### Scenario arguments

`test/run.sh` drives `test/fake_phone.py` with command-line flags such as:

- `down:HOST[:PORT]:FROM-TO`: connections hang until timeout.
- `stop:HOST:PORT:FROM-TO`: connections fail immediately with "refused".
- `all:FROM-TO`: every address goes silent (simulates a power cut or Wi-Fi drop).
- `smsfail:N` and `silentsms`: fail the first `N` texts, or never reply from the mobile network.
- `sms:TIME:NUMBER:WORDS`: deliver an incoming text to the phone.
- `menu:TIME:NAME`, `key:TIME:KEY`, `ans:a|b|c`: press menu items and keys and supply dialog answers.
- `list:FILE`, `card:FILE`, `web:FILE`, `owner:NUMBER`, `set:TEXT`, `hour:H`, `size:WxH`: pre-load phone files, web responses, clock hour, or screen size.
- `shot:TIME:FILE`: save a PNG screenshot when run under Python 2.7 with Pillow installed.

At the end of every run, `test/run.sh` also checks that no scenario opened more than one socket at a time, had any drawing or picture errors, or raised a Python traceback.
