# Install N95 Watch

This guide takes you from a bare Nokia N95 to a working server alarm.

## Before you start

- **Phone support:** N95 Watch has been tested on one real phone, a Nokia N95 (RM-159) with firmware V11.0.026. It should work on other S60 3rd Edition phones with a 240x320 screen, but nobody has tested that yet.
- **SIM and network:** Put in a working SIM card that can send SMS texts. Each text costs what your SIM contract says. The N95 uses 2G and 3G only, and many countries are switching off 2G and 3G networks. Check that your SIM and network still work on the phone before you start.
- **Wi-Fi security:** An N95 gets no security updates. Connect it to a separate or guest Wi-Fi network if you can, and do not expose the phone to the internet.

## Step 1: Check phone settings

1. Set the correct **date and time** on the phone. If the date is wrong, the phone may say the installer certificate is expired.
2. Connect the phone to your Wi-Fi network so it is saved as an access point.
3. Open **App manager** on the phone and set it to allow installation of **All** software.

## Step 2: Install Python for S60 1.4.5

N95 Watch needs **Python for S60 1.4.5** for S60 3rd Edition. This is Nokia software under the Apache License 2.0.

It is not included in this repository. Find the S60 3rd Edition installer for Python for S60 1.4.5, transfer it to the phone, and install it first.

## Step 3: Get n95watch.sisx

Download `n95watch.sisx` (about 130 KB, self-signed) from the [Releases page](https://github.com/GymPartners/n95-watch/releases).

Move the file onto the phone using one of these methods:

- Copy it to the memory card over USB or with a card reader, then open it in the phone's **File manager**.
- Send it over Bluetooth from a computer.
- Serve it from a web server on your local network and download it in the phone's browser.

If you use a local web server:

- Configure the server to send `.sisx` files with the MIME type `x-epoc/x-sisx-app`.
- Avoid ports that modern desktop browsers block (for example, Chrome refuses port `4045`).

## Step 4: Install N95 Watch

1. Open `n95watch.sisx` on the phone.
2. Accept the warning about the self-signed certificate.
3. Follow the prompts to install. The app installs to phone memory (`C:`).

## Step 5: First start

1. Open **N95 Watch** on the phone.
2. The phone shows **Choose your home Wi-Fi**. Pick your Wi-Fi access point from the list.
3. Next, type the **Mobile number to text**.
   - UK 11-digit mobile numbers starting with `07` are saved with `+44`.
   - International numbers starting with `+` are kept as typed.
   - The number stays on the phone in `c:\data\n95watch_owner.txt`.
4. If you cancel either step, the app shows **Not set up. Open N95 Watch again.** and closes.

## Step 6: Add services and test

1. Add your first service with **Options > Add a service**, or load a text file with **Options > Load a list**. See the [list file guide](list-file.md).
2. Press **Options > Send a test text** to confirm the SIM can send SMS.
3. From your own mobile phone, send a text saying `STATUS` to the N95. The N95 checks your services and replies with the status and its battery percentage.

## Daily use

- Press the phone's **Menu** key to hide N95 Watch. It keeps checking in the background.
- Press the right soft key (**Exit**) only when you want to stop the alarm.
- Do not leave a menu dialog or question open on the screen. Checks wait until you close it.
- To change Wi-Fi later, choose **Options > Settings > Wi-Fi network**, then close and reopen the app.
- To change your mobile number later, choose **Options > Settings > My number**.

## Common problems

### Certificate expired or certificate error

- Check the phone's date and time. A phone whose battery went flat often resets to an old year.
- In **App manager**, confirm installation of **All** software is allowed.

### Browser shows garbled text instead of installing `.sisx`

Your web server is sending the wrong content type. Configure it to serve `.sisx` files as `x-epoc/x-sisx-app`.

### App closes right away when opened

- Make sure **Python for S60 1.4.5** for S60 3rd Edition is installed.
- Make sure you did not cancel the Wi-Fi or mobile number prompt on first start.

### Phone says "File corrupted" for every installer

This happened on a real N95 during testing: the phone showed "File corrupted" for every `.sis` and `.sisx` file, even valid ones.

> **WARNING: Last resort only.**
> Resetting the phone with `*#7370#` **ERASES EVERYTHING on the phone**, including contacts, messages, photos, settings, and installed apps. Back up everything you care about before trying this.

Only try `*#7370#` if every installer fails with "File corrupted" and nothing else fixes it. After the reset, set the date, allow all software in App manager, install Python for S60 1.4.5, and then install `n95watch.sisx`.
