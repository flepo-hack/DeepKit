# DeepKit bug and issue audit

Date: 2026-12-05
Target: `m5stack-sticks3` (ESP32-S3, 8 MB flash)

This is the list of things found while building and reviewing the firmware.
It separates what was fixed from what is a known limitation.

## Fixed in this branch

### 1. M5GFX `draw_xbitmap` is LSB-first and keeps run state across rows
`LGFXBase::draw_xbitmap` reads `bitmap[i >> 3] & 0x01` and shifts right, so
the first pixel of each byte is the LSB. It also does not reset the run
state between rows. A plain `drawXBitmap` on a multi-row sprite can mirror
8-pixel groups and drop the first run of the next row.
**Fix:** nothing calls `drawXBitmap` any more. The in-app cat is drawn from
primitives, and the boot logo is a plain 8-bit index array decoded row by row
into an RGB565 palette. `tools/test_boot_logo.py` checks that header against
the supplied image.

### 2. Deep sleep ext1 wake mask
The StickS3 uses GPIO11/12 for the two buttons, active LOW. The wake mask
must cover both pins, not a single pin, or one button cannot wake the stick.
**Fix:** the mask is `(1ULL << 11) | (1ULL << 12)`, level LOW.

### 3. Idle timer not reset on a key press
The 30 s auto-sleep counter kept running while the user was navigating,
so the device could sleep in the middle of a menu.
**Fix:** `readKey()` resets `previousMillis` on every accepted key.

### 4. Cat state enum collided with sprite names
The first version of the autonomous state machine used `CAT_SLEEP`,
`CAT_GROOM`, `CAT_STRETCH`, `CAT_YAWN` as enum values. Those are also the
names of the generated sprite arrays, so the compiler saw the enum where a
`const unsigned char *` was expected.
**Fix:** enum values are now `ST_IDLE`, `ST_WALK`, `ST_PLAY`, `ST_SLEEP`,
`ST_GROOM`, `ST_STRETCH`, `ST_YAWN`. The sprite arrays were later dropped as
well: the cat is drawn procedurally, so only the enum names remain.

### 5. Nyx menu full-screen redraw flicker
The first menu redrew the whole 240x135 screen every 70 ms, which shows a
short blank frame while the cat walks.
**Fix (current model):** dirty-rect rendering. Each pose reports its own
bounding box (whiskers and the hiss dot spray included), and only the union
of the previous and current box is erased and repainted; the title strip,
footer, sky bands and moon are outside it.

### 6. Hardcoded BruceNet / bruce.local
The AP screen and the mDNS host still said Bruce after the rebrand.
**Fix:** AP defaults are `DeepKitNet` / `deepkitnet`, WebUI defaults are
`admin` / `deepkit`, the mDNS host is `deepkit`, and the AP screen reads the
values from `bruceConfig.wifiAp`.

### 7. Weak default WebUI password
The default WebUI password was `bruce`, which is public knowledge.
**Fix:** default is now `deepkit`. It is still a default, so change it before
using the WebUI on an untrusted network (`/wifi?usr=...&pwd=...` or the
serial settings command).

### 8. Dead `badUSBBLEKeyDelay < 0` check
`badUSBBLEKeyDelay` is `uint16_t`, so the `< 0` branch was always false and
the compiler warned about it.
**Fix:** the dead branch is removed.

### 9. Sniffer AP branding
The sniffer started a hidden AP called `BruceSniffer` with password
`brucenet`.
**Fix:** `DeepKitSniffer` / `deepkitnet`.

### 10. No obvious Web UI shortcut
The WebUI existed, but it was buried in the WiFi menu.
**Fix:** **System -> Web UI** starts the AP WebUI in one press, and the WiFi
menu now has **Web UI (AP)** and **Web UI (WiFi)** at the top.

### 11. No Epson projector profile
The IR menu only had TV-B-Gone, Custom IR, IR Read and IR Jammer.
**Fix:** **IR -> Epson Projector** with 29 real NECext codes (power, power
off, HDMI, USB, LAN/screen mirror, menu, arrows, freeze, mute, zoom and more).
The profile was completed to the full 36-code IRDB set in #17.

### 12. Nyx burned CPU at 240 MHz and redrew every 70 ms
The cat menu redrew the 64x64 sprite and the 18x18 ball every 70 ms even when
nothing changed, at the default 240 MHz.
**Fix:** Nyx runs at 80 MHz and caps the frame rate at ~30 fps, and each
frame only repaints the dirty rectangle around the cat, the yarn and the
speech bubble. The cat itself is drawn from primitives, so there is no
sprite upload and no full-screen redraw.

### 13. External-module menus were always visible
The full build showed RF, NRF24, LoRa, FM, GPS, RFID and Ethernet even on a
bare StickS3 with no modules, which looks like broken features.
**Fix:** a `DEEPKIT_NO_MODULES` build (`m5stack-sticks3-lite`) removes those
menus from the main menu. The underlying modules can still be reached by the serial/JS API. `installer.bat`/`flash.sh` ask full or lite (lite is the default).

### 14. Menu theme: now purple/white
The default theme was `0x269D` cyan on `0x0884` navy, then briefly red.
**Fix:** `theme.h` defaults to a dark purple background (`0x0802`), purple
primary (`0xB81F`) and white secondary (`0xFFFF`). The grid, list, status bar
and titles draw white text; the selected row is purple with white text. The
old navy/cyan and red defaults in `/bruce.conf` migrate on load; custom
colours are preserved.

### 15. Nyx was a blob, not a boot logo
The cat was a front blob with no readable face.
**Fix:** the boot logo now uses the supplied 1792x2400 boot image (front cat
head, DeepKit, BOOTING...) scaled to 135x181 on the portrait 135x240 boot
screen. The cat is the original art, not redrawn; it is the only cat image.
`tools/test_boot_logo.py` re-quantises the supplied image and checks the
palette and the 8-bit index array against it.
The in-app cat (Nyx) is a separate, fully procedural scene, not a bitmap.

### 16. Idle sleep only worked on the main menu
The 30 s deep sleep was guarded by `menuType == MENU_TYPE_MAIN`, and there was
no half-CPU state.
**Fix:** `loopOptions` applies the idle policy to every menu: after 5 s the
CPU drops to `idleCpuMhz` (default 120 = half), after `sleepTimeout` (default
30 s) it enters real deep sleep. Both are in System -> Power -> Auto Sleep /
Idle CPU. Any key restores 240 MHz. The deep-sleep path turns the backlight
off and sends the panel sleep command before `esp_deep_sleep_start()`.

### 17. Epson power codes were incomplete and one label was wrong
Only one address was offered and `70 8F` was labelled HDMI.
**Fix:** the full IRDB profile (36 codes) is available for `83 55` and
`81 03`; a `Shutdown (all codes)` blast sends Power Off + Power toggle on both
addresses. `70 8F` is now Video and HDMI 1 is `73 8C`.

### 18. Submenus were plain text
The submenu list drew only text rows, with no icons or button shape.
**Fix:** `drawOptions()` now draws a rounded button per row with a category
glyph (`drawMenuGlyph`: WiFi, Bluetooth, IR/remote, files, scripts, clock,
sleep, power, gear, arrows, ...), a white selected border and a purple fill.
The preview and 52-screen contact sheet use the same style.

### 19. Deep Sleep screen was blank
System -> Deep Sleep called `goToDeepSleep()` directly, so the screen went
off with no info.
**Fix:** it now shows a Deep Sleep info screen (30 s idle, CPU off, wake on
M5 or Side) for 2.5 s or until a key, then sleeps.

### 20. Main menu was a flat list of modules
The main menu showed every module with no home screen and no grouping.
**Fix (superseded by #21-#23):** at the time the home became a clock/snow
screen and the categories were Bluetooth, IR, Files, Scripts and Settings.
The current build uses the Nyx scene as home and six category tiles
(Wireless, IR Remote, Files, Tools, Nyx, System).

### 21. The Nyx tile opened the clock screen
`deepkitCatMenu()` was a one-line forward to `deepkitHomeScreen()`, so
selecting Nyx showed the clock and snow instead of a cat.
**Fix:** `deepkitCatMenu()` and `deepkitHomeScreen()` both open the new Nyx
scene. The clock/snow screen is gone.

### 22. The preview tools crashed on a deleted module
`tools/deepkit_preview.py` still called `catgen` (the deleted sprite
generator) from `paste_cat`, so both preview scripts raised `NameError`.
**Fix:** the cat is drawn procedurally in Pillow with the same primitives and
palette as the firmware; `paste_cat` and the `catgen` import are gone. Both
scripts run again and regenerate every screenshot, including the new states.

### 23. Main menu had no categories
The grid only listed Bluetooth, IR, Files, Scripts and Settings: WiFi, Clock,
Others, Wire Tools and Nyx were unreachable from the main menu, and there was
no grouping on a 135 px tall screen.
**Fix:** a new `GroupMenu` (`src/core/menu_items/GroupMenu.{h,cpp}`) implements
a category tile with its own primitive icon and a submenu. The main menu is now
six tiles (Wireless, IR Remote, Files, Tools, Nyx, System) in a 3x2 grid with a
key-hint footer. System > Hide/Show Apps still lists both the categories and
every individual module.

### 24. Deep sleep left the radios running
`goToDeepSleep()` turned the panel off but never stopped WiFi or the Bluetooth
controller, so their state machines and leakage stayed powered through sleep.
**Fix:** the screen is cleared, the panel is put to sleep, `esp_wifi_stop()`
runs and `esp_bt_controller_disable()` is called (when Bluetooth is compiled
in) before `esp_deep_sleep_start()`.

### 25. Nyx now honours the idle policy
The old home screen loop only exited on a key press; it ignored the configured
sleep timeout.
**Fix:** the Nyx loop tracks the last input, stays at 80 MHz, and calls
`goToDeepSleep()` once `bruceConfig.sleepTimeout` expires (unless charging),
matching the menu behaviour.

### 26. Categories left the cat screen completely
Holding a button replaced the whole Nyx scene with the grid, so the home
screen and the categories were two separate places and the cat vanished while
you navigated.
**Fix:** holding either button now slides a 132 px category rail in from the
right over the live scene. It lists Wireless, IR Remote, Files, Tools, Nyx,
System and All apps; M5/Side move, holding M5 opens the real category menu,
holding Side backs out, and All apps returns to the old grid. The cat steps
left so she stays visible beside the rail, and the rail is opaque and freezes the
scene behind it, which keeps the menu crisp at 80 MHz.

### 27. The cat was a chubby blob and the yarn read as a coin
The first procedural cat had horns at the sides of its head, 20 px whiskers,
a stub tail and a gold disc for the yarn, so it read as a purple blob rather
than a cat.
**Fix:** the head now has upright ears, large green eyes, a rounded muzzle and
short whiskers; the body has four legs, a haunch, a pink collar with a gold
bell and a long tapered tail. The yarn is a gold ball with crossing strands, a
highlight and a loose thread, and the HUD shows a yarn icon with `3/9`.

### 28. The screenshot sheet stretched the portrait boot logo
The cat gallery pasted the 135x240 boot splash into a 480x270 landscape cell,
so the face looked stretched.
**Fix:** `write_cat_shots()` keeps the boot panel at its own aspect ratio
(270x480 for the individual file, letterboxed in the sheet).

### 29. The rail could hide the cat, and a button press left the CPU at 240 MHz
Opening the rail while the cat was chasing could park her at x=182, under the
132 px panel. Every button event also runs through `wakeUpScreen()`, which
boosts the CPU to 240 MHz, so the "80 MHz home screen" only lasted until the
first press.
**Fix:** `openDrawer()` now always slides her to x=58, in every mood including
PLAY, and the home loop re-applies 80 MHz after input before painting. The
home preview now shows the real entry frame (no yarn, `"Hi! Hold = menu"`).

## Known limitations (not fixed in this branch)

- **Epson IR is model-dependent.** Both `83 55` and `81 03` are in the menu.
  The `LAN / Screen Mirror` code is an extra; it only enters Screen Mirroring
  on models that have that source. Use IR Read if a button does not respond.
- **No hardware test.** There is no physical M5StickS3 in the build
  environment. Both the full and lite images build and pass
  `esptool image-info`; flashing, button wake and deep-sleep current still
  need a real device.
- **Momentum parity gaps.** The old Momentum/DeepKit sketch had Nyx XP/levels/
  hunger/energy/passport, a 108-command palette, IR "search nearby" and small
  games (Snake, Dice, Flashlight, Stopwatch, Timer, Password generator).
  Those are not in the Bruce base and are not ported here. `FEATURES.md` has
  the full comparison.
- **External hardware modules.** RF/Sub-GHz, NRF24, LoRa, FM, GPS, RFID/NFC,
  Ethernet and some Wire Tools need modules that are not on the StickS3.
  The code is there; the hardware is not.
- **Third-party warnings.** A clean build prints a few hundred warnings and
  0 errors; the last incremental full build printed 70 and the lite build 65.
  Most are `-Wodr` on LovyanGFX, `HAS_3_BUTTONS`, `CONFIG_SPIRAM` redefined
  and a few unused variables. They come from Bruce and its libraries; they do
  not stop the build.
- **WebUI default credentials.** `admin` / `deepkit` is still a default.
  Change it before exposing the stick on a shared network.
- **`startWebUi` blocks the UI.** It runs until Esc; the option "Run in
  background" keeps the server alive. This is the upstream behaviour.
- **Nyx poses are procedural, not frame-animated.** Each state is one drawing
  with sine-driven breathing, tail sway, blinking and hop offsets, so the
  motion is smooth but simpler than a hand-drawn sprite set. The hiss spray is
  a fixed dot pattern, not physics.
- **Boot is about 3 s.** The supplied portrait logo is shown for 3 s and any
  key skips it; Nyx then appears as the home screen.
- **Deep-sleep current is not measured.** The code uses PMIC power-off and an
  ESP deep-sleep fallback, but the actual microamp figure needs a meter.
- **`HAS_3_BUTTONS` #warning.** The build defines three-button logic for a
  one-button keyboard path; the warning is intentional in this tree.
- **`INTELLONG` macro clash.** PNGdec and AnimatedGIF define it differently.
  The build picks one; both libraries still link.
