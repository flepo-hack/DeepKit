# DeepKit 5.2 — M5StickS3 (8 MB) firmware

DeepKit is an unofficial, Flipper-Class firmware for the **M5StickS3** (ESP32-S3,
8 MB flash, 135×240 display). It keeps the Momentum/Flipper way of doing things
(menus, IR, Bad KB, wireless tools) and adds a proper mascot: **Nyx**, a black
cat with blue eyes, hiss/bite/stretch animations, tamagotchi stats and XP.
The default UI is deep blue/purple.

> The bundled `dist/DeepKit-M5StickS3-8MB.bin` is a complete 8 MB image built
> from this source. `download.bat` flashes it in one double-click.

---

## Quick start (Windows)

1. Plug the M5StickS3 into the PC with a USB-C **data** cable.
2. Double-click **`download.bat`**.
3. Wait for “Done”. The stick reboots and shows Nyx.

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

### Boot animation — the reference Nyx
* 16 full-screen 240×135 frames (4-bit RLE, ~65 KB): the exact black cat from
  the reference art sits in its box, jumps out, stretches (second reference
  pose), lands in the sitting pose (third reference pose), then a clean Nyx
  card. No paw logo, no DeepKit text logo, no cat-label text.
* Blue eyes and the white pixel hatching are kept; the rim light is dim purple
  so the black body reads on the dark background.
* Any button skips the animation. The “Preparing files…” phase really runs
  before LittleFS is mounted.
* Previews: `screenshots/boot_box.png`, `boot_jump.png`, `boot_stretch.png`,
  `boot_logo.png`, `boot_sheet.png`, `deepkit_preview.png`.

### Home screen — Nyx
* Native colour mascot, drawn from the reference cat image so the shape and
  pose match exactly. It is 174×88 (about 25 % smaller than the first 5.2
  build), leaving room for its home.
* **The cardboard box is Nyx's home.** It sits at the right of the shelf; Nyx
  walks between the box and the rest of the screen, and returns to it to sleep.
* 8 animations: Idle, Hiss, Bite, Play, Chase, Sleep, Happy and **Walk**
  (alternating paws, bob, lean and dust). Speech bubbles and "CHOMP!" text are
  gone.
* Blue eyes, visible fangs and tongue on hiss/bite, purple rim light.
* Tamagotchi-style XP, levels, bond and a passport screen.
* **Hunger / Energy / Mood** stats (persisted, slow decay): feed, play, pet and
  rest from **DeepKit → Nyx stats** or the command palette.
* **Cat Play** (off by default): after 7 s idle Nyx plays with a ball or chases
  a mouse. Enable it in **Settings → Power → Cat Play**.
* After 20 s idle Nyx dozes off (unless Cat Play is on).

### Command palette
Hold **M5** on the home screen (or open **Main menu → Commands**) to reach every
action in one place: 9 categories, **108 commands (93 handlers)**, a text
**Search…** entry, recent commands on top and the current value shown next to
toggles.

* **Quick** — Bad Portal, WiFi/BLE scan, IR TV power, **IR search nearby**,
  command search, Ducky demo, Snake, Tools, passport, theme, Cat Play, Eco,
  sleep, restart.
* **Wireless** — Bad Portal, portal config, captures, WiFi/BLE spam, scanners,
  Web Files, radio off.
* **Infrared** — **search nearby (smart)**, step scan, blast power codes, IR
  sniffer, found devices, universal remotes, plus one-tap TV power/mute/volume,
  AC off, audio, projector, fan, LED, monitor, Blu-ray and IR repeat.
* **Bad KB** — menu, Ducky demos, mouse demo.
* **Apps** — Snake, dice, clock, flashlight and the Tools menu (stopwatch,
  timer, password generator, random/8-ball, Morse SOS, unit converter, Grove
  I2C scan, power dashboard).
* **Nyx** — hiss, bite, happy, play, chase, sleep, wake, pet, feed, stats,
  passport, Cat Play, unlock animations, level override, reset XP.
* **Display** — theme next/previous (16 themes), brightness, menu style,
  language, cycle animations, animation speed, battery percent, Eco level,
  screen off.
* **Power** — auto sleep, sleep now, restart, battery info.
* **System** — main menu, settings, DeepKit, apps, wireless, about, battery,
  memory, storage, MAC, IP, uptime, chip, flash, save settings, format storage,
  factory reset.

### IR search nearby (smart)
IR is one-way, so “search nearby” is honest: DeepKit blasts the known power
codes for the selected device type, shows the protocol and progress, and you
press **OK** the moment the device reacts. The hit is saved to
`/ir/found.txt` and appears under **IR → Found devices** for one-tap replay.
* **Smart scan** — one power code every ~1.3 s; press OK on reaction.
* **Step scan** — one code at a time with a 4 s confirmation window.
* **Blast power codes** — sends every power code, Back stops.
* **IR sniffer** — decodes NEC/Samsung/RC5/RC6/Sony/Panasonic/Pioneer and
  matches the database, showing e.g. “TVs / Power”.
* **Found devices** — replay or clear saved hits.
* **TV-B-Gone full DB** — the complete Bruce `WORLD_IR_CODES.h` regional
  tables (NA/Asia and EU/AU/NZ), sent with real 38 kHz timing. Back stops.
* **Universal codes full DB** — all Bruce universal parsed + raw power-off
  codes, including projectors, fans, Roku, Xiaomi and generic TVs.

### Power / battery
* **Settings → Power → Auto Sleep**: Off / 15 / 30 / 60 / 120 s (default 30 s).
  When idle, DeepKit powers the PMIC rails down (near-zero draw) and reboots on
  the power button. On USB it falls back to ESP deep sleep that wakes on either
  button. Auto sleep is skipped while the battery is charging.
* **Eco Level** (default **Balanced**):
  * **Off** — 80 MHz, normal animation.
  * **Balanced** — 40 MHz after 15 s, mascot freezes.
  * **Max** — 40 MHz after 8 s, animation ticks at half rate, panel sleep
    capped at 15 s.
  * **Ultra** — 40 MHz after 4 s, animation ticks at quarter rate, panel sleep
    capped at 10 s.
  The first key restores 80 MHz and wakes the panel instantly.
* The panel is put to **sleep** (not just dimmed) after the screen timeout, and
  wakes on the first press with a forced redraw.
* The panel is repainted only when something changes, the speaker amp is
  stopped when sound is off, and Wi-Fi/BT are shut down after each wireless tool.
* Brightness and screen timeout are separate settings.

### Bruce menu (hardware-honest parity)
The main menu has a **Bruce** entry that mirrors the pr3y/Bruce menu tree:
WiFi, Bluetooth, RF, NRF24, LoRa, FM, Infrared, Ethernet, GPS, RFID/NFC,
File, Scripts, Clock, Others, Wire Tools and Config.

Implemented on the M5StickS3 hardware:
* **WiFi** — connect to an AP, start an AP, AP info, target scan, Evil Portal,
  WiFi beacon spam, passive packet monitor with channel hopping, channel
  analyzer, Web Files.
* **TCP tools** — **Client TCP** (host/port, send a line, read the reply),
  **Listen TCP** (server on a chosen port, shows incoming data) and **TelNET**
  (TCP client preset to port 23). These need an active WiFi connection.
* **WiFi defense (passive, real)** — **Deauth Detect** counts deauth/disassoc
  frames and shows the source MAC; **NetCut Detect** watches ARP replies and
  flags a gateway IP whose MAC changes; **ARP Hosts** listens for ARP replies
  and lists IP/MAC pairs; **Rogue AP Detect** flags duplicate SSIDs and open
  twins; **Jam/Noise Monitor** shows per-channel congestion and RSSI; **WiFi
  Audit** writes `/wifi/audit.txt` with encryption, channel, RSSI and duplicate
  counts. These only listen; they never inject frames.
* **Bluetooth** — BLE scan/sniffer, BLE spam, Bad BLE / BLE keyboard (Bad KB),
  real iBeacon advertiser (UUID/major/minor, no pairing).
* **Infrared** — TV-B-Gone full regional database, universal parsed/raw
  database, custom universal/learn, IR read and found devices.
* **Wire Tools** — UART terminal on Grove G9/G10, I2C scan, voltage multimeter.
* **Clock / File / Config** — clock, timer, stopwatch, LittleFS browser, WebUI,
  display/power/system settings, about.

### Bruce parity matrix

| Bruce area | DeepKit status |
| --- | --- |
| IR TV-B-Gone + universal database | **ported** (full `WORLD_IR_CODES.h`) |
| IR custom/learn/read/sniffer | **ported** |
| IR jammer | not included (RF jamming) |
| WiFi scan/connect/AP/portal/spam/packet/channel/TCP/defense | **ported** |
| WiFi deauth/NetCut/Responder/WiFite/SDR | not included (active DoS/credential theft) |
| BLE scan/spam/iBeacon/Bad KB | **ported** |
| RF, NRF24, LoRa, FM, GPS, Ethernet, RFID/NFC | needs external hardware; listed unavailable |
| Microphone/speaker apps | hardware present; not yet ported |

Everything that needs a missing radio (CC1101, NRF24, LoRa, FM, GPS, Ethernet,
PN532) is listed with the exact reason instead of a fake success screen.
Active attacks — deauth flooding, NetCut/ARP poisoning, Responder credential
capture, WiFite and RF jamming — are deliberately **not implemented**. The
passive detectors above are the safe, working alternative. Nothing in this menu
pretends to work.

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

| | Original port | DeepKit 5.2 |
|---|---|---|
| App binary | 3.21 MB (96 % of a 3 MB partition) | **2.58 MB (41 % of the 6 MB app partition)** |
| Mascot data | 40 580 lines of dolphin frames | 56 cat frames + 16 boot frames, 4-bit RLE (~260 KB) |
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
python3 tools/gen_cat_ref.py # regenerate gen_cat.cpp from the reference art
python3 tools/gen_boot.py    # regenerate gen_boot.cpp + boot previews
python3 tools/sim.py         # decode the real C assets and render screens
bash tools/test_host.sh      # 2.27M host checks under ASan + UBSan
python3 tools/test_logic.py  # 653 source, asset, boot, walk, IR, TCP, flasher and zip checks
python3 tools/package.py     # rebuild the release zip
```

`tools/test_host.cpp` compiles `core_logic.h` on the host with
`-fsanitize=address,undefined` and fuzzes the DNS responder, the RLE decoder,
the level table, sleep/pet decisions, the RGB565 palette, the command-search
matcher, IR power-name detection, eco timings and protocol ranking.
`tools/sim.py` parses the generated `gen_cat.cpp`, `gen_boot.cpp` and
`gen_icons.h`, decodes the actual RLE/XBM data and composites the screens.
If a frame is corrupt, the screenshots break too.

Screenshots are in `screenshots/`: home (idle/hiss/bite/play/chase/sleep/happy),
boot (box/jump/stretch/logo), home (idle/walk/hiss/bite/play/chase/sleep/happy)
with the box, commands/search/tools, IR discovery/sniffer, Nyx stats, DSi and
list menus, Bruce/WiFi/defense, settings, power, Bad Portal and passport.

---

## Layout

```
download.bat                  one-click Windows flasher
dist/DeepKit-M5StickS3-8MB.bin  prebuilt 8 MB image
firmware/MomentumS3/          Arduino sketch
  MomentumS3.ino              setup, menus, boot
  commands.h                  command palette (9 categories, 108 commands, search)
  core_logic.h                pure logic shared with the host tests
  app_extras.h                stopwatch, timer, password, I2C, power, ...
  desktop.h                   Nyx mascot, box home, walk, passport
  gen_cat.cpp/.h              4-bit RLE cat frames (generated)
  gen_boot.cpp/.h             boot animation frames (generated)
  app_bruce.h                 Bruce-style menu tree (hardware-honest)
  app_portal.h                Bad Portal
  app_wireless.h              Wi-Fi / BLE spam
  app_tools.h                 apps + web files
  app_infrared.h / ir.h       IR
  world_ir_codes.h            Bruce TV-B-Gone + universal IR database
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
the wireless tooling are inspired by **Bruce**. `world_ir_codes.h` is the
Bruce TV-B-Gone/universal database (CC BY-SA 2.5, Bruce project GPL-3.0).
Nyx, the box home, the colour renderer and the power/sleep logic are new for
this port.

No Sub-GHz, NFC, 125 kHz RFID, iButton, U2F or GPIO: the M5StickS3 has no such
hardware.
