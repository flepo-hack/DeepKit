# DeepKit feature inventory

DeepKit is a Bruce-based firmware for the M5StickS3 (ESP32-S3, 8 MB flash,
240x135). The list below is taken from the real menu sources
(`src/core/menu_items` and `src/modules`), not from a wish list. Everything is
built into the `m5stack-sticks3` target unless a hardware note says otherwise.

## Main menu (17 entries)

| Menu | What it does |
| --- | --- |
| WiFi | Connect/AP, Web UI, attacks, Evil Portal, TCP/Telnet/SSH, sniffer, channel analyzer, Wireguard, WiFite, pass recovery |
| Bluetooth | BLE scan/sniffer/spam, Bad BLE, BLE keyboard, media commands, presenter, iBeacon, Ninebot |
| RF | Sub-GHz scan/copy, RAW record, listen, brute force, jammer, spectrum, custom SubGhz, ProtoPirate |
| NRF24 | MouseJack, NRF jammer, spectrum, info, pin config |
| LoRa | Chat, frequency, username |
| FM | FM spectrum, broadcast standard/reserved/stop, hijack TA |
| IR | TV-B-Gone, Custom IR, **Epson Projector**, IR Read, IR Jammer, pin/repeat config |
| Ethernet | DHCP starvation, MAC flooding, scan hosts (needs W5500) |
| GPS | Tracker, Wardriving, scan WiFi/BLE/both, baud rate, pins (needs module) |
| RFID | Read/scan tags, 125 kHz, EMV, NDEF read/write/emulate, erase, SRIX, PN532 BLE/UART, Chameleon |
| Files | LittleFS/SD browser, mass storage, WebUI, send/receive file/commands |
| Scripts | JavaScript interpreter (load a script) |
| Clock | Clock, timer, back/exit |
| Others | BadUSB, BadUSB+HID, USB keyboard/clicker/U2F, Megalodon, microphone, record, spectrum, QR codes, iButton |
| Wire Tools | I2C bus, SPI bus, UART terminal, logic analyzer, JTAG scanner, multimeter |
| Nyx | Pixel-art cat tamagotchi: autonomous walk/play/sleep/groom/stretch/yawn |
| System | Clock, brightness, Web UI, deep sleep, flip screen, display/UI, LED, audio, system, power, about |

## WiFi

- Connect to WiFi, start WiFi AP, turn WiFi off, AP info.
- **Web UI (AP)** and **Web UI (WiFi)** — DeepKit additions, see below.
- WiFi attacks: Beacon SPAM, Capture Handshake, Clone Portal, Custom SSIDs,
  Deauth, Deauth All Clients, Deauth Flood, Deauth Target List,
  Deauth+Clone, Deauth+Clone+Verify, Enhanced Deauth, Funny SSID,
  Karma Attack, Random SSID, Ricky Roll, Single SSID, Station Deauth,
  Target Atks.
- Evil Portal with settings: add/remove evil WiFi, allow `/creds` and
  `/ssid`, display endpoints, password mode, rename endpoints, set gateway IP.
- NetCut, Listen TCP, Client TCP, SOCKS4 proxy, TelNET, SSH, Sniffer,
  Channel Analyzer, Dual Band Analyzer (C5 only), Jam Detect, SDR,
  Scan Hosts, Wireguard, Responder, Brucegotchi, WiFite, WiFi Pass Recovery,
  Change MAC.

## Bluetooth

- BLE Scan, BLE Sniffer, BLE Spam, BLE Suite, Bad BLE, BLE Keyboard,
  Media Cmds, Presenter mode, iBeacon, Ninebot, Disconnect.

## RF / NRF24 / LoRa / FM

- RF: Scan/copy, Record RAW, Listen, Bruteforce, Jammer, Spectrum,
  RSSI Spectrum, Spectogram, SquareWave Spec, Custom SubGhz, ProtoPirate,
  RF Module, RF Frequency, TX/RX pins.
- NRF24: MouseJack, NRF Jammer, Spectrum, Information, Config pins.
- LoRa: Chat, Change Frequency, Change username.
- FM: FM Spectrum, Brdcast std/rsvd/stop, Hijack TA.

## IR

- **TV-B-Gone** — the complete Bruce regional power-code database.
- **Custom IR** — parsed and raw IR codes, save/load.
- **Epson Projector** — DeepKit addition, see below.
- **IR Read** — receive and decode NEC/Samsung/RC5/RC6/Sony/Panasonic/Pioneer.
- **IR Jammer** — frequency-adjustable jammer.
- Config: IR TX pin, IR RX pin, IR TX repeats.

## Files / Scripts / Clock / Others / Wire

- Files: LittleFS, SD Card, Mass Storage, WebUI, Send/Recv File,
  Send/Recv Cmds, Connect.
- Scripts: load and run a JavaScript file.
- Clock: clock, timer, back/exit.
- Others: BadUSB, BadUSB & HID, USB Keyboard, USB Clicker, USB U2F,
  Megalodon, Microphone, Record, Spectrum, QRCodes, iButton.
- Wire Tools: I2C Bus, SPI Bus, UART Terminal, Logic Analyzer,
  JTAG Scanner, Multimeter.

## Nyx (the cat)

- 12 hand-built 64x64 pixel-art frames: sit, sit-breathe, walk 1/2,
  play 1/2/3, sleep 1/2, stretch, yawn, groom.
- **Autonomous behaviour:** every 1-4 s the cat picks a new activity
  (walk 30 %, play 22 %, idle 16 %, groom 12 %, stretch 10 %, yawn 6 %,
  sleep 4 %). It walks with a bouncing ball and bats it on its own.
- **M5 short** forces play; **Side short** toggles sleep; **hold Side** goes back.
- Button glyphs (play triangle, moon, back arrow) instead of text hints.
- Dirty-rect rendering: only the cat and ball are repainted, so there is no
  full-screen flicker while it walks.
- Boot: cat walks in, a glowing ball rolls in, the cat bats it, then the
  cat settles into a breathing, glowing logo with orbiting sparks. Any key
  skips. No text overlays.

## System (Config)

- Quick row: Clock, Brightness, **Web UI**, Deep Sleep, Flip Screen.
- Display & UI, LED Config, Audio Config, System Config, Power, About.
- Advanced: Dev Mode, BadUSB pins, BLE name, buzzer/speaker/mic pins,
  I2C pins, SD card pins, CC1101/LoRa/NRF24/ST25R3916/W5500 pins,
  UART/serial mode, startup app, menu layout, orientation, touch calib,
  hide/show apps, app store.
- Power: battery info, restart, power off, sleep, auto-sleep.
- Deep sleep: 30 s idle on the main menu enters real ESP deep sleep and
  wakes on M5 or Side (GPIO11/12, ext1, active LOW). Charging keeps it away.

## Web UI (browser control)

Start it from **System -> Web UI**, **WiFi -> Web UI (AP/WiFi)**, or the
startup app **WebUI**.

- AP mode: SSID `DeepKitNet`, password `deepkitnet`.
  Open `http://172.0.0.1` or `http://deepkit.local`.
- WiFi mode: connect the stick to your network, then open the IP shown on
  the stick (`http://<ip>`).
- Login: user `admin`, password `deepkit` (change it with the `/wifi`
  endpoint or the serial settings command).
- What you can do from the browser:
  - live screen mirror (`/getscreen`),
  - terminal/command execution (`/cm`),
  - file manager: list, read, edit, upload, rename, delete
    (`/listfiles`, `/file`, `/edit`, `/upload`, `/rename`),
  - system info (`/systeminfo`), WiFi config (`/wifi`), reboot (`/reboot`).
- The stick shows the network, URL, IP, user and password on screen.

This is the "control the stick from a localhost browser" feature: the stick
runs a real AsyncWebServer and you drive it from a PC or phone on the same
network.

## Epson projector (IR)

Menu: **IR -> Epson Projector**. Protocol: NEC extended, address `83 55`,
32 bits, Epson timing (`sendNECextCommand`). Codes come from the Epson
EB-695Wi IRDB profile and the Epson PowerLite remote code table.

| Button | Code | Button | Code |
| --- | --- | --- | --- |
| Power (toggle) | `90 6F` | Power Off | `91 6E` |
| Source Search | `8C 73` | HDMI | `70 8F` |
| USB | `76 89` | **LAN / Screen Mirror** | `74 8B` |
| Computer | `94 6B` | Menu | `9A 65` |
| Esc | `84 7B` | Enter | `85 7A` |
| Up | `B0 4F` | Down | `B2 4D` |
| Left | `B3 4C` | Right | `B1 4E` |
| Aspect | `8A 75` | Color Mode | `8F 70` |
| Freeze | `92 6D` | Mute | `93 6C` |
| Volume Up | `98 67` | Volume Down | `99 66` |
| Zoom In | `88 77` | Zoom Out | `89 76` |
| Home | `95 6A` | Split Screen | `82 7D` |
| Page Up | `86 79` | Page Down | `87 78` |
| User | `9F 60` | Pointer | `9B 64` |
| ID | `31 CE` | | |

- **Shut down:** use **Power Off** (`91 6E`) or **Power (toggle)** (`90 6F`).
- **Screen mirroring:** the **LAN / Screen Mirror** button (`74 8B`) is the
  same button that cycles LAN and Screen Mirroring on Epson remotes. It
  works on models where the remote has that button.
- Model differences: some Epson projectors use address `81 03` instead of
  `83 55`. If nothing reacts, send the same command with **Custom IR**
  (NECext, address `81 03`) or use the IR Read function to learn the remote.

## Momentum / old DeepKit parity

The old Momentum/DeepKit sketch (branch `pre-bruce-backup`) had some things
the Bruce base does not have. Current status:

| Old feature | In DeepKit now? |
| --- | --- |
| Nyx home screen, walk/play/sleep animations | **Yes** (new 12-frame pixel art, autonomous) |
| Nyx XP / levels / bond / hunger / energy / passport | **No** (animations only) |
| Command palette (108 commands, search) | **No** |
| IR "search nearby" smart/step scan | **No** (Bruce has TV-B-Gone, Custom IR, Epson) |
| 16 themes | **Partly** (Bruce theme system, navy/cyan default) |
| Bad Portal | **Yes** (Evil Portal) |
| WiFi/BLE spam and scanners | **Yes** |
| Web Files | **Yes** (Web UI file manager) |
| Bad KB / Ducky | **Yes** (BadUSB/BLE) |
| Snake / Dice / Flashlight / Stopwatch / Timer / Password gen | **No** (Clock exists; games are not in the Bruce base) |
| Auto sleep / power-off | **Yes** (Deep Sleep 30 s) |

The table is honest: the Bruce base is a superset for radio/IR/file tools,
but the Momentum tamagotchi stats, command palette and small games were not
ported in this branch.

## Hardware notes

- Built in and working on the M5StickS3: display, buttons, IMU, microphone,
  speaker, WiFi, BLE, IR TX/RX, USB, battery/PMIC.
- Needs an external module: RF/Sub-GHz, NRF24, LoRa, FM, GPS, RFID/NFC,
  Ethernet (W5500), some Wire Tools.
- No hardware in the build environment, so on-device flash/wake/current still
  needs a real test. The build, image checks, symbols and asset tests are
  real and pass.
