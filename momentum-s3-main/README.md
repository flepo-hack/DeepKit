# DeepKit 5.0 — M5StickS3 (8 MB) firmware

DeepKit is an unofficial, Flipper-Class firmware for the **M5StickS3** (ESP32-S3,
8 MB flash, 135×240 display). It keeps the Momentum/Flipper way of doing things
(menus, IR, Bad KB, wireless tools) and adds a proper mascot: **Nyx**, a black
cat with blue eyes, hiss and bite animations, and tamagotchi-style XP.

> The bundled `dist/DeepKit-M5StickS3-8MB.bin` is a complete 8 MB image built
> from this source. `download.bat` flashes it in one double-click.

---

## Quick start (Windows)

1. Plug the M5StickS3 into the PC with a USB-C **data** cable.
2. Double-click **`download.bat`**.
3. Wait for “Done”. The stick reboots and shows the DeepKit logo.

The script finds the COM port, downloads esptool once (or uses Python if
available), and writes the bundled image at `0x0`. If no image is present it
builds from source instead (`download.bat --build` forces that path).

No Arduino IDE, no manual board selection, no copy-pasting files.

### Manual flash (any OS)

```bash
esptool.py --chip esp32s3 --port /dev/ttyACM0 --baud 921600 \
  write_flash -z 0x0 dist/DeepKit-M5StickS3-8MB.bin
```

The 8 MB image contains the bootloader, partition table, and application.
LittleFS is formatted automatically on first boot.

---

## Controls

| Button | Short | Long |
|---|---|---|
| Front (M5) | OK / open menu / confirm | Back |
| Side | Down | Up |

On the home screen:

* **OK** opens the main menu.
* **Side short** opens the passport.
* **Side long** makes Nyx do a random trick (hiss / happy).
* **Front long** opens the **command palette** (hold the M5 button).
  The boot screen also shows this hint.

Inside the command palette, **OK** runs the highlighted command and **Front
long** goes back. The last three commands stay at the top.

---

## What is inside

### Home screen — Nyx
* Native 240×135 colour mascot (not a scaled 1-bit bitmap).
* 7 animations: Idle, Hiss, Bite, Play, Chase, Sleep, Happy.
* Blue eyes, visible fangs and tongue on hiss/bite, cool rim light.
* Tamagotchi-style XP, levels, bond and a passport screen.
* **Cat Play** (off by default): after 7 s idle Nyx plays with a ball or chases
  a mouse. Enable it in **Settings → Power → Cat Play**.
* After 20 s idle Nyx dozes off (unless Cat Play is on).

### Command palette
Hold **M5** on the home screen (or open **Main menu → Commands**) to reach every
action in one place: 9 categories, 80+ commands, recent commands on top and the
current value shown next to toggles.

* **Quick** — Bad Portal, WiFi/BLE scan, IR TV power, Ducky demo, Snake,
  passport, theme, Cat Play, Eco, sleep, restart.
* **Wireless** — Bad Portal, portal config, captures, WiFi/BLE spam, scanners,
  Web Files, radio off.
* **Infrared** — universal remotes plus one-tap TV power/mute/volume, AC off,
  audio, projector, fan, LED, monitor, Blu-ray and IR repeat.
* **Bad KB** — menu, Ducky demos, mouse demo.
* **Apps** — Snake, dice, clock, flashlight.
* **Nyx** — hiss, bite, happy, play, chase, sleep, wake, pet, feed, passport,
  Cat Play, unlock animations, level override, reset XP.
* **Display** — theme next/previous (16 themes), brightness, menu style,
  language, cycle animations, animation speed, battery percent, Eco, screen off.
* **Power** — auto sleep, sleep now, restart, battery info.
* **System** — main menu, settings, DeepKit, apps, wireless, about, battery,
  memory, storage, MAC, IP, uptime, chip, flash, save settings, format storage,
  factory reset.

### Power / battery
* **Settings → Power → Auto Sleep**: Off / 15 / 30 / 60 / 120 s (default 30 s).
  When idle, DeepKit powers the PMIC rails down (near-zero draw) and reboots on
  the power button. On USB it falls back to ESP deep sleep that wakes on either
  button. Auto sleep is skipped while the battery is charging.
* **Eco Mode** (on by default): the CPU drops from 80 MHz to **40 MHz** after
  15 s without input and the mascot animation clock freezes; the first key
  restores full speed. Any key or app wakes it instantly.
* The panel is put to **sleep** (not just dimmed) after the screen timeout, and
  wakes on the first press with a forced redraw.
* The panel is repainted only when something changes, the speaker amp is
  stopped when sound is off, and Wi-Fi/BT are shut down after each wireless tool.
* Brightness and screen timeout are separate settings.

### Wireless
* **Bad Portal** — captive-portal access point with a DNS hijacker. Captures
  submitted form fields to `/portal/creds.txt`; the device shows the hit count
  and a random token for the `/creds?k=…` endpoint. Templates: Wi-Fi login,
  router update, or your own HTML in `/portal/index.html`.
* **WiFi Spam** — beacon spam with random / funny / custom SSIDs.
* **BLE Spam** — Apple, Android Fast Pair, Windows Swift Pair.
* **WiFi / BLE Scanner**.
* **Web Files** — SoftAP file manager + clock sync from the browser.

> Bad Portal is a testing tool. Use it only on networks and devices you own.
> You are responsible for what you do with it.

### Infrared
* Momentum universal remotes (TV, AC, audio, projector, fan, LED, monitor,
  Blu-ray, digital signage) using the built-in IR databases.
* Learn new signals, save `.ir` remotes, repeat count setting.
* Sends raw and parsed protocols (NEC, Samsung32, RC5/6, Sony, Kaseikyo,
  RCA, Pioneer).

### Bad KB
* DuckyScript over **USB HID** or **BLE HID**.
* Keyboard layouts, demo scripts, pause/resume, progress and error line.
* On-screen pairing name: `Momentum S3 KB`.

### Apps
Snake, dice, clock (synced from Web Files), flashlight.

---

## Size / optimisation

| | Original port | DeepKit 5.0 |
|---|---|---|
| App binary | 3.21 MB (96 % of a 3 MB partition) | **2.58 MB (41 % of the 6 MB app partition)** |
| Mascot data | 40 580 lines of dolphin frames | 56 cat frames, 4-bit RLE (~250 KB) |
| Idle repaint | continuous 15–20 ms loop | only on change / animation frame |
| Idle power | 80 MHz, backlight dimmed | 40 MHz, panel asleep, animation frozen |

The custom `partitions.csv` gives a 6 MB application slot and a 1.9 MB
LittleFS; the merged image pads to the full 8 MB.

---

## Build from source

Requirements: `arduino-cli` 1.6+, ESP32 core **3.3.0** (the 4.x core removed the
classic BLE API this firmware uses), `M5Unified` 0.3.1, `M5GFX` 0.3.1,
`IRremoteESP8266` 2.9.0.

```bash
arduino-cli config add board_manager.additional_urls \
  https://espressif.github.io/arduino-esp32/package_esp32_index.json
arduino-cli core install esp32:esp32@3.3.0
arduino-cli lib install M5Unified@0.3.1 M5GFX@0.3.1 IRremoteESP8266@2.9.0

cd firmware/MomentumS3
arduino-cli compile --profile deepkit .
# or, to produce the flashable 8 MB image:
arduino-cli compile \
  --fqbn "esp32:esp32:esp32s3:FlashSize=8M,PSRAM=enabled,PartitionScheme=default_8MB,USBMode=default,CDCOnBoot=default" \
  --build-property upload.maximum_size=6291456 --output-dir build .
```

The result is `build/MomentumS3.ino.merged.bin` — flash it at `0x0`.

---

## Tests and screenshots

```bash
bash tools/verify.sh         # everything below, one command
python3 tools/gen_cat.py     # regenerate gen_cat.cpp / gen_logo.cpp + previews
python3 tools/sim.py         # decode the real C assets and render screens
bash tools/test_host.sh      # 2.15M host checks under ASan + UBSan
python3 tools/test_logic.py  # 448+ source, asset, flasher and zip checks
python3 tools/package.py     # rebuild the release zip
```

`tools/test_host.cpp` compiles `core_logic.h` on the host with
`-fsanitize=address,undefined` and fuzzes the DNS responder, the RLE decoder,
the level table, sleep/pet decisions and the RGB565 palette. `tools/sim.py`
parses the generated `gen_cat.cpp`, `gen_logo.cpp` and `gen_icons.h`, decodes the
actual RLE/XBM data and composites the screens. If a frame is corrupt, the
screenshots break too.

Screenshots are in `screenshots/`: home (idle/hiss/bite/play/chase/sleep/happy),
boot logo, DSi and list menus, settings, power, Bad Portal and passport.

---

## Layout

```
download.bat                  one-click Windows flasher
dist/DeepKit-M5StickS3-8MB.bin  prebuilt 8 MB image
firmware/MomentumS3/          Arduino sketch
  MomentumS3.ino              setup, menus, boot
  commands.h                  command palette (9 categories, 80+ commands)
  core_logic.h                pure logic shared with the host tests
  desktop.h                   Nyx mascot, home screen, passport
  gen_cat.cpp/.h              4-bit RLE cat frames (generated)
  gen_logo.cpp/.h             boot logo frames (generated)
  app_portal.h                Bad Portal
  app_wireless.h              Wi-Fi / BLE spam
  app_tools.h                 apps + web files
  app_infrared.h / ir.h       IR
  app_badkb.h / ducky.h / hid.h  Bad KB
  gui.h / views.h / input.h   UI, menus, settings, power
  partitions.csv              6 MB app / 1.9 MB LittleFS
  sketch.yaml                 reproducible arduino-cli profile
tools/                        asset generator, simulator, tests
screenshots/                  rendered previews
```

---

## Credits / licence

GPL-3.0. The menu style, IR databases, DuckyScript interpreter and general
structure come from **Momentum-Firmware** (a Flipper Zero firmware); parts of
the wireless tooling are inspired by **Bruce**. Nyx, the DeepKit logo, the
colour renderer and the power/sleep logic are new for this port.

No Sub-GHz, NFC, 125 kHz RFID, iButton, U2F or GPIO: the M5StickS3 has no such
hardware.
