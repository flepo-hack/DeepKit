#!/usr/bin/env python3
"""Checks for the flashing/packaging tools, the web flasher and the docs.

Standard library only; no network access.
"""
import argparse
import contextlib
import hashlib
import io
import os
import re
import sys
import tempfile
import time
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import build_lite  # noqa: E402
import flash as fl  # noqa: E402
import package_flasher  # noqa: E402

IMAGES = ("DeepKit-M5StickS3-8MB.bin", "DeepKit-M5StickS3-8MB-lite.bin")


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


def test_flash_helpers():
    sums = "abc123  DeepKit-M5StickS3-8MB.bin\nDEF456 *DeepKit-M5StickS3-8MB-lite.bin\n"
    assert fl.parse_sums(sums, "DeepKit-M5StickS3-8MB.bin") == "abc123"
    assert fl.parse_sums(sums, "DeepKit-M5StickS3-8MB-lite.bin") == "def456"
    assert fl.parse_sums(sums, "other.bin") is None

    repo_sums = fl.read_sums_file(os.path.join(ROOT, "SHA256SUMS"))
    for name in IMAGES:
        assert re.match(r"^[0-9a-f]{64}$", repo_sums.get(name, "")), name

    with tempfile.TemporaryDirectory() as d:
        small = os.path.join(d, "small.bin")
        with open(small, "wb") as f:
            f.write(b"\xE9" * 10)
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                fl.verify_image(small, None)
                raise AssertionError("small image accepted")
            except SystemExit as exc:
                assert "too small" in str(exc)

        big = os.path.join(d, "big.bin")
        with open(big, "wb") as f:
            f.write(b"\xE9" * fl.MIN_SIZE)
        digest = hashlib.sha256(b"\xE9" * fl.MIN_SIZE).hexdigest()
        assert fl.sha256(big) == digest
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            fl.verify_image(big, digest)
        assert "matches SHA256SUMS" in out.getvalue()
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                fl.verify_image(big, "0" * 64)
                raise AssertionError("bad SHA accepted")
            except SystemExit as exc:
                assert "mismatch" in str(exc).lower()

        # Local images resolve their checksum from the repository SHA256SUMS
        # without touching the network.
        assert fl.expected_sha("DeepKit-M5StickS3-8MB-lite.bin", allow_remote=False) == \
            fl.sha256(os.path.join(ROOT, "DeepKit-M5StickS3-8MB-lite.bin"))
        assert fl.expected_sha("custom-name.bin", allow_remote=False) is None

        # --file with a missing path fails cleanly (no traceback, no network).
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                fl.resolve_image(argparse.Namespace(file=os.path.join(d, "nope.bin"), mode="lite", check=True))
                raise AssertionError("missing local file accepted")
            except SystemExit as exc:
                assert "File not found" in str(exc)

        # --file with a local custom image resolves offline and has no checksum.
        path, want = fl.resolve_image(argparse.Namespace(file=big, mode="lite", check=True))
        assert path == big and want is None

        # Local release-named file gets the local checksum, not a network fetch.
        release_like = os.path.join(d, "DeepKit-M5StickS3-8MB-lite.bin")
        with open(release_like, "wb") as f:
            f.write(b"\xE9" * fl.MIN_SIZE)
        path, want = fl.resolve_image(argparse.Namespace(file=release_like, mode="lite", check=True))
        assert path == release_like and want == repo_sums["DeepKit-M5StickS3-8MB-lite.bin"]

    assert fl.FILES == {
        "full": "DeepKit-M5StickS3-8MB.bin",
        "lite": "DeepKit-M5StickS3-8MB-lite.bin",
    }


def test_build_helpers():
    assert build_lite.MODES["lite"]["env"] == "m5stack-sticks3-lite"
    assert build_lite.MODES["full"]["env"] == "m5stack-sticks3"
    assert build_lite.MODES["lite"]["name"] == "DeepKit-M5StickS3-8MB-lite.bin"
    assert build_lite.MODES["full"]["name"] == "DeepKit-M5StickS3-8MB.bin"

    orig_argv = sys.argv
    try:
        sys.argv = ["build_lite.py", "--mode", "both", "--flash", "--no-build"]
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = build_lite.main()
        assert rc == 2, rc
        assert "--flash needs a single --mode" in err.getvalue()
    finally:
        sys.argv = orig_argv

    with tempfile.TemporaryDirectory() as d:
        sums = os.path.join(d, "SHA256SUMS")
        with open(sums, "w", encoding="utf-8") as f:
            f.write("old  DeepKit-M5StickS3-8MB-lite.bin\nkeep  other.bin\n")
        build_lite.update_sums("DeepKit-M5StickS3-8MB-lite.bin", "new", sums_path=sums)
        text = open(sums, encoding="utf-8").read()
        assert "new  DeepKit-M5StickS3-8MB-lite.bin" in text
        assert "keep  other.bin" in text and "old" not in text
        build_lite.update_sums("DeepKit-M5StickS3-8MB.bin", "full", sums_path=sums)
        text = open(sums, encoding="utf-8").read()
        assert "full  DeepKit-M5StickS3-8MB.bin" in text

        old = os.path.join(d, "old.bin")
        fresh = os.path.join(d, "fresh.bin")
        for path, mtime in ((old, time.time() - 3600), (fresh, time.time() + 5)):
            with open(path, "wb") as f:
                f.write(b"\xE9" * build_lite.MIN_SIZE)
            os.utime(path, (mtime, mtime))
        orig_m, orig_f = build_lite.merged_path, build_lite.factory_path
        try:
            build_lite.merged_path = lambda env: old
            build_lite.factory_path = lambda env: os.path.join(d, "missing.bin")
            try:
                build_lite.pick_source("m5stack-sticks3-lite", time.time(), require_fresh=True)
                raise AssertionError("stale image accepted for a fresh build")
            except SystemExit:
                pass
            assert build_lite.pick_source("m5stack-sticks3-lite", time.time(), require_fresh=False) == old
            build_lite.merged_path = lambda env: fresh
            assert build_lite.pick_source("m5stack-sticks3-lite", time.time(), require_fresh=True) == fresh
        finally:
            build_lite.merged_path, build_lite.factory_path = orig_m, orig_f

        # verify() rejects a wrong header byte and accepts a valid one.
        bad = os.path.join(d, "bad.bin")
        with open(bad, "wb") as f:
            f.write(b"\x00" + b"\x00" * (build_lite.MIN_SIZE - 1))
        try:
            build_lite.verify(bad)
            raise AssertionError("bad magic accepted")
        except SystemExit:
            pass
        assert build_lite.verify(fresh) == build_lite.MIN_SIZE


def test_package_flasher():
    assert re.match(r"^\d+\.\d+\.\d+$", package_flasher.VERSION), package_flasher.VERSION
    with tempfile.TemporaryDirectory() as d:
        lines = []
        for name in package_flasher.IMAGES:
            path = os.path.join(d, name)
            with open(path, "wb") as f:
                f.write(b"image:" + name.encode())
            lines.append("%s  %s" % (package_flasher.sha256(path), name))
        for name in package_flasher.WINDOWS + package_flasher.EXTRA:
            if name == "SHA256SUMS":
                continue
            with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                f.write("x")
        with open(os.path.join(d, "SHA256SUMS"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

        out, names = package_flasher.build_zip("9.9.9", out_dir=os.path.join(d, "dist"), root=d)
        assert os.path.basename(out) == "DeepKit-Flasher-v9.9.9.zip"
        with zipfile.ZipFile(out) as zf:
            assert sorted(zf.namelist()) == sorted(names)
            assert "SHA256SUMS" in zf.namelist() and "installer.bat" in zf.namelist()
            assert "FLASHING.md" in zf.namelist() and "flash.py" in zf.namelist()

        os.remove(os.path.join(d, package_flasher.IMAGES[0]))
        try:
            package_flasher.verify_images(root=d)
            raise AssertionError("missing image accepted")
        except SystemExit:
            pass


def test_web_flasher():
    html = read("flash-web/index.html")
    assert "./vendor/esptool-js-0.5.4.js" in html
    assert "unpkg.com" not in html, "flasher still loads code from a CDN"
    assert "readFlash" in html, "flasher does not verify the read-back"
    assert "SHA256SUMS" in html and "expectedHash" in html
    assert "hack burst" not in html and "Side short = pet" not in html
    assert "pet the cat" not in html.lower() and "Pick <strong>Nyx</strong>" not in html
    # The serial port is released after success or error so a retry works.
    assert "let transport = null" in html
    assert "const transport" not in html
    assert "transport = new Transport(port)" in html
    assert "transport.disconnect()" in html
    assert os.path.getsize(os.path.join(ROOT, "flash-web/vendor/esptool-js-0.5.4.js")) > 100_000
    assert os.path.exists(os.path.join(ROOT, "flash-web/vendor/esptool-js-LICENSE.txt"))


def test_tools_and_docs():
    sh = read("flash.sh")
    assert 'ARGS+=("$@")' in sh, "flash.sh drops extra options"
    assert "exec python3" in sh

    epson = read("src/modules/ir/epson_ir.cpp")
    found = re.findall(r'\{"[^"]+",\s*"[0-9A-Fa-f]{2} [0-9A-Fa-f]{2}"\}', epson)
    assert len(found) == 34, len(found)
    features = read("FEATURES.md")
    readme = read("README.md")
    bugs = read("BUGS.md")
    flashing = read("FLASHING.md")
    for doc in (features, readme):
        assert "29 ready codes" not in doc
        assert "Shutdown (all codes)" not in doc
    assert "34 ready codes" in features
    assert "81 03" in features

    # Docs describe the static line-art Nyx, not the removed animated sprite.
    for name, doc in (("README.md", readme), ("FEATURES.md", features), ("BUGS.md", bugs)):
        low = doc.lower()
        for old in ("40x32", "purr", "zzz", "sway", "swaying", "blink", "6-frame"):
            assert old not in low, (name, old)
    assert "35x30" in readme and "35x30" in features
    assert "line-art" in readme.lower()
    assert "v5 boot Nyx glyph" not in readme and "v5 boot Nyx glyph" not in features
    assert "DK_ICON_CAT" not in readme
    assert "gen_nyx.py" in readme

    # Lilac default theme (v5.10): device defaults, config migration, Web UI,
    # host palette, deauth screens and docs all follow the same colours.
    theme_h = read("src/core/theme.h")
    for needle in ("DEFAULT_PRICOLOR 0xE4BF", "DEFAULT_SECCOLOR 0xFF3F", "DEFAULT_BGCOLOR 0x1063"):
        assert needle in theme_h, needle
    config_cpp = read("src/core/config.cpp")
    assert "(priColor == 0xE1C6 && secColor == 0xFFFF)" in config_cpp, "old red default is not migrated"
    for doc in (readme, features, bugs):
        assert "lilac" in doc.lower(), "docs do not mention the lilac theme"
    for old in ("near-black navy palette, a red", "DeepKit navy/red palette"):
        assert old not in readme and old not in features, old
    assert "--color: #e695ff" in read("embedded_resources/web_interface/index.css")
    assert "--background: #17111f" in read("embedded_resources/web_interface/index.css")
    deauth = read("src/modules/wifi/deauther.cpp")
    assert "TFT_BLACK" not in deauth, "deauth overlays still paint black instead of the theme background"
    assert deauth.count("bruceConfig.bgColor") >= 7
    display_cpp = read("src/core/display.cpp")
    assert "bgcolor = bruceConfig.priColor;" in display_cpp, "status stripes do not follow the theme"
    assert "TFT_RED" not in read("src/core/menu_items/ConfigMenu.cpp"), "confirm dialogs still hard-code red"
    assert "TFT_RED" not in read("src/modules/wire/i2c_bus.cpp"), "I2C confirm still hard-codes red"
    main_cpp_theme = read("src/core/main_menu.cpp")
    assert "TFT_CYAN" not in main_cpp_theme, "grid icons still use the old cyan"

    # Docs match the shipped images and the release pack version.
    for name in IMAGES:
        size = "{:,} B".format(os.path.getsize(os.path.join(ROOT, name)))
        assert size in flashing, ("FLASHING.md size", name, size)
        assert "**%s**" % size in readme, ("README.md size", name, size)
        assert "**%s**" % size in features, ("FEATURES.md size", name, size)
    assert "preparing sleep" not in readme and "preparing sleep" not in features
    assert "no text" in readme and "no text" in features
    zip_name = "DeepKit-Flasher-v%s.zip" % package_flasher.VERSION
    assert zip_name in readme, "README.md release pack name"
    assert zip_name in flashing, "FLASHING.md release pack name"
    assert "--version %s" % package_flasher.VERSION in readme

    web = read("src/core/wifi/webInterface.cpp")
    assert "Access-Control-Allow-Origin" not in web, "wildcard CORS is back"
    assert "SameSite=Strict" in web, "cookie is not SameSite=Strict"
    assert "SameSite=Lax" not in web
    assert "defaultCreds" in web
    assert "esp_random()" in web
    assert "configured with password" not in web
    assert "webLoginLockUntil" in web and "webLoginFailCount" in web
    assert '"/wifi", HTTP_POST' in web, "/wifi must be POST only"
    assert 'request->getParam("pwd", true)' in web
    assert 'hasArg("usr")' not in web

    # Uploads honour the fs/folder args sent before the file, reject unsafe
    # paths and report a failure instead of looping back to retry.
    for needle in (
        "struct UploadTarget", "isSafePath(folder)", "isSafePath(fullPath)", "isValidName(fileName)",
        'request->hasArg("folder")', 'request->hasArg("fs")', 'uploadTarget.failed',
        'request->send(500, "text/plain", "Upload failed")', "Invalid folder.", "Invalid path.",
        '"/scripts", HTTP_GET', "getScriptsFolder(fs)", "fileName and filePath params required",
    ):
        assert needle in web, needle
    assert "goto RETRY" not in web
    rename_block = web[web.index('server->on("/rename"'):web.index('server->on("/cm"')]
    assert "isSafePath(filePath)" in rename_block and "isValidName(fileName)" in rename_block

    # Smart delete: safe recursive delete collects entries, then removes them.
    sd = read("src/core/sd_functions.cpp")
    delete_block = sd[sd.index("bool deleteFromSd("):sd.index("bool renameFile(")]
    assert 'path == "/"' in delete_block
    assert "std::vector<String> folders;" in delete_block and "std::vector<String> files;" in delete_block
    assert delete_block.index("dir.close();") < delete_block.index("fs.remove(file.c_str())")
    assert "fs.rmdir(path.c_str())" in delete_block

    # On-device Scripts menu gets Delete... with a confirmation; BLE Disconnect
    # stops the BLE stack.
    scripts_menu = read("src/core/menu_items/ScriptsMenu.cpp")
    assert '{"Delete...", delete_bjs_script}' in scripts_menu
    interp_cpp = read("src/modules/bjs_interpreter/interpreter.cpp")
    assert "void delete_bjs_script()" in interp_cpp
    assert 'displayMessage("Delete this script?", "Keep", nullptr, "Delete", bruceConfig.priColor)' in interp_cpp
    assert 'stopBLEStack()' in read("src/core/menu_items/BleMenu.cpp")

    # Built-in Games & Tools: native mini apps for a bare StickS3, wired into
    # the Hardware category, the Hide/Show list and the shared icon map.
    mini = read("src/modules/others/mini_apps.cpp")
    for needle in (
        "void snake_game()", "void dino_game()", "void dice_app()", "void stopwatch_app()",
        "void flashlight_app()", "void password_gen_app()", 'appTopBar("SNAKE"',
        'appTopBar("DINO RUN"', 'appTopBar("DICE"', 'appTopBar("STOPWATCH"',
        'appTopBar("PASSWORD"', "esp_random()", "previousMillis = millis();",
        "setBrightness(100, false);", "setBrightness(restore, false);",
    ):
        assert needle in mini, needle
    games_cpp = read("src/core/menu_items/GamesMenu.cpp")
    for label in ("Snake", "Dino Run", "Dice", "Stopwatch", "Flashlight", "Password Gen"):
        assert '"%s"' % label in games_cpp, label
    assert 'loopOptions(options, MENU_TYPE_SUBMENU, "Games & Tools")' in games_cpp
    assert 'MenuItemInterface("Games & Tools")' in read("src/core/menu_items/GamesMenu.h")
    main_h = read("src/core/main_menu.h")
    main_cpp = read("src/core/main_menu.cpp")
    assert '#include "menu_items/GamesMenu.h"' in main_h and "GamesMenu gamesMenu;" in main_h
    assert "&gamesMenu," in main_cpp and "&gamesMenu" in main_cpp.split("_allItems")[1]
    icons_cpp = read("src/core/deepkit_icons.cpp")
    for needle in (
        'has(l, "snake")', 'has(l, "dice")', 'has(l, "stopwatch")',
        'has(l, "flashlight")', 'has(l, "password")', '"games & tools"',
    ):
        assert needle in icons_cpp, needle
    preview = read("tools/deepkit_preview.py")
    for needle in ('"games & tools": "star"', '("snake", "star")', '("flashlight", "brightness")'):
        assert needle in preview, needle
    assert '("Games & Tools", "src/core/menu_items/GamesMenu.cpp")' in read("tools/gen_menu_shots.py")
    assert os.path.exists(os.path.join(ROOT, "screenshots/menu_games_tools_p1.png"))
    assert os.path.exists(os.path.join(ROOT, "screenshots/menu_games_tools_p2.png"))
    for doc in (features, readme, bugs):
        for needle in ("Games & Tools", "Dino Run", "Password Gen"):
            assert needle in doc, needle

    js = read("embedded_resources/web_interface/index.js")
    html = read("embedded_resources/web_interface/index.html")
    css = read("embedded_resources/web_interface/index.css")
    assert "default-creds-warning" in js
    assert "Saving WiFi Credentials" not in js
    assert "Saving Web UI credentials..." in js
    assert 'requestPost("/wifi"' in js
    assert "deepkitnet" in html and "admin / deepkit" in html

    # Web UI Scripts view: upload from a phone, run, edit + run, select and
    # delete several scripts, with the folder/fs sent before the file.
    for needle in (
        'id="scripts-bar"', 'id="open-scripts"', 'id="upload-script"', 'id="select-scripts"',
        'id="select-all-scripts"', 'id="delete-scripts"', 'id="scripts-status"',
    ):
        assert needle in html, needle
    assert 'EXECUTABLE.bin = "js run_from_file"' in js or "bin: \"js run_from_file\"" in js
    assert 'js run_from_file' in js
    for needle in (
        "SCRIPT_EXTENSIONS", "isScriptFile", "deleteSelectedScripts", "loadScriptsRoot",
        "setSelectionMode", "syncScriptsUi", "scripts-empty", "No scripts in this folder",
        'e.target.value = ""', 'pick.className = "pick"', 'aria-label', "Deleted ${",
        'append("folder"', 'append("fs"',
    ):
        assert needle in js, needle
    upload_block = js[js.index("async function uploadFile"):]
    upload_block = upload_block[:upload_block.index("\n}\n")]
    assert upload_block.index('append("folder"') < upload_block.index('append("file"')
    assert upload_block.index('append("fs"') < upload_block.index('append("file"')
    assert 'append("file"' in upload_block and "failUpload" in upload_block
    for needle in (".scripts-bar", ".pick", ".free-scripts", ".scripts-empty", "td.col-action"):
        assert needle in css, needle

    for path in ("embedded_resources/web_interface/index.html", "embedded_resources/web_interface/login.html"):
        assert "<title>Bruce</title>" not in read(path), path
    assert not os.path.exists(os.path.join(ROOT, ".github/workflows/PR_All_envs.yml"))
    assert os.path.exists(os.path.join(ROOT, ".github/workflows/ci.yml"))

    # Deep sleep shuts everything down and wakes on one button press.
    kb = read("src/core/mykeyboard.cpp")
    for needle in ("boardPeripheralSleep();", "esp_sleep_enable_ext1_wakeup(mask, ESP_EXT1_WAKEUP_ANY_LOW)",
                   "rtc_gpio_pullup_en", "turnOffDisplay();", "panelSleep(true);",
                   "ledcDetach(TFT_BL);", "esp_wifi_stop();", "esp_bt_controller_disable();",
                   "esp_deep_sleep_start();"):
        assert needle in kb, needle
    ini = read("boards/m5stack-sticks3/m5stack-sticks3.ini")
    assert "DEEPSLEEP_WAKEUP_PIN=11" in ini and "DEEPSLEEP_WAKEUP_PIN2=12" in ini
    iface = read("boards/m5stack-sticks3/interface.cpp")
    for needle in ("void boardPeripheralSleep()", "M5.Speaker.stop();", "M5.Speaker.end();",
                   "M5.Mic.end();", "ES8311_ADDR", "setExtOutput(false)",
                   "digitalWrite(bruceConfigPins.irTx, LOW)", "readRegister8(bmi_addr, 0x00, 100000) != 0x24",
                   "writeRegister8(bmi_addr, 0x7C, 0x01, 100000)",
                   "writeRegister8(bmi_addr, 0x7D, 0x00, 100000)", "SD.end();"):
        assert needle in iface, needle


def main():
    test_flash_helpers()
    test_build_helpers()
    test_package_flasher()
    test_web_flasher()
    test_tools_and_docs()
    print("ok: flash.py, build_lite.py, package_flasher.py, flash.sh, web flasher and docs checks pass")


if __name__ == "__main__":
    main()
