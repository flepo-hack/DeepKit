# DeepKit Web Flasher

A single static page that flashes the StickS3 from Chrome or Edge using Web
Serial and esptool-js. No install, no Python.

## Use it

1. Open `index.html` over **HTTPS** or **localhost** (Web Serial requires a
   secure context). The easiest way is to enable GitHub Pages for the
   repository and open `/flash-web/`.
2. Choose **Lite** or **Full**.
3. Plug the stick in with a USB-C data cable.
4. Click **Connect and flash** and pick the port.

If the port does not appear, unplug the stick, hold the power button, plug it
back in, and try again.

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
  `https://raw.githubusercontent.com/flepo-hack/DeepKit/main/`.
- The ESP32-S3 ROM bootloader has no Bluetooth transport, and the 8 MB
  StickS3 has no room for a second OTA slot. For wireless flashing use
  M5Launcher and `tools/flash_wifi.py`; see `../FLASHING.md`.
