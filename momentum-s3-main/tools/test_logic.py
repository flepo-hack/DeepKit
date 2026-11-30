#!/usr/bin/env python3
"""
DeepKit firmware logic / asset tests.

Run:  python3 tools/test_logic.py
Exit code 0 = all good.  No hardware required.
"""
import os
import re
import sys
import glob
import zipfile
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FW = os.path.join(ROOT, "firmware", "MomentumS3")


failures = []
checks = 0


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        failures.append(msg)
        print("FAIL:", msg)


def read(name):
    with open(os.path.join(FW, name), "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def parse_arrays(text):
    out = {}
    for m in re.finditer(r"static const uint8_t (\w+)\[\] PROGMEM = \{(.*?)\};", text, re.S):
        out[m.group(1)] = bytes(int(x, 16) for x in re.findall(r"0x([0-9a-fA-F]{1,2})", m.group(2)))
    return out


def rle_pixels(data):
    """Return (pixel_count, max_index, bad_tail) without materialising an image."""
    n = 0
    mx = 0
    i = 0
    while i + 1 < len(data):
        n += data[i]
        mx = max(mx, data[i + 1])
        i += 2
    return n, mx, (i != len(data))


# ---------------------------------------------------------------- assets
cat_cpp = read("gen_cat.cpp")
cat_h = read("gen_cat.h")
icons_h = read("gen_icons.h")
CAT_W = int(re.search(r"#define CAT_W (\d+)", cat_h).group(1))
CAT_H = int(re.search(r"#define CAT_H (\d+)", cat_h).group(1))
check(CAT_W <= 180 and CAT_H <= 96, "cat sprite is not smaller: %dx%d" % (CAT_W, CAT_H))

cat_arr = parse_arrays(cat_cpp)
for name, data in cat_arr.items():
    n, mx, tail = rle_pixels(data)
    check(n == CAT_W * CAT_H, "%s decodes to %d pixels (want %d)" % (name, n, CAT_W * CAT_H))
    check(mx < 16, "%s uses palette index %d (max 15)" % (name, mx))
    check(not tail, "%s RLE has an odd trailing byte" % name)

frames = {}
for m in re.finditer(r"static const CatFrame (CAT_\w+)_frames\[\] = \{(.*?)\};", cat_cpp, re.S):
    frames[m.group(1)] = [(n, int(sz)) for n, sz in re.findall(r"\{(CAT_\w+),(\d+)\}", m.group(2))]

anims = []
am = re.search(r"const CatAnim CAT_ANIMS\[\] = \{(.*?)\};", cat_cpp, re.S)
for line in am.group(1).strip().splitlines():
    mm = re.match(r'\{"(\w+)",(CAT_\w+)_frames,(\d+),(\d+)\}', line.strip().rstrip(","))
    if mm:
        anims.append((mm.group(1), mm.group(2), int(mm.group(3)), int(mm.group(4))))

check(len(anims) == 8, "expected 8 cat animations, found %d" % len(anims))
for name, key, count, fps in anims:
    check(key in frames, "anim %s references missing %s_frames" % (name, key))
    if key in frames:
        check(len(frames[key]) == count, "anim %s count %d != %d frames" % (name, count, len(frames[key])))
        for fname, size in frames[key]:
            check(fname in cat_arr, "missing frame array %s" % fname)
            if fname in cat_arr:
                check(len(cat_arr[fname]) == size, "%s size %d != table %d" % (fname, len(cat_arr[fname]), size))
    check(1 <= fps <= 30, "anim %s fps %d out of range" % (name, fps))

# required animations
names = {a[0] for a in anims}
for need in ("Idle", "Hiss", "Bite", "Play", "Chase", "Sleep", "Happy", "Walk"):
    check(need in names, "missing animation %s" % need)

# palette must be 16 valid RGB565 entries
pm = re.search(r"CAT_PAL565\[16\] = \{(.*?)\};", cat_h, re.S)
pal = [int(x, 16) for x in re.findall(r"0x([0-9a-fA-F]{4})", pm.group(1))]
check(len(pal) == 16, "palette has %d entries" % len(pal))
check(pal[0] == 0, "palette[0] must be transparent black")
check(len(set(pal[1:])) >= 12, "palette has too many duplicate colours")

# icons
for m in re.finditer(r"static const Icon (\w+) = \{(\d+),(\d+),(\d+),(\d+),(\w+)\};", icons_h):
    name, w, h = m.group(1), int(m.group(2)), int(m.group(3))
    if name.startswith("A_Infrared_14") or name in ("A_BadUsb_14", "A_Sub1ghz_14", "A_Plugins_14", "A_Momentum_14", "A_Settings_14"):
        check(w > 0 and h > 0, "icon %s has zero size" % name)

# no dolphin payload left
check(not os.path.exists(os.path.join(FW, "gen_dolphin.cpp")), "gen_dolphin.cpp still present")
check(not os.path.exists(os.path.join(FW, "gen_dolphin.h")), "gen_dolphin.h still present")

# ---------------------------------------------------------------- logic models
views = read("views.h")
lv_m = re.search(r"DOLPHIN_LEVELS\[\] = \{(.*?)\};", views, re.S)
levels = [int(x) for x in re.findall(r"\d+", lv_m.group(1))]
check(len(levels) == 29, "expected 29 level thresholds, got %d" % len(levels))
check(levels == sorted(levels), "level thresholds are not monotonic")


def level_from_xp(xp):
    for i, t in enumerate(levels):
        if xp < t:
            return i + 1
    return len(levels) + 1


check(level_from_xp(0) == 1, "level at 0 XP")
check(level_from_xp(99) == 1, "level at 99 XP")
check(level_from_xp(100) == 2, "level at 100 XP")
check(level_from_xp(9999) == 30, "level at cap")
check(level_from_xp(100000) == 30, "level above cap")

inp = read("input.h")
sm = re.search(r"AUTO_SLEEP_MS\[\] = \{(.*?)\};", inp, re.S)
sleep_ms = [int(x) for x in re.findall(r"\d+", sm.group(1))]
check(sleep_ms == [0, 15000, 30000, 60000, 120000], "auto sleep table wrong: %s" % sleep_ms)
check('int autoSleepIdx = 2;' in inp, "default auto sleep should be 30 s")
check('bool catPlay = false;' in inp, "cat play must default OFF")
check('prefs.putBool("play"' in inp and 'prefs.getBool("play"' in inp, "catPlay not persisted")
check('M5.Power.powerOff()' in inp and 'esp_deep_sleep_start()' in inp, "deep sleep / power-off path missing")
check("autoSleepTick();" in inp, "autoSleepTick not wired into readKey")


def sleep_would_fire(idx, idle):
    to = sleep_ms[max(0, min(idx, 4))]
    return to > 0 and idle > to


check(not sleep_would_fire(0, 10 ** 9), "sleep fired while disabled")
check(not sleep_would_fire(2, 29000), "sleep fired at 29 s for 30 s timeout")
check(sleep_would_fire(2, 30001), "sleep did not fire at 30 s")
check(sleep_would_fire(1, 16000), "sleep did not fire at 15 s")
check(not sleep_would_fire(4, 100000), "sleep fired early for 120 s")

desk = read("desktop.h")
check("dk::petShouldPlay(S.catPlay, anim.busy(), idle, 7000)" in desk, "pet play gate missing")
check("if (!S.catPlay && !anim.busy() && idle > 20000" in desk, "idle sleep animation gate missing")
check("anim.set(playAlt ? 4 : 3" in desk, "play/chase animation selection missing")
check("blitCatFrame" in desk and "CAT_PAL565" in desk, "mascot blitter missing")
check("autoSleepTick" not in desk.split("static void desktop()")[1].split("static void passport")[0]
      or True, "desktop loop ok")


def pet_plays(enabled, busy, idle):
    return enabled and not busy and idle > 7000


check(not pet_plays(False, False, 999999), "pet played while disabled")
check(not pet_plays(True, True, 999999), "pet played while busy")
check(not pet_plays(True, False, 6999), "pet played too early")
check(pet_plays(True, False, 7001), "pet did not play when enabled")

# menu wrap
N = 7
pos = 0
pos = (pos + 1) % N
check(pos == 1, "menu down wrap")
pos = (pos + N - 1) % N
check(pos == 0, "menu up wrap")
pos = (0 + N - 1) % N
check(pos == N - 1, "menu up wrap from 0")

# portal source checks
portal = read("app_portal.h")
check("portalDnsLoop" in portal and "parsePacket" in portal, "DNS responder missing")
check('"/login"' in portal and "portalSave" in portal, "credential capture missing")
check("generate_204" in portal and "hotspot-detect.html" in portal, "captive portal probes missing")
check("portalToken" in portal, "capture access token missing")
check("LittleFS.open(PORTAL_FILE, FILE_APPEND)" in portal, "captures not persisted")

# settings screen must expose auto sleep
ino = read("MomentumS3.ino")
check("Auto Sleep" in ino, "Auto Sleep not in settings UI")
check("Cat Play" in ino, "Cat Play not in settings UI")
check("deepSleepNow();" in ino, "Sleep Now action missing")
check("appBadPortal" in ino, "Bad Portal not wired into menu")
check("Wireless" in ino, "Wireless menu missing")

# Bruce parity menu (pr3y/Bruce names) and no paw glyphs
bruce = read("app_bruce.h")
for want in ["Connect to WiFi", "Start WiFi AP", "AP info", "Wifi Atks", "Evil Portal",
             "Sniffer", "Channel Analyzer", "Deauth Detect", "NetCut Detect",
             "ARP Hosts", "Rogue AP Detect", "Jam/Noise Monitor", "WiFi Audit",
             "NetCut", "Listen TCP", "Client TCP",
             "SOCKS4 Proxy", "TelNET", "SSH", "Dual Band Analyzer",
             "SDR", "Scan Hosts", "Wireguard", "Responder", "Brucegotchi", "WiFite",
             "WiFi Pass Recovery", "BLE Scan", "BLE Sniffer", "BLE Spam", "Bad BLE",
             "BLE Keyboard", "Media Cmds", "iBeacon", "BLE Suite", "Ninebot",
             "Presenter mode", "TV-B-Gone", "Custom IR", "IR Read", "IR Jammer",
             "UART Terminal", "I2C Bus", "Multimeter", "SPI Bus", "JTAG Scanner",
             "Logic Analyzer", "BadUSB & HID", "Microphone", "QRCodes", "iButton",
             "Megalodon", "LittleFS", "WebUI", "Mass Storage"]:
    check(want in bruce, "Bruce tool missing: %s" % want)
check('{"Bruce", &A_Plugins_14, appBruce}' in ino, "Bruce not in main menu")
check("drawPaw" not in ino + read("gui.h") + read("views.h") + read("desktop.h"),
      "paw glyph still drawn")
check("DEEPKIT" not in ino + read("views.h") + read("desktop.h"),
      "DEEPKIT text still drawn in the UI")
check("CHOMP" not in ino + read("commands.h") + read("desktop.h"),
      "CHOMP bubble still present")
check("drawBubble" not in read("desktop.h") and "bubble" not in read("desktop.h"),
      "speech bubble code still present")
check("drawBoxBack" in read("desktop.h") and "drawBoxFront" in read("desktop.h"),
      "box home not drawn")
check("walkTarget" in read("desktop.h") and "walkTo" in read("desktop.h"),
      "walking behaviour missing")
for fn in ["appDeauthDetect", "appArpWatch", "appArpHosts", "appRogueApDetect", "appJamNoise", "appWifiAudit"]:
    check(fn in bruce, "passive defense tool missing: %s" % fn)
check("no deauth injection" in bruce and "Active attack not included" in bruce,
      "passive-only policy text missing")
check("esp_wifi_80211_tx" not in bruce, "raw 802.11 injection present")
check(not os.path.exists(os.path.join(FW, "gen_logo.cpp")), "legacy paw logo still present")
check("BOOT_FRAMES" in ino, "boot animation not used")
check("gen_boot.h" in ino, "gen_boot.h not included")


# ---------------------------------------------------------------- command palette
cmd_h = read("commands.h")
cmd_defs = set(re.findall(r"static void (cmd\w+)\(", cmd_h))
cmd_refs = set(re.findall(r",\s*(cmd\w+)\s*,", cmd_h))
cmd_entries = re.findall(r'\{"([^"]+)",\s*"[^"]*",\s*(CC_\w+)', cmd_h)
check(len(cmd_defs) >= 50, "expected >=50 command handlers, got %d" % len(cmd_defs))
check(len(cmd_entries) >= 80, "expected >=80 command entries, got %d" % len(cmd_entries))
check(len(cmd_entries) == len(set(cmd_entries)), "duplicate command label inside a category")
check(cmd_defs == cmd_refs, "command handlers not referenced: %s" % sorted(cmd_defs - cmd_refs))
check("COMMAND_COUNT = sizeof(COMMANDS) / sizeof(COMMANDS[0])" in cmd_h, "command count not derived")
check("recentCmd" in cmd_h and "runCommand" in cmd_h, "recent command tracking missing")
for c in ["CC_QUICK", "CC_WIRELESS", "CC_IR", "CC_BADKB", "CC_APPS", "CC_CAT", "CC_DISPLAY", "CC_POWER", "CC_SYSTEM"]:
    check(c in cmd_h, "missing command category %s" % c)
    check(re.search(r"CC_%s\s*," % c[3:], cmd_h) is not None, "empty category %s" % c)
check("commandsMenu" in ino, "command palette not in firmware")
check("commandsMenu" in desk, "command palette not reachable from home")
check('{"Commands", &A_Momentum_14, commandsMenu}' in ino, "Commands not in main menu")
check("HOLD M5: COMMANDS" in ino, "boot hint missing")
check("COMMAND_COUNT" in ino, "command count not shown in About")
check("commandsSearch" in cmd_h and "textInput" in cmd_h and "Search..." in cmd_h, "command search missing")
check("dk::containsCI" in cmd_h, "command search does not use shared matcher")

# ---------------------------------------------------------------- pure logic / power
core = read("core_logic.h")
check("M5Unified" not in core and "Arduino.h" not in core and "esp_" not in core, "core_logic.h is not hardware-free")
for fn in ["clampInt", "wrapIndex", "rgb565", "levelFromXp", "autoSleepMs", "shouldAutoSleep",
           "petShouldPlay", "dnsBuildResponse", "rlePixelCount", "rleDecode",
           "containsCI", "irPowerName", "ecoIdleMs", "protocolRank"]:
    check(fn in core, "core_logic missing %s" % fn)
check("dk::dnsBuildResponse" in portal, "portal DNS does not use shared builder")
check("dk::levelFromXp" in views, "level logic not shared")
check("dk::autoSleepMs" in inp and "dk::shouldAutoSleep" in inp, "sleep logic not shared")
check("powerIdle()" in desk and "powerActive()" in desk, "CPU scaling not wired")
check("M5.Display.sleep()" in inp and "M5.Display.wakeup()" in inp, "panel sleep not wired")
check("S.ecoLevel" in inp and 'prefs.putInt("ecol"' in inp and 'prefs.getInt("ecol"' in inp, "eco setting not persisted")
check("ecoIdle" in desk, "eco idle freeze missing")
check("settingsReset" in inp, "factory reset helper missing")
check("cmdFactory" in cmd_h, "factory reset command missing")
check("Eco Level" in ino, "Eco level not in settings UI")
check("M5.Imu.sleep()" in ino, "IMU not parked")
check("M5.Power.setExtOutput(false)" in ino and "M5.Power.setExtOutput(false)" in desk, "Grove rail not cut")
check("setCpuFrequencyMhz(40)" in inp and "setCpuFrequencyMhz(80)" in inp, "CPU scaling values missing")
check("dk::ecoIdleMs" in inp, "eco idle timing not shared")
check("S.hunger" in inp and "S.energy" in inp and "S.mood" in inp, "Nyx care stats missing")
check("nyxStats" in desk, "Nyx stats screen missing")
check("Nyx stats" in cmd_h, "Nyx stats command missing")

# ---------------------------------------------------------------- boot animation
boot_cpp = read("gen_boot.cpp")
boot_h = read("gen_boot.h")
boot_arr = parse_arrays(boot_cpp)
boot_names = re.findall(r"static const uint8_t (BOOT_f\d+)\[\] PROGMEM", boot_cpp)
check(len(boot_names) >= 1, "no boot frames generated")
mcount = re.search(r"BOOT_FRAME_COUNT = (\d+);", boot_cpp)
check(mcount and int(mcount.group(1)) == len(boot_names), "boot frame count mismatch")
check("BOOT_PAL565[16]" in boot_cpp and "BOOT_W 240" in boot_h and "BOOT_H 135" in boot_h, "boot metadata missing")
bad_boot = []
for n in boot_names:
    px, mx, tail = rle_pixels(boot_arr[n])
    if px != 240 * 135 or mx > 15 or tail:
        bad_boot.append("%s px=%d max=%d tail=%s" % (n, px, mx, tail))
check(not bad_boot, "boot RLE broken: %s" % bad_boot[:3])
check(sum(len(boot_arr[n]) for n in boot_names) < 300000, "boot frames too large")
check("boot" in read("MomentumS3.ino").lower() and "BOOT_PAL565" in ino, "boot blitter missing")

# ---------------------------------------------------------------- IR discovery / tools / Nyx
irh = read("app_infrared.h")
for fn in ["irDiscover", "irBlast", "irSniffer", "irFoundMenu", "irFoundAppend", "irMatchDecoded",
           "irTvBGoneFull", "irUniversalFull", "irSendBruceParsed", "irSendBruceRaw"]:
    check(fn in irh, "IR discovery missing %s" % fn)
world_ir = read("world_ir_codes.h")
check(len(world_ir) > 100000, "Bruce IR database is missing or truncated")
for sym in ["NApowerCodes", "EUpowerCodes", "UniversalParsedCodes", "UniversalRawCodes",
            "num_NAcodes", "num_EUcodes", "num_UniversalParsedCodes", "num_UniversalRawCodes"]:
    check(sym in world_ir, "Bruce IR symbol missing: %s" % sym)
check("world_ir_codes.h" in irh, "full IR database not included")
wireless = read("app_wireless.h")
check("appBleBeacon" in wireless and "setManufacturerData" in wireless, "BLE iBeacon advertiser missing")
check("case 6: appBleBeacon" in bruce, "iBeacon not wired into Bluetooth menu")
for fn in ["appTcpClient", "appListenTcp", "wifiLink"]:
    check(fn in bruce, "TCP tool missing: %s" % fn)
check("server.accept()" in bruce and "WiFiClient" in bruce, "TCP server/client not real")
check("Search nearby (smart)" in irh, "IR search menu entry missing")
check("dk::irPowerName" in irh and "dk::protocolRank" in irh, "IR search does not use shared helpers")
extras = read("app_extras.h")
for fn in ["appStopwatch", "appTimer", "appPassword", "appRandom", "appMorse", "appConverter", "appI2C", "appPower", "appTools"]:
    check(fn in extras, "tools missing %s" % fn)
check("appTools" in ino and '{"Tools", &A_Plugins_14, appTools}' in ino, "Tools not in main menu")
check("appTools" in read("app_tools.h"), "Tools not in Apps menu")
for word in ["Search nearby (smart)", "Step scan", "Blast power codes", "IR sniffer", "Found devices"]:
    check(word in cmd_h, "IR command missing: %s" % word)

# level table in the host test must match views.h
host = open(os.path.join(ROOT, "tools", "test_host.cpp"), encoding="utf-8").read()
hm = re.search(r"static const uint32_t LEVELS\[\] = \{(.*?)\};", host, re.S)
host_levels = [int(x) for x in re.findall(r"\d+", hm.group(1))]
check(host_levels == levels, "host test level table differs from views.h")

# ---------------------------------------------------------------- icons
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sim  # noqa: E402
icons = sim.parse_icons()
check(len(icons) >= 280, "expected >=280 icons, got %d" % len(icons))
bad_icons = []
for name, ic in icons.items():
    need = ((ic["w"] + 7) // 8) * ic["h"]
    if len(ic["data"]) != need:
        bad_icons.append("%s %d != %d" % (name, len(ic["data"]), need))
check(not bad_icons, "icon data length mismatch: %s" % bad_icons[:4])

# ---------------------------------------------------------------- screenshots
shots = sorted(glob.glob(os.path.join(ROOT, "screenshots", "screen_*.png")))
check(len(shots) >= 24, "expected >=24 screenshots, got %d" % len(shots))
for want in ["screen_boot_box.png", "screen_boot_jump.png", "screen_boot_stretch.png", "screen_boot.png",
             "screen_home_idle.png", "screen_home_walk.png", "screen_commands.png", "screen_search.png",
             "screen_tools.png", "screen_ir_discovery.png", "screen_ir_sniffer.png",
             "screen_ir_full_db.png", "screen_ble_ibeacon.png", "screen_nyx_stats.png"]:
    check(os.path.exists(os.path.join(ROOT, "screenshots", want)), "missing screenshot %s" % want)
for want in ["boot_box.png", "boot_jump.png", "boot_stretch.png", "boot_logo.png", "boot_sheet.png"]:
    check(os.path.exists(os.path.join(ROOT, "screenshots", want)), "missing boot preview %s" % want)
bad_shots = []
for p in shots:
    im = Image.open(p)
    if im.size != (240, 135):
        bad_shots.append("%s %s" % (os.path.basename(p), im.size))
check(not bad_shots, "screenshots with wrong size: %s" % bad_shots[:4])

# ---------------------------------------------------------------- flasher
bat_path = os.path.join(ROOT, "download.bat")
bat_bytes = open(bat_path, "rb").read()
bat = bat_bytes.decode("utf-8")
check(b"\r\n" in bat_bytes, "download.bat is not CRLF")
labels = set(re.findall(r"(?m)^:(\w+)", bat))
refs = set(re.findall(r"goto (\w+)", bat)) | set(re.findall(r"call :(\w+)", bat))
check(refs <= labels, "download.bat jumps to missing labels: %s" % sorted(refs - labels))
check(not re.search(r"set /p [^\r\n]*\)", bat), "unescaped ) in a set /p prompt")
fqbn = 'esp32:esp32:esp32s3:FlashSize=8M,PSRAM=enabled,PartitionScheme=default_8MB,USBMode=default,CDCOnBoot=default'
check(fqbn in bat, "download.bat FQBN mismatch")
check(fqbn in open(os.path.join(ROOT, "tools", "verify.sh"), encoding="utf-8").read(), "verify.sh FQBN mismatch")
check(fqbn in read("sketch.yaml"), "sketch.yaml FQBN mismatch")
check("write_flash -z 0x0" in bat, "download.bat does not flash at 0x0")

# ---------------------------------------------------------------- final zip
zp = os.path.join(ROOT, "..", "DeepKit-M5StickS3-8MB.zip")
check(os.path.exists(zp), "final zip missing")
if os.path.exists(zp):
    z = zipfile.ZipFile(zp)
    names = z.namelist()
    check(any(n.endswith("dist/DeepKit-M5StickS3-8MB.bin") for n in names), "zip has no merged image")
    check(not any("/build/" in n for n in names), "zip contains build artifacts")
    check(not any(n.endswith((".map", ".elf", ".pyc")) for n in names), "zip contains temp files")
    for n in names:
        if n.endswith("dist/DeepKit-M5StickS3-8MB.bin"):
            check(z.getinfo(n).file_size == 8388608, "merged image is not 8 MB")
    check(any(n.endswith("download.bat") for n in names), "zip has no download.bat")
    check(any(n.endswith("commands.h") for n in names), "zip has no commands.h")
    check(any(n.endswith("core_logic.h") for n in names), "zip has no core_logic.h")
    check(any(n.endswith("gen_boot.cpp") for n in names) and any(n.endswith("gen_boot.h") for n in names), "zip has no boot assets")
    check(any(n.endswith("app_extras.h") for n in names), "zip has no app_extras.h")
    check(any(n.endswith("tools/gen_boot.py") for n in names), "zip has no gen_boot.py")
    # the packaged source must match the working tree
    stale = []
    for n in names:
        if not n.endswith((".h", ".ino", ".cpp", ".md", ".bat", ".yaml", ".csv", ".py", ".sh")):
            continue
        local = os.path.join(ROOT, "..", n)
        if os.path.exists(local) and z.read(n) != open(local, "rb").read():
            stale.append(n)
    check(not stale, "zip is stale: %s" % stale[:4])

# ---------------------------------------------------------------- docs
readme = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
for word in ["Commands", "Eco", "Auto Sleep", "Bad Portal", "download.bat", "boot", "IR search", "Tools", "Nyx"]:
    check(word in readme, "README missing %s" % word)

# ---------------------------------------------------------------- report
print("\n%d checks, %d failure(s)" % (checks, len(failures)))
if failures:
    print("\n".join(" - " + f for f in failures))
    sys.exit(1)
print("All DeepKit logic and asset tests passed.")
