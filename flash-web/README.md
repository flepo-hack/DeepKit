# DeepKit Web Flasher

A single static page that flashes the StickS3 from Chrome or Edge using Web
Serial and esptool-js. No install, no Python.

## Use it

1. Open `index.html` over **HTTPS** or **localhost** (Web Serial and SHA-256
   need a secure context). The easiest way is to enable GitHub Pages for the
   repository and open `/flash-web/`.
2. Choose **Lite** or **Full**.
3. Plug the stick in with a USB-C data cable.
4. Click **Connect and flash** and pick the port.

If the port does not appear, unplug the stick, hold the power button, plug it
back in, and try again.

## What the page checks

- It downloads the image and `SHA256SUMS` from the repository `main` branch and
  refuses to flash when the SHA256 does not match.
- It writes the image at `0x0`, reads the flash back and compares the SHA256
  of the read-back with the image hash.
- **Erase the whole flash first** is optional and off by default. Tick it for a
  clean install (this removes saved settings and files).
- esptool-js 0.5.4 is vendored in `vendor/` with its Apache-2.0 licence, so
  the page does not load code from a third-party CDN at flash time.

## Host it locally

```bash
cd flash-web
python3 -m http.server 8080
# open http://localhost:8080
```

## Limits

- Web Serial is available in Chrome/Edge on desktop and ChromeOS. Android
  Chrome does not expose it.
- The page downloads the image from
  `https://raw.githubusercontent.com/flepo-hack/DeepKit/main/`, so commit and
  push the rebuilt images and `SHA256SUMS` before using it from `main`.
- The ESP32-S3 ROM bootloader has no Bluetooth transport, and the 8 MB
  StickS3 has no room for a second OTA slot. For wireless flashing use
  M5Launcher and `tools/flash_wifi.py`; see `../FLASHING.md`.
