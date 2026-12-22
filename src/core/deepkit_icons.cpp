#include "deepkit_icons.h"

#include <globals.h>

namespace {

bool has(const String &s, const char *needle) { return s.indexOf(needle) >= 0; }

}  // namespace

// Labels are the single source of truth for menus: a module may be renamed
// without touching the icon table, and a new module still gets a sensible
// glyph from its name.
DKIconId dkIconForLabel(const String &label) {
    String l = label;
    l.toLowerCase();

    if (l == "wireless" || l == "wi-fi") return DK_ICON_WIFI;
    if (l == "ir remote" || l == "ir") return DK_ICON_IR;
    if (l == "files") return DK_ICON_FOLDER;
    if (l == "tools" || l == "hardware") return DK_ICON_TOOLS;
    if (l == "pin tools") return DK_ICON_CHIP;
    if (l == "extras") return DK_ICON_GRID;
    if (l == "nyx" || l == "cat") return DK_ICON_CAT;
    if (l == "system") return DK_ICON_SYSTEM;
    if (l == "all apps" || l == "apps") return DK_ICON_GRID;
    if (l == "ble" || l == "bluetooth") return DK_ICON_BLUETOOTH;
    if (l == "games & tools" || l == "games") return DK_ICON_STAR;
    if (has(l, "snake") || has(l, "dino") || has(l, "dice")) return DK_ICON_STAR;
    if (has(l, "stopwatch")) return DK_ICON_CLOCK;
    if (has(l, "flashlight") || has(l, "torch")) return DK_ICON_BRIGHTNESS;
    if (has(l, "password")) return DK_ICON_SHIELD;

    if (has(l, "nrf")) return DK_ICON_NRF24;
    if (has(l, "lora")) return DK_ICON_LORA;
    if (has(l, "rfid") || has(l, "mifare") || has(l, "nfc")) return DK_ICON_RFID;
    if (has(l, "gps") || has(l, "location")) return DK_ICON_GPS;
    if (has(l, "ethernet") || has(l, " lan")) return DK_ICON_ETHERNET;
    if (has(l, "projector") || has(l, "epson")) return DK_ICON_PROJECTOR;
    if (has(l, "shutdown") || has(l, "power off")) return DK_ICON_POWER;
    if (has(l, "ir ") || has(l, "infrared") || has(l, "remote") || has(l, "tv-b-gone") || has(l, "tvbgone"))
        return DK_ICON_IR;
    if (has(l, "tv") || has(l, "hdmi") || has(l, "video")) return DK_ICON_TV;
    if (has(l, "fm") || has(l, "radio")) return DK_ICON_FM;
    if (has(l, "wifi") || has(l, "wi-fi") || has(l, "network") || has(l, "wireless")) return DK_ICON_WIFI;
    if (has(l, "web")) return DK_ICON_WEB;
    if (has(l, "script") || has(l, "javascript") || has(l, "interpreter") || has(l, " js")) return DK_ICON_SCRIPT;
    if (has(l, "sd")) return DK_ICON_SD;
    if (has(l, "file") || has(l, "littlefs") || has(l, "folder")) return DK_ICON_FOLDER;
    if (has(l, "clock") || has(l, "time") || has(l, "rtc")) return DK_ICON_CLOCK;
    if (has(l, "bright") || has(l, "sun")) return DK_ICON_BRIGHTNESS;
    if (has(l, "flip") || has(l, "screen") || has(l, "display")) return DK_ICON_TV;
    if (has(l, "battery") || has(l, "charge")) return DK_ICON_BATTERY;
    if (has(l, "sleep") || has(l, "idle") || has(l, "deep")) return DK_ICON_SLEEP;
    if (has(l, "power")) return DK_ICON_POWER;
    if (has(l, "system") || has(l, "config") || has(l, "setting") || has(l, "display") || has(l, "theme") ||
        has(l, "color"))
        return DK_ICON_SYSTEM;
    if (has(l, "about") || has(l, "info") || has(l, "version")) return DK_ICON_INFO;
    if (has(l, "back") || has(l, "exit") || has(l, "return")) return DK_ICON_BACK;
    if (has(l, "keyboard") || has(l, "key ")) return DK_ICON_KEYBOARD;
    if (has(l, "volume") || has(l, "sound") || has(l, "speaker") || has(l, "beep")) return DK_ICON_SPEAKER;
    if (has(l, "mic")) return DK_ICON_MIC;
    if (has(l, "chip") || has(l, "esp") || has(l, "cpu")) return DK_ICON_CHIP;
    if (has(l, "shield") || has(l, "secure") || has(l, "encrypt")) return DK_ICON_SHIELD;
    if (has(l, "terminal") || has(l, "console") || has(l, "serial")) return DK_ICON_TERMINAL;
    if (has(l, "i2c") || has(l, "spi") || has(l, "jtag") || has(l, "pin")) return DK_ICON_CHIP;
    if (has(l, "measure") || has(l, "voltage") || has(l, "multimeter")) return DK_ICON_POWER;
    if (has(l, "qr")) return DK_ICON_GRID;
    if (has(l, "shark") || has(l, "game")) return DK_ICON_STAR;
    if (has(l, "key reader") || has(l, "ibutton")) return DK_ICON_RFID;
    if (has(l, "search") || has(l, "scan") || has(l, "sniff")) return DK_ICON_SEARCH;
    if (has(l, "download") || has(l, "save") || has(l, "export")) return DK_ICON_DOWNLOAD;
    if (has(l, "upload") || has(l, "flash") || has(l, "update") || has(l, "firmware") || has(l, "install"))
        return DK_ICON_UPLOAD;
    if (has(l, "warning") || has(l, "error") || has(l, "alert") || has(l, "danger")) return DK_ICON_WARNING;
    if (has(l, "check") || has(l, "success") || has(l, "done")) return DK_ICON_CHECK;
    if (has(l, "heart") || has(l, "favorite")) return DK_ICON_HEART;
    if (has(l, "star")) return DK_ICON_STAR;
    if (has(l, "link") || has(l, "connect") || has(l, "pair")) return DK_ICON_LINK;
    if (has(l, "usb")) return DK_ICON_USB;
    if (has(l, "up")) return DK_ICON_UP;
    if (has(l, "down")) return DK_ICON_DOWN;
    if (has(l, "left")) return DK_ICON_LEFT;
    if (has(l, "right")) return DK_ICON_RIGHT;
    if (has(l, "enter") || has(l, "ok") || has(l, "select") || has(l, "confirm")) return DK_ICON_OK;
    if (has(l, "menu") || has(l, "option")) return DK_ICON_MENU;
    return DK_ICON_DOT;
}

// Nearest-neighbour scaling with run-length writes: an icon is static, so the
// few extra branches per row are cheaper than 256 individual pixels on SPI.
void dkDrawIcon(DKIconId id, int x, int y, int size, uint16_t color) {
    if (id >= DK_ICON_COUNT || size <= 0) return;
    const DKIconDef &def = DK_ICONS[id];
    for (int dy = 0; dy < size; dy++) {
        int sy = dy * 16 / size;
        uint16_t bits = def.row[sy];
        int runStart = -1;
        for (int dx = 0; dx <= size; dx++) {
            int sx = dx * 16 / size;
            bool on = (dx < size) && (bits & (1u << (15 - sx)));
            if (on && runStart < 0) runStart = dx;
            else if (!on && runStart >= 0) {
                tft.drawFastHLine(x + runStart, y + dy, dx - runStart, color);
                runStart = -1;
            }
        }
    }
}

void dkDrawIconCentered(DKIconId id, int cx, int cy, int size, uint16_t color) {
    dkDrawIcon(id, cx - size / 2, cy - size / 2, size, color);
}
