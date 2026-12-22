# SD files

Copy the contents of this folder to the root of the microSD card (FAT32).
The same tree ships as `DeepKit-SDFiles-v<version>.zip` on the release page,
so you do not need to clone the repository to get it.

| Folder / file | Where the firmware looks | Use |
| --- | --- | --- |
| `BruceIR/` | `/BruceIR` (IR Read saves captures here too) | Flipper Zero `.ir` libraries: TVs, ACs, consoles, universal remotes (**IR -> Custom IR**) |
| `portals/` | any `.html` (**Evil Portal** -> custom HTML) | captive portal templates in `en/` and `pt-br/`; an `<!-- AP="Name" -->` first line sets the AP name |
| `scripts/` | `/scripts` | JavaScript examples for **Files -> Scripts** and the Web UI Scripts tab |
| `BadUSB and BlueDucky/` | any `.txt` or `.html` picked in **Extras -> USB HID -> BadUSB** (or **Bluetooth -> Bad BLE**) | DuckyScript examples and references |
| `wordlists/` | `/wordlists` | starter wordlist and a README for **WiFi -> WiFi Pass Recovery** |
| `themes/` | **System -> UI** theme picker | example theme folder and `Theme_Builder.html` |
| `nfc/`, `pwnagotchi/`, `reverseshell/` | module prompts | NFC tag dumps and extras |
| `ssid_list.zip`, `*.js` | unpack next to the other files as needed | SSID list for karma/beacon tools and extra scripts |

Handshake captures and PCAP files are written by the firmware to
`/BrucePCAP/handshakes`. Pick a wordlist in **WiFi -> WiFi Pass Recovery**,
then pick one of those captures.

On a stick without an SD card, upload scripts through the Web UI (they land
in LittleFS `/scripts`).
