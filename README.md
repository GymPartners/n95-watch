# N95 Watch

Turn an old Nokia N95 into a Wi-Fi server monitor that texts you from its own SIM when something goes down.

![N95 Watch screens showing All OK, 1 Down in a long list, NAS Down, and the service details view](docs/screens.png)

## What it does

N95 Watch checks your home servers, NAS boxes, and VPS servers over Wi-Fi. When a service stops answering, the phone sends an SMS from its own SIM card.

It needs no cloud service, no account, and no software on your servers.

- Checks up to 50 services every 5 minutes.
- Re-checks after 1 minute when something changes, and texts you after two bad checks in a row.
- Groups services on the same server so one dead machine sends one text, not five.
- Tells you if nothing at home answers (power cut, router, or Wi-Fi fault).
- Ignores VPS timeouts when your home internet is down.
- Replies to a `STATUS` text from your mobile number with the current state and battery level.

## Why

In 2007 a Nokia N95 sat in your pocket with a two-way slider, Wi-Fi, and a proper keypad. Today it probably sits in a drawer. Give it a cheap SIM and a charger, and it becomes a standalone alarm that still sends texts even when your broadband goes out.

## On a real N95

| | | |
| :---: | :---: | :---: |
| ![Main list showing 40 services up](docs/photos/1-list.jpg)<br>Main list, 40 up | ![Options menu on the N95](docs/photos/2-options-menu.jpg)<br>Options menu | ![Choosing Secure website from the list of types](docs/photos/3-choose-a-type.jpg)<br>Choosing Secure website |
| ![Typing the service name](docs/photos/4-name.jpg)<br>Typing the name | ![Typing the IP address](docs/photos/5-address.jpg)<br>Typing the address | ![Details screen of one service](docs/photos/6-details.jpg)<br>Service details |

## What you need

- **A Nokia N95 or similar S60 phone.** Tested on one real phone: a Nokia N95 (RM-159) running firmware V11.0.026. It should work on other S60 3rd Edition phones with a 240x320 screen, but nobody has tested that yet.
- **Python for S60 1.4.5 for S60 3rd Edition.** This is Nokia software under the Apache License 2.0. It is not included in this repository, so you must find and install it on the phone first.
- **A working SIM card.** Each text costs what your SIM contract says. The N95 uses 2G and 3G only. Many countries are switching off 2G and 3G networks, so check your mobile network before buying a SIM.
- **Wi-Fi** that can reach the servers you want to watch.

## Install

1. Install **Python for S60 1.4.5** for S60 3rd Edition on the phone.
2. In the phone's **App manager**, allow installation of all software.
3. Download `n95watch.sisx` (about 130 KB, self-signed) from the [Releases page](https://github.com/GymPartners/n95-watch/releases) and install it on the phone.
4. Open **N95 Watch**. On first start, choose your Wi-Fi network and type the mobile number to text.

Press the phone's **Menu** key to hide the app while it keeps checking in the background. The right soft key (**Exit**) stops the alarm.

See the [full installation guide](docs/install.md) for step-by-step instructions and fixes for common problems.

## Add your services

You can add services on the phone or load a plain text file.

### By hand

Open **Options > Add a service**. Pick a type (such as Website, Jellyfin, Home Assistant, or SSH), type the name, IPv4 address, and port. The phone tests the connection before saving. If you add a second service on the same IP address, the phone groups them under one server.

### By list file

Create a text file called `n95watch.txt` and load it from the memory card or a local web address (**Options > Load a list**).

```text
# Server with several services
[Media server] 192.168.1.10
Jellyfin, 8096
Sonarr, 8989

# Single service on one line (comma or colon both work)
[Router] 192.168.1.1, 80
[VPS] 203.0.113.5:443
```

See the [list file guide](docs/list-file.md) for all options (`internet`, `report`), limits, and where the phone looks for files.

## Texts you get

Every text starts with the time on the phone. Here are real examples from the app:

```text
14:20 DOWN: Jellyfin.
14:26 UP again: Jellyfin. All OK.
```

```text
14:20 DOWN: Media server (5 services).
14:32 UP again: Media server (5 services). All OK.
```

```text
14:23 Nothing at home answers. Power cut, router or Wi-Fi fault.
14:40 Home answers again. All OK.
```

Send `STATUS` from your own mobile number and the phone runs a fresh check and replies:

```text
14:30 All OK, 13 up. Phone battery 71%.
```

See [How it works](docs/how-it-works.md) for all check rules, quiet hours, the 12-text daily limit, and the optional report page format.

## What it cannot do

- **TCP ports only.** The app checks that a port accepts a TCP connection. It does not check web page content. If a reverse proxy answers while the app behind it is broken, N95 Watch still shows UP.
- **IPv4 addresses only.** Hostnames such as `nas.local` are not supported because a name lookup can freeze an old phone when the network is down.
- **Up to 50 services.** More than 50 services in a list file are ignored.
- **Limited real-world testing.** Tested on one Nokia N95 (RM-159, V11.0.026). On that phone, checking about 40 services took about 5 seconds. An earlier version with fewer checks ran for 8 hours on Wi-Fi and used 29% battery (100% down to 71%). Version 3 battery life is not measured yet, and long-term use is not proven yet.
- **No saved history.** The "Last 24 hours" bar is kept in memory and lost when you close the app.
- **Menus pause checks.** While a menu question is open on the phone, scheduled checks wait until you close it.

## Privacy

- Your mobile number stays on the phone in `c:\data\n95watch_owner.txt`.
- There is no account and no N95 Watch server. Your list, your number and your results stay on the phone, unless you turn on the optional report to your own server.
- To see if your internet works, the phone opens a connection to `1.1.1.1` (Cloudflare) at every check, and to `8.8.8.8` (Google) if the first does not answer. It sends no data on it, but they can see your home IP address. Turn this off in **Options > Settings > Internet check**.
- Incoming texts from any number other than yours are ignored.
- An N95 is an old phone with no security updates. Put it on a separate or guest Wi-Fi network if you can, and do not make the phone reachable from the internet.

## Build and test

You can pack `n95watch.sisx` yourself using Docker and Ensymble, and run the 37 automated tests in real Python 2.2 on a pretend phone.

See the [build and test guide](docs/building.md) for instructions.

## Credits and licence

- Made by **That Ringtone Guy**. Claude assisted with the code, and Gemini assisted with the initial design mock-ups.
- Licensed under **GPL-3.0-or-later**. See [LICENSE](LICENSE).
- Packed with [Ensymble](https://github.com/essaic/ensymble) by Jussi Ylanen (GPL-2.0-or-later). Its small starter program is included inside `n95watch.sisx`.
- Requires Python for S60 1.4.5, which is Nokia software under the Apache License 2.0.
- Not connected with Nokia. Nokia and N95 are trademarks of their owner.
