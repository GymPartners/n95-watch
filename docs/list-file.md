# List file format

Instead of typing every server on the phone keypad, you can write a plain text file and load it in N95 Watch.

## Basic format

A list file groups services under server headings.

```text
# Lines starting with # are comments
[Media server] 192.168.1.10
Jellyfin, 8096
Sonarr, 8989
Radarr, 7878

[Pi] 192.168.1.11
Pi-hole, 80
SSH, 22

# Single-service shorthand (comma or colon)
[Home Assistant] 192.168.1.12, 8123
[Router] 192.168.1.1:80
[VPS] 203.0.113.5, 443
```

### Rules for lines

- **Blank lines** are ignored.
- **Comments** start with `#` (leading spaces are ignored).
- **Encoding and line endings:** UTF-8 (with or without a UTF-8 BOM) or Latin-1. Both Unix (`LF`) and Windows (`CRLF`) line endings work.
- **Multi-service server:** Put `[Server Name] IP` on one line, then put `Service Name, PORT` on each line below it.
- **Single-service shorthand:** Put `[Name] IP, PORT` or `[Name] IP:PORT` on one line. You can still place extra `Service Name, PORT` lines underneath it, and they belong to the same server.
- **Commas in service names:** Allowed. Everything after the last comma is read as the port number.
- **Duplicate IP addresses:** If two `[Name] IP` headings use the same IPv4 address, their services merge under the first server heading.
- **Empty servers:** A server heading with no port on its line and no valid service lines underneath it is dropped, and the phone notes `<Name> has no port`.

## Options

You can place option lines anywhere in the file using `key = value` (keys are not case-sensitive).

### `internet`

```text
internet = on
```

or:

```text
internet = off
```

Controls the built-in internet check (`1.1.1.1:443` and `8.8.8.8:53`). If you omit this line, the default is `on`. Any value other than `off` leaves it on.

When `internet = on`, the phone also avoids blaming outside (VPS) servers when your home broadband is down.

### `report`

```text
report = 192.168.1.10:8080
```

Optional. Tells N95 Watch to send a short HTTP heartbeat after every check to the given IPv4 address and port. If omitted or invalid, reporting is off.

See [How it works](how-it-works.md#optional-report-page) for the exact request and response format.

## Limits

- **Maximum services:** 50 services (`MAX_THINGS = 50`). If your file lists more than 50, the phone stops at 50 and warns `more than 50 services`. The built-in Internet check is added on top of those 50 when enabled.
- **Addresses:** IPv4 numbers only (four numbers from `0` to `255` separated by dots, such as `192.168.1.10` or `203.0.113.5`). Names such as `nas.local` are rejected.
- **Ports:** Whole numbers from `1` to `65535`.
- **Names:** Trimmed and cut to 30 characters. Do not put `]` inside a server heading name. When N95 Watch sends an SMS, only standard printable ASCII characters (32 to 126, excluding `` ` ``) are kept; other characters become `?`.
- **Web response size:** When loading from a web address, the full HTTP response (headers plus body) must stay under 20,000 bytes.

## Where the phone looks for the file

Open **Options > Load a list** on the phone. You have two choices.

### 1. From the phone or card

N95 Watch scans these folders in order:

1. `e:\`
2. `e:\Others\`
3. `e:\Data\`
4. `c:\data\`
5. `c:\data\Others\`

It matches any file whose name (ignoring upper or lower case):

- starts with `n95watch`
- ends with `.txt`
- does **not** start with `n95watch_` (this skips the app's own saved files such as `n95watch_list.txt`)

So `n95watch.txt` and browser-renamed files like `n95watch(01).txt` are both found. If more than one matching file exists, the phone asks **Which file?**.

### 2. From a web address

Type an HTTP address using an IPv4 number, for example:

```text
http://192.168.1.10/n95watch.txt
```

or with a port:

```text
http://192.168.1.10:8080/n95watch.txt
```

Rules for web loading:

- Plain HTTP only (`http://` is optional; default port is `80`; default path is `/`).
- IPv4 address only (no hostnames) and no spaces in the path.
- The server must return HTTP `200`.
- The phone remembers the last address that worked so you do not have to retype it next time.

## What happens when you load a list

1. The phone parses the file. If any lines are invalid, it shows the first bad line as `Not used: ...`.
2. If no valid services were found, it shows `No services in that list` and keeps your existing list.
3. Otherwise it asks `Use this list? X services on Y servers`. If you cancel, your existing list stays.
4. If you confirm, any service that still has the same IP address and port keeps its current state and 24-hour history.
5. The app writes the active list to `c:\data\n95watch_list.txt` and a backup copy to `c:\data\n95watch_list2.txt`.
