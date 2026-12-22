# DeepKit feature inventory

DeepKit is a Bruce-based firmware for the M5StickS3 (ESP32-S3, 8 MB flash,
240x135). This file explains **what every category does**, **whether it works
on a bare StickS3**, and **what hardware it needs**. It is written from the
real menu sources (`src/core/menu_items` and `src/modules`), not from a wish
list.

## Two images: full and lite

| Image | Contents |
| --- | --- |
| `DeepKit-M5StickS3-8MB.bin` | **Full** - every menu, including external-module menus. |
| `DeepKit-M5StickS3-8MB-lite.bin` | **Lite** - bare-StickS3 build. RF, NRF24, LoRa, FM, GPS, RFID and Ethernet are removed from the menu, pin settings, startup apps, file actions and serial CLI. |

Current images: full **4,841,696 B**, lite **4,371,664 B**. That is 58% (full)
and 52% (lite) of the 8 MB flash; the app fills about 93% (lite: 84%) of the
5 MB app partition. The six Games & Tools apps add only about 11 KB to the
lite image. Nyx is a generated 35x30
line-art cat head (2 colours: black fill, white outline) drawn at 3x with
run-length writes: pointed ears, slightly angry slanted eyes, tiny nose and
grumpy mouth, short whiskers. There is no animation loop. The 56-icon menu set
is 1-bit, so the visual layer stays small.

`installer.bat` and `flash.sh` ask which image to flash. **Lite is the
default.** The installer cannot detect modules over USB, so choose lite
unless you really have the external hardware.

## What the bare StickS3 has

| Built in | Not built in |
| --- | --- |
| ESP32-S3, 8 MB flash, 240x135 IPS | Sub-GHz RF (CC1101) |
| Two buttons (M5, Side) + power | NRF24L01 |
| IMU, microphone, speaker | LoRa (SX127x) |
| WiFi 2.4 GHz, BLE 5 | FM (Si4713 / RDA5807) |
| IR TX (GPIO46) and IR RX (GPIO42) | GPS (UART module) |
| USB-C (CDC/HID), battery/PMIC | RFID/NFC (PN532, MFRC522, ST25R3916, Chameleon) |
| LittleFS (1.9 MB) | Ethernet (W5500) |
| Grove I2C/UART/GPIO | SD card (optional) |

## Status legend

- **Built in** - uses only hardware on the bare StickS3; expected to work.
- **Needs module** - the menu exists, but the radio/tag reader is not on the
  board. It will not do anything useful without that module.
- **Active** - transmits, injects or jams. Use only on equipment you own or
  have written permission to test.
- **Not hardware-tested here** - there is no physical StickS3 in the build
  environment. Build, image and asset checks pass; on-device behaviour still
  needs a real device.

## Main menu (six category tiles)

| Tile | Opens | Bare StickS3 |
| --- | --- | --- |
| **Wireless** | WiFi, Bluetooth, RF, NRF24, LoRa, FM, Ethernet | WiFi/BT built in; the radios need modules |
| **IR Remote** | IR: TV-B-Gone, Custom IR, Epson Projector, IR Read, IR Jammer, TX/RX pins | Built in |
| **Files** | Files (LittleFS/SD, mass storage, WebUI, send/receive) and Scripts (JS) | Built in |
| **Hardware** | Extras, Games & Tools, Clock, Pin Tools, GPS, RFID | Extras/Games & Tools/Clock/Pin Tools built in; GPS/RFID need modules |
| **Nyx** | The Nyx home screen and category rail | Built in |
| **System** | Clock, brightness, Web UI, deep sleep, display/UI, LED, audio, system, power, about | Built in |

A footer under the grid shows `M5 next   Side prev`. Each tile opens a
one-level submenu and returns to the grid on Back. The **lite** image removes
RF, NRF24, LoRa, FM, Ethernet, GPS and RFID from the Wireless and Hardware
tiles, and also hides their pin settings, startup apps, file actions and
serial CLI commands.

## Module details

| # | Menu | What it does | Bare StickS3 |
| --- | --- | --- | --- |
| 1 | WiFi | Connect/AP, Web UI, attacks, Evil Portal, TCP/Telnet/SSH, sniffer, analyzer, Wireguard, WiFite, pass recovery | Built in |
| 2 | Bluetooth | BLE scan/sniffer/spam, Bad BLE, BLE keyboard, media keys, presenter, iBeacon, Ninebot | Built in |
| 3 | RF | Sub-GHz scan/copy, RAW record, listen, brute force, jammer, spectrum, ProtoPirate | Needs module (CC1101) |
| 4 | NRF24 | MouseJack, NRF jammer, spectrum, info, pins | Needs module (NRF24L01) |
| 5 | LoRa | Chat, frequency, username | Needs module (SX127x) |
| 6 | FM | FM spectrum, broadcast, hijack TA | Needs module (Si4713/RDA5807) |
| 7 | IR | TV-B-Gone, Custom IR, Epson projector, IR Read, IR Jammer | Built in |
| 8 | Ethernet | DHCP starvation, MAC flooding, scan hosts | Needs module (W5500) |
| 9 | GPS | Tracker, Wardriving, scan WiFi/BLE/both, baud, pins | Needs module (UART GPS) |
| 10 | RFID | Read/scan tags, 125 kHz, EMV, NDEF, SRIX, PN532, Chameleon | Needs module |
| 11 | Files | LittleFS/SD browser, mass storage, WebUI, send/receive file/commands | Built in |
| 12 | Scripts | JavaScript interpreter, Web UI upload/delete | Built in |
| 13 | Clock | Clock, timer, back/exit | Built in (no battery RTC) |
| 14 | Extras | USB HID, USB keyboard/clicker/U2F, Shark Game, microphone, record, spectrum, QR, Key Reader | Mostly built in |
| 15 | Games & Tools | Snake, Dino Run, Dice, Stopwatch, Flashlight, Password Gen | Built in |
| 16 | Pin Tools | I2C scan, SPI scan, serial monitor, JTAG scan, measure | Built in (probes) |
| 17 | Nyx | Static line-art Nyx cat head (black cat, white outline, slightly angry eyes), clock/battery HUD, DeepKit / S3 wordmark, category rail | Built in |
| 18 | System | Clock, brightness, Web UI, auto sleep, idle CPU, deep sleep, display/UI, LED, audio, power, about | Built in |

## Category details

### WiFi - built in

**What it does:** connects to an AP or starts an AP, shows AP info, runs the
browser Web UI, scans and attacks nearby networks, captures handshakes, runs
Evil Portal, and offers TCP/Telnet/SSH/SOCKS4/Wireguard clients.

**Tools:** Connect to WiFi, Start WiFi AP, Turn Off WiFi, AP info, **Web UI
(AP)**, **Web UI (WiFi)**, Wifi Atks (Beacon SPAM, Capture Handshake, Clone
Portal, Custom SSIDs, Deauth, Deauth All Clients, Deauth Flood, Deauth Target
List, Deauth+Clone, Deauth+Clone+Verify, Enhanced Deauth, Funny SSID, Karma
Attack, Random SSID, Ricky Roll, Single SSID, Station Deauth, Target Atks),
Evil Portal (add/remove evil WiFi, allow `/creds`/`/ssid`, display endpoints,
password mode, rename endpoints, gateway IP), NetCut, Listen TCP, Client TCP,
SOCKS4 Proxy, TelNET, SSH, Sniffer, Channel Analyzer, Dual Band Analyzer
(C5 only), Jam Detect, SDR, Scan Hosts, Wireguard, Responder, Brucegotchi,
WiFite, WiFi Pass Recovery, Change MAC.

**Notes:** the deauth/beacon/portal tools are **active**. Use them only on
your own network or with permission. The Web UI is the safe, useful part for
normal use.

### Bluetooth - built in

**What it does:** scans BLE devices, sniffs advertisements, spams BLE
advertisements, emulates a BLE keyboard (Bad BLE), sends media keys, acts as
a presenter, advertises an iBeacon, talks to Ninebot scooters and disconnects
devices.

**Tools:** BLE Scan, BLE Sniffer, BLE Spam, BLE Suite, Bad BLE, BLE Keyboard,
Media Cmds, Presenter mode, iBeacon, Ninebot, Disconnect.

**Notes:** BLE spam and Bad BLE are **active**. BLE keyboard needs a host to
pair with. iBeacon is a real advertiser (UUID/major/minor).

### RF (Sub-GHz) - needs a CC1101 module

**What it does:** receives and copies 315/433/868/915 MHz remotes, records raw
signals, listens, brute-forces, jams, shows a spectrum/waterfall, and runs
ProtoPirate.

**Tools:** Scan/copy, Record RAW, Listen, Bruteforce, Jammer, Spectrum, RSSI
Spectrum, Spectogram, SquareWave Spec, Custom SubGhz, ProtoPirate, RF Module,
RF Frequency, TX/RX pins.

**Notes:** the StickS3 has no Sub-GHz radio. Without a CC1101 (SPI) module the
menu cannot receive or transmit. The jammer is **active** and illegal in many
countries.

### NRF24 - needs an NRF24L01 module

**What it does:** MouseJack (wireless keyboard/mouse injection), NRF jammer,
2.4 GHz spectrum, module info and pin config.

**Tools:** MouseJack, NRF Jammer, Spectrum, Information, Config pins.

**Notes:** needs an NRF24L01 on SPI. MouseJack only works against vulnerable
devices you own. The jammer is **active**.

### LoRa - needs an SX127x module

**What it does:** text chat between two LoRa sticks, frequency selection and
username.

**Tools:** Chat, Change Frequency, Change username.

**Notes:** needs an SX1276/78 module. Chat needs a second LoRa device.

### FM - needs an Si4713 / RDA5807 module

**What it does:** FM spectrum, standard/reserved broadcast, stop broadcast,
and TA (traffic announcement) hijack.

**Tools:** FM Spectrum, Brdcast std, Brdcast rsvd, Brdcast stop, Hijack TA.

**Notes:** the StickS3 has no FM radio. Broadcasting/hijacking is **active**
and regulated; use only with a licence/permission.

### IR - built in

**What it does:** sends and receives infrared. TV-B-Gone blasts the Bruce
regional power-code database; Custom IR sends parsed or raw codes; Epson
Projector has 34 ready codes; IR Read decodes NEC/Samsung/RC5/RC6/Sony/
Panasonic/Pioneer; IR Jammer is frequency-adjustable.

**Tools:** TV-B-Gone, Custom IR, **Epson Projector**, IR Read, IR Jammer,
IR TX pin, IR RX pin, IR TX repeats.

**Notes:** the StickS3 has an IR LED on GPIO46 and a receiver on GPIO42. The
jammer is **active**.

### Epson projector IR - built in

**Menu:** IR -> Epson Projector. NECext. The `83 55` table is checked against
the Flipper-IRDB Epson EB-695Wi profile and the Epson PowerLite code table.
The `81 03` address uses its confirmed `F0 0F` power toggle; it does not reuse
the `83 55` table.

**Shutdown:** `Shutdown (discrete off)` sends the discrete Power Off code
(`91 6E`) twice to `83 55` only. It never sends a toggle and never uses the
unconfirmed `81 03` address, so it cannot turn the projector back on. The top
level also has Power Off, Power toggle (`90 6F`), Freeze (`92 6D`) and A/V Mute
(`93 6C`) on `83 55`, plus Power toggle (`F0 0F`) on `81 03`.

**Full remote:** `Full remote (83 55)` lists the verified table:

| Button | Code | Button | Code |
| --- | --- | --- | --- |
| Power (toggle) | `90 6F` | Power Off | `91 6E` |
| Freeze | `92 6D` | A/V Mute | `93 6C` |
| Source Search | `8C 73` | Video / HDMI | `70 8F` |
| Input A / Component | `71 8E` | D4 / SCART | `7E 81` |
| HDMI 1 | `73 8C` | HDMI 2 | `77 88` |
| USB | `76 89` | Computer | `94 6B` |
| S-Video | `9C 63` | Input B / PC | `9D 62` |
| Auto | `9E 61` | **LAN / Screen Mirror** | `74 8B` |
| Menu | `9A 65` | Esc | `84 7B` |
| Enter | `85 7A` | Up | `B0 4F` |
| Down | `B2 4D` | Left | `B3 4C` |
| Right | `B1 4E` | Aspect | `8A 75` |
| Color Mode | `8F 70` | Memory | `8B 74` |
| Zoom In | `88 77` | Zoom Out | `89 76` |
| Contrast | `2C D3` | Color Temp | `2D D2` |
| Volume Up | `98 67` | Volume Down | `99 66` |
| Home / Help | `95 6A` | User | `9F 60` |

**Shut down:** Power Off (`91 6E`) or Power toggle (`90 6F`). The
`Shutdown (discrete off)` entry sends only the verified discrete off code on
`83 55`.
**Screen mirroring:** LAN / Screen Mirror (`74 8B`) is the remote's LAN button;
it selects Screen Mirroring on models that have that source.
**Correction:** `70 8F` is Video / HDMI, not a dedicated HDMI 1. HDMI 1 is
`73 8C`. The old D4 code `72 8D` was wrong; the PowerLite table gives `7E 81`.
The old Gamma entry duplicated `7E 81`, so it is gone.

### Ethernet - needs a W5500 module

**What it does:** DHCP starvation, MAC flooding and host scanning over a
wired W5500 interface.

**Tools:** DHCP Starvation, MAC Flooding, Scan Hosts.

**Notes:** no Ethernet jack on the StickS3. The attacks are **active**.

### GPS - needs a UART GPS module

**What it does:** shows a GPS tracker, logs wardriving data, scans WiFi/BLE/
both while moving, and sets the baud rate and pins.

**Tools:** GPS Tracker, Wardriving, Scan WiFi Networks, Scan BLE Devices,
Scan Both, Baudrate, GPS Pins, Config.

**Notes:** needs a GPS module on UART. The StickS3 has no GPS.

### RFID / NFC - needs a reader module

**What it does:** reads and scans tags, reads 125 kHz, reads EMV cards, reads/
writes/emulates NDEF, erases data, loads files, adds MIF keys, runs the SRIX
tool, talks to PN532 over BLE/UART, Chameleon and Amiibolink.

**Tools:** Read tag, Scan tags, Read 125kHz, Read EMV, Write NDEF, Emulate
NDEF, Erase data, Load file, Add MIF Key, SRIX Tool, PN532 BLE, PN532 UART,
Chameleon, Amiibolink, RFID Module, Config.

**Notes:** the StickS3 has no NFC reader. Needs PN532, MFRC522, ST25R3916,
Chameleon or a compatible module. EMV reading is sensitive; use only on your
own cards.

### Files - built in

**What it does:** browses LittleFS and an optional SD card, exposes mass
storage, starts the Web UI, and sends/receives files or commands over serial.

**Tools:** LittleFS, SD Card, Mass Storage, WebUI, Send File, Recv File,
Send Cmds, Recv Cmds, Connect.

**Notes:** LittleFS is 1.9 MB; SD needs a card and pins.

### Scripts - built in

**What it does:** loads and runs JavaScript files from LittleFS/SD with the
mquickjs interpreter. The same scripts folder is reachable from the Web UI.

**Tools:** Load..., Delete...

**Notes:** useful for automation; scripts can call the firmware API. **Load...**
lists `.js`, `.bjs` and `.bin` scripts and runs the chosen one; **Delete...**
lists the same scripts, asks Keep / Delete and removes the chosen one. From a
phone, open the Web UI -> **Scripts** -> `Upload script` to copy a script to the
stick, tap play to run it, tap the name to edit it and run, or use `Select` to
tick several scripts and remove them with one `Delete (n)`.

### Clock - built in

**What it does:** clock, timer, back/exit.

**Tools:** Clock, Timer, Back to Clock, Exit.

**Notes:** the StickS3 has no battery-backed RTC; time is set manually or via
WiFi/NTP.

### Extras - mostly built in

**What it does:** USB HID payloads, USB keyboard, USB clicker, USB U2F,
Shark Game, microphone, record, spectrum, QR codes and Key Reader.

**Tools:** BadUSB, USB Keyboard, USB Clicker, USB U2F, Shark Game,
Microphone, Record, Spectrum, QR Codes, Key Reader.

**Notes:** USB HID works over the USB-C port. Microphone/record use the
built-in mic. Key Reader needs a probe on GPIO.

### Games & Tools - built in

**What it does:** small programs that live in flash and need only the screen
and the two buttons (M5 and Side). No SD card, WiFi or module is required.
The menu sits in **Hardware** right after **Extras**.

**Tools:**

| App | Controls | What it does |
| --- | --- | --- |
| **Snake** | M5 = one row up, Side = one row down, hold M5 = pause, hold Side = exit | The snake moves left/right and wraps at the side walls. Every yellow dot grows it by one and makes it a little faster (step 230 ms down to 110 ms). Score on the top bar; game over card with `M5 = retry`. |
| **Dino Run** | M5 = jump, hold Side = exit | Endless runner: a lilac pixel dino jumps over cacti of random height (16-25 px) on a dim lilac ground line. Score rises per cactus passed; speed rises from 2.2 to 4.6 px per 22 ms frame. Best score is kept for the session. |
| **Dice** | M5 or Side = roll, hold Side = exit | Two white rounded dice with black pips, 8-frame tumble, then the face values and `TOTAL n` on a 2x label. |
| **Stopwatch** | M5 = run/stop, Side = lap (running) or reset (stopped), hold Side = exit | Lilac `MM:SS.cc` timer at text size 3 (white when stopped), `RUNNING` / `STOPPED` status and the last lap time. While running it refreshes the idle timer, so the panel stays lit. |
| **Flashlight** | hold Side or hold M5 = exit | White panel at 100% backlight. The exit hint fades after 4 s; leaving restores the saved brightness. It keeps the idle timer fresh and re-applies 100% if the panel was dimmed. |
| **Password Gen** | pick 8/12/16/24 on the list; M5 = new password, Side = back | Random password with at least one uppercase letter, one lowercase letter, one digit and one symbol, shuffled with the ESP32 hardware RNG (`esp_random()`). Ambiguous characters (`I`, `l`, `O`, `0`, `o`, `1`) are left out. Shown in size-2 monospace lines of 8 characters. |

**Notes:** the apps draw with the shared DeepKit palette (dark plum, lilac
title, lilac and pink accents) and work in the lite image too. They are
plain C++ (`src/modules/others/mini_apps.cpp`), so they start instantly and
need no script file. The larger Bruce sample scripts (`Arcade games`,
`Highway Racer`, `Calculator`, `Pong`, `Space Shooter`, ...) are still in
`sd_files/scripts/` and run from **Scripts** when copied to LittleFS or
an SD card.

### Pin Tools - built in with probes

**What it does:** serial monitor, I2C scan, SPI scan, JTAG scan and measure.

**Tools:** Serial Monitor, I2C Scan, SPI Scan, JTAG Scan, Measure.

**Notes:** works with the Grove/pin header; some tools need probes or a
target board.

### Boot, Nyx home and categories - built in

**What it does:** a Nyx boot splash, the static Nyx home screen and the
category rail/grid.

- **Boot:** the portrait splash shows the Nyx cat head above `DEEPKIT`, which
  types itself in with a cursor; `hacker cat firmware`, `booting nyx...` and a
  filling progress bar follow. Any key skips it. Nyx, the wordmark, cursor and
  bar are the generated glyph and primitives.
- **Nyx (home screen):** the static Nyx cat head - a black cat with a white
  outline, pointed ears, slightly angry slanted white eyes, a tiny nose and
  grumpy mouth, and short whiskers - sits above the small **DeepKit / S3**
  wordmark. The clock is top-left; the battery percentage and bar are
  top-right and refresh twice a second. No animation loop runs; the glyph is
  35x30 pixels drawn at 3x (105x90) from `tools/gen_nyx.py`
  (`src/core/deepkit_nyx_data.cpp`).
- **Controls:** **M5** (short or long) slides the category rail in from the
  right; **Side** (short or long) leaves Nyx and opens the normal main menu.
  In the rail, **M5** next, **Side** previous, **hold M5** selects, **hold Side**
  closes, **Nyx** closes the rail (the home screen already shows the cat) and
  **All apps** opens the classic grid. Modules open in the rotation saved in
  Flip Screen; the home screen itself is always landscape. The configured idle
  timeout still enters real deep sleep.
- **Category rail:** Wireless, IR Remote, Files, Hardware, Nyx and System, plus
  All apps. It is drawn over the home screen and opens the real menus directly,
  so it is a launcher, not a second copy. **All apps** keeps the six-card 3x2
  grid with its one-level submenus. System > Hide/Show Apps can hide a whole
  category or a single module; a hidden category is dimmed in the rail and does
  not open from it.
- **Battery:** the home screen runs at 80 MHz. The idle policy drops the rest
  of the UI to 80 MHz after 3 s and enters deep sleep after the configured
  timeout (30 s by default, or 15 s with Battery Saver). The Deep Sleep entry
  shows only the static Nyx cat head, no text, for about two seconds before
  the screen goes dark and the stick sleeps. One press of **M5** or **Side**
  after that wakes the stick.
- **Theme:** dark plum background (`0x1063`), lilac primary accent (`0xE4BF`),
  pale lilac secondary (`0xFF3F`), pink highlights and near-white text. One
  generated 16x16 icon set is used by the rail, grid, list rows, status bar and
  cat tile. The boot splash, Games & Tools, deauth overlays, dialog buttons and
  status stripes use the same colours; red stays only for warnings such as a
  low battery.
- **Menu cards:** every list row is a rounded card with a 14x14 icon badge, a
  selected accent bar and a chevron; the selected row is the theme primary with
  white text. Carousel menus put the focused label on a soft card. Dialog
  buttons are pills with a clear selected state.

### System - built in

**What it does:** clock, brightness, Web UI, deep sleep, flip screen, display/
UI, LED config, audio config, system config, power, about.

**Tools:** Clock, Brightness, Web UI, Deep Sleep, Flip Screen, Display & UI,
LED Config, Audio Config, System Config, Power, About, Advanced, Main Menu.

**Notes:** Power -> **Auto Sleep** sets the idle timeout (Off/15/30/60/120 s,
default 30 s). Power -> **Idle CPU** sets the idle clock (240/160/120/80 MHz,
default 80 MHz). After 3 s without a key the CPU drops to the idle clock; any
key restores 240 MHz. Power -> **Battery Saver** sets 15 s sleep, 80 MHz, 60%
brightness and a 30 s dimmer in one press; **Balanced** restores 30 s sleep,
80 MHz, 100% brightness and a 60 s dimmer. The configured timeout enters real
ESP deep sleep. Before `esp_deep_sleep_start()` it silences the speaker and
microphone, shuts the ES8311 codec and the speaker amplifier, puts the BMI270
IMU into suspend (advanced power save on, accel/gyro/temp/aux off, about
3.5 uA), unmounts the SD card, cuts the Grove 5V boost, drives the IR LED low,
parks the module chip selects, puts the LCD panel to sleep, detaches the
backlight PWM and drives its pin low, calls `esp_wifi_stop()` and disables the
Bluetooth controller. Both buttons are armed as EXT1 low-level wake sources
with RTC pull-ups, so one press of M5 or Side (GPIO11/12) starts the stick
again. Charging keeps it awake.

### Web UI - built in

**What it does:** a real AsyncWebServer that lets a browser control the stick.

- **Start:** System -> Web UI, WiFi -> Web UI (AP/WiFi), or startup app WebUI.
- **AP:** `DeepKitNet` / `deepkitnet`, open `http://172.0.0.1` or
  `http://deepkit.local`.
- **WiFi:** open the IP shown on the stick.
- **Login:** `admin` / `deepkit` (change it in the Web UI Settings dialog).
  A banner in the Web UI warns while the default login or the default AP
  password `deepkitnet` is active.
- **Hardening:** 5 failed logins pause logins for 30 s, the session cookie is
  `HttpOnly; SameSite=Strict`, tokens come from the ESP32 hardware RNG, there
  is no wildcard CORS header, and `/wifi` is POST only and does not echo the
  password back.
- **Endpoints:** `/getscreen` (live screen), `/cm` (terminal/commands),
  `/listfiles`, `/file`, `/edit`, `/upload`, `/rename`, `/systeminfo`,
  `/wifi` (POST), `/reboot`, `/scripts`.
- **Scripts from a phone:** the `Scripts` button on the storage bar opens the
  scripts folder used by the on-device Scripts menu (SD first, then LittleFS;
  `/scripts` on LittleFS is created on first use). `Upload script` copies a
  file from the phone into the folder on screen; play runs a script; the name
  opens the editor and `Save & Run` saves then runs it; `Select` turns the
  list into a picker for `.js`, `.bjs` and `.bin` files (`Select all` /
  `Clear`) and `Delete (n)` removes the ticked scripts after one confirmation.
  Other files stay visible but cannot be ticked. Uploads and every file route
  reject unsafe paths (`..`, `\`, absolute names) and a failed upload returns
  HTTP 500 instead of retrying.
- **Size:** `index.html`, `index.css` and `index.js` are minified and stored
  gzip-compressed inside the firmware; all three assets together use about
  17 KB of flash.
- **Theme:** the Web UI CSS uses the same lilac accent (`#e695ff`) on a dark
  plum background (`#17111f`), so the page matches the device theme.

## Full vs lite

| Menu | Full | Lite | Bare StickS3 |
| --- | --- | --- | --- |
| WiFi | yes | yes | yes |
| Bluetooth | yes | yes | yes |
| RF | yes | no | needs CC1101 |
| NRF24 | yes | no | needs NRF24L01 |
| LoRa | yes | no | needs SX127x |
| FM | yes | no | needs Si4713/RDA5807 |
| IR | yes | yes | yes |
| Ethernet | yes | no | needs W5500 |
| GPS | yes | no | needs UART GPS |
| RFID | yes | no | needs reader |
| Files | yes | yes | yes |
| Scripts | yes | yes | yes |
| Clock | yes | yes | yes |
| Extras | yes | yes | mostly |
| Games & Tools | yes | yes | yes |
| Pin Tools | yes | yes | yes (probes) |
| Nyx | yes | yes | yes |
| System | yes | yes | yes |
| Web UI | yes | yes | yes |

Lite also hides external-module pin settings, startup apps, `.sub`/Wigle file
actions and the `rf` and `rfid` serial CLI commands. Host scanning (`Scan
Hosts`), ARP spoofing and poisoning, per-host station deauth, the `arp` serial
CLI command, Bluetooth, IR and Scripts stay in lite: they use only the
built-in WiFi, BLE, IR LED/receiver and USB.

## Parity with upstream Bruce

The menu tree was checked against the current Bruce `main` sources for
M5StickS3 (`src/core/menu_items` and `src/modules`). Every upstream menu and
tool is present in DeepKit: WiFi, Bluetooth, RF, NRF24, LoRa, FM, IR,
Ethernet, GPS, RFID, Files, Scripts, Clock, Extras, Pin Tools and System,
including the upstream app-store installer in **System**. DeepKit adds the
Epson projector remote, the **Games & Tools** apps, the Nyx home screen and
category rail, the Web UI script upload/delete flow and the on-device
`Scripts -> Delete...` entry.

What Bruce ships as separate SD-card programs is not baked into the firmware:
`sd_files/scripts/` keeps the sample JavaScript programs (`dino_game.js`,
`Snake_Stick_CoreS3.js`, `M5stickcplus2_arcade-games.js`,
`M5stickcplus2_calculator.js`, `highway_racer.js`, `pingpong.js`,
`space_shooter.js`, `Tamagochi`, `gifs.js`, `browser_bruce.js`,
`crypto-prices.js`, `dtmf.js`, the IR/RF/WiFi brute-force scripts and
`ir2keys.js`). Copy the ones you want to the stick (SD card or LittleFS
`/scripts`) and start them from **Scripts**; Snake and Dino Run also exist as
native flash apps in **Hardware -> Games & Tools**.

The release page ships those SD-card files as `DeepKit-SDFiles-v<version>.zip`.
Unzip it at the SD card root: `/BruceIR` holds the `.ir` libraries (the folder
**IR -> Custom IR** opens first), `/scripts` holds the JS samples (found by
**Scripts** and the Web UI Scripts tab), `/portals` holds the Evil Portal HTML
templates, `/wordlists` holds the starter wordlist for **WiFi Pass Recovery**
and `BadUSB and BlueDucky/` holds the DuckyScript samples. Captures are saved
under `/BrucePCAP/handshakes`.

## Momentum / old DeepKit parity

The old Momentum/DeepKit sketch (branch `pre-bruce-backup`) had some things
the Bruce base does not have.

| Old feature | In DeepKit now? |
| --- | --- |
| Nyx home screen | **Yes** (static line-art Nyx cat head, clock/battery HUD + category rail) |
| Nyx XP / levels / bond / hunger / energy / passport | **No** (not implemented) |
| Command palette (108 commands, search) | **No** |
| IR "search nearby" smart/step scan | **No** (Bruce has TV-B-Gone, Custom IR, Epson) |
| 16 themes | **Partly** (Bruce theme system; DeepKit lilac/pink palette by default) |
| Bad Portal | **Yes** (Evil Portal) |
| WiFi/BLE spam and scanners | **Yes** |
| Web Files | **Yes** (Web UI file manager) |
| Bad KB / Ducky | **Yes** (BadUSB/BLE) |
| Snake / Dice / Flashlight / Stopwatch / Password gen | **Yes** (Hardware -> Games & Tools, native C++, no SD card) |
| Timer | **Yes** (Hardware -> Clock -> Timer, with sound alarm) |
| Calculator / Pong / Space Shooter / Highway Racer / Arcade | **No built-in** (the JavaScript versions in `sd_files/scripts/` run from Scripts) |
| Auto sleep / power-off | **Yes** (30 s deep sleep + 80 MHz idle + battery-saver preset) |

## Hardware notes

- Built in and working on the M5StickS3: display, buttons, IMU, microphone,
  speaker, WiFi, BLE, IR TX/RX, USB, battery/PMIC.
- Needs an external module: RF/Sub-GHz, NRF24, LoRa, FM, GPS, RFID/NFC,
  Ethernet, some Pin Tools.
- No physical device in the build environment. Build, image and asset tests
  pass; flash, wake and deep-sleep current still need a real StickS3.
- Active tools (deauth, beacon spam, jammers, Evil Portal, BadUSB) are for
  your own equipment or authorised testing only.
