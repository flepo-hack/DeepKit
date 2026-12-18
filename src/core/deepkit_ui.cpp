#include "deepkit_ui.h"

#include "deepkit_icons.h"
#include "deepkit_nyx.h"
#include "display.h"
#include "main_menu.h"
#include "mykeyboard.h"
#include "settings.h"
#include "utils.h"

#include <algorithm>
#include <stdio.h>
#include <string.h>
#include <vector>

// ---------------------------------------------------------------------------
// DeepKit boot and home screens.
//
// Nyx is the static line-art cat head from tools/gen_nyx.py
// (src/core/deepkit_nyx_data.cpp): a black cat with a white outline, pointed
// ears, slightly angry slanted eyes and short whiskers. The glyph is 35x30
// pixels and is drawn at 3x (105x90) on the landscape home screen and at 2x on
// the deep-sleep screen. There is no animation loop: the home screen only
// refreshes the clock and battery in the top corners. The category rail is the
// launcher; it is not part of the cat art.
// ---------------------------------------------------------------------------

namespace {

uint16_t bgC;

// Palette (RGB565) - matches the generated Nyx glyph and the boot screen.
constexpr uint16_t C_BG = 0x0042;  // near-black navy
constexpr uint16_t C_PANEL = 0x08A4;
constexpr uint16_t C_PANEL2 = 0x10E6;
constexpr uint16_t C_DIM2 = 0x320B;
constexpr uint16_t C_DIM = 0x5B50;
constexpr uint16_t C_GREEN = 0x5FF2;
constexpr uint16_t C_GREEN_DIM = 0x2D4C;
constexpr uint16_t C_CYAN = 0x573F;
constexpr uint16_t C_WHITE = 0xF7BF;
constexpr uint16_t C_RED = 0xF800;  // pure red, not the old coral
constexpr uint16_t C_BLACK = 0x0000;

constexpr int FOOT_Y = 120;
constexpr int STAGE_TOP = 4;
constexpr int RAIL_W = 132;
constexpr int RAIL_ROWS = 7;
constexpr int NYX_SCALE = 3;
constexpr int NYX_W_PX = DK_NYX_W * NYX_SCALE;  // 105
constexpr int NYX_H_PX = DK_NYX_H * NYX_SCALE;  // 90
constexpr int CAT_Y = 50;
constexpr int CAPTION_Y = 101;
constexpr int BOOT_CAT_Y = 58;
constexpr uint32_t HUD_REFRESH_MS = 500;  // clock / battery redraw period

uint32_t lastKey = 0;

// Rail
bool railOpen = false;
int railSel = 0;
MenuItemInterface *catEntries[6] = {};
String catNames[6];
bool catEnabled[6] = {};

int railX() { return tftWidth - RAIL_W - 4; }

// ---------------------------------------------------------------------------
// Small helpers
// ---------------------------------------------------------------------------
void palette() { bgC = bruceConfig.bgColor; }

// Rotation helpers: the home scene is laid out for the landscape panel, exactly
// like the rest of the menus. Keep tftWidth/tftHeight in sync when the user
// picked a portrait orientation in Flip Screen.
void applyRotation(int rot) {
    tft.setRotation(rot);
    tft.setRotation(rot);  // the S3 sometimes drops the first SPI command
    if (rot & 1) {
        tftWidth = TFT_HEIGHT;
        tftHeight = TFT_WIDTH;
    } else {
        tftWidth = TFT_WIDTH;
        tftHeight = TFT_HEIGHT;
    }
#if defined(HAS_TOUCH)
    tftHeight -= TOUCH_FOOTER_HEIGHT;
#endif
}

void keepSceneClock() {
    if (getCpuFrequencyMhz() != 80) setCpuFrequencyMhz(80);
}

int keycapWidth(const char *key) { return (int)strlen(key) * 6 + 8; }

int drawKeycap(int x, int y, const char *key, const char *action, uint16_t fg) {
    int kw = keycapWidth(key);
    tft.fillRoundRect(x, y, kw, 10, 2, C_PANEL);
    tft.drawRoundRect(x, y, kw, 10, 2, C_DIM2);
    tft.setTextSize(1);
    tft.setTextColor(fg, C_PANEL);
    tft.drawString(key, x + 4, y + 1, 1);
    tft.setTextColor(C_DIM, C_BG);
    tft.drawString(action, x + kw + 4, y + 1, 1);
    return kw + 4 + (int)strlen(action) * 6;
}

// ---------------------------------------------------------------------------
// Nyx glyph and HUD
// ---------------------------------------------------------------------------
void drawNyx(int cx, int cy, int scale) {
    dkNyxDraw(cx, cy, scale);
}

// "DeepKit <red dot> S3" at text size 1. A real bullet glyph is not in the
// built-in font, so the dot is a 3x3 filled square between the two words.
void drawBrandCaption(int cx, int y) {
    const char *a = "DeepKit";
    const char *b = "S3";
    const int wa = (int)strlen(a) * 6;
    const int wb = (int)strlen(b) * 6;
    const int dot = 3;
    const int gap = 5;
    int x = cx - (wa + gap + dot + gap + wb) / 2;
    tft.setTextSize(1);
    tft.setTextColor(C_WHITE, C_BG);
    tft.drawString(a, x, y, 1);
    x += wa + gap;
    tft.fillRect(x, y + 3, dot, dot, C_RED);
    x += dot + gap;
    tft.setTextColor(C_WHITE, C_BG);
    tft.drawString(b, x, y, 1);
}

struct HudState {
    char clockText[6] = "";
    int battery = -1;
    bool charging = false;
};

void drawHud(HudState &hud, bool force) {
    char clockText[6] = "--:--";
#if defined(HAS_RTC)
    struct tm now = _rtc.getTimeStruct();
#else
    struct tm now = rtc.getTimeStruct();
#endif
    updateTimeStr(now);
    snprintf(clockText, sizeof(clockText), "%.5s", timeStr);

    int battery = getBattery();
    if (battery > 100) battery = 100;
    if (battery < 0) battery = 0;
    bool charging = isCharging();

    if (!force && strcmp(clockText, hud.clockText) == 0 && battery == hud.battery && charging == hud.charging) return;
    strlcpy(hud.clockText, clockText, sizeof(hud.clockText));
    hud.battery = battery;
    hud.charging = charging;

    // Clock, top-left.
    tft.fillRect(4, 1, 42, 10, C_BG);
    tft.setTextSize(1);
    tft.setTextColor(C_WHITE, C_BG);
    tft.drawString(clockText, 6, 2, 1);

    // Battery, top-right: percentage text + a small 18x9 outline with fill.
    const int battX = tftWidth - 26;
    const int battY = 2;
    uint16_t battColor = (battery <= 15 && !charging) ? C_RED : C_GREEN;
    tft.fillRect(battX - 30, 1, 58, 11, C_BG);
    tft.setTextColor(charging ? C_CYAN : C_WHITE, C_BG);
    char pct[8];
    snprintf(pct, sizeof(pct), "%d%%", battery);
    tft.drawRightString(pct, battX - 4, 2, 1);
    tft.drawRoundRect(battX, battY, 20, 10, 2, C_DIM);
    tft.fillRect(battX + 20, battY + 3, 2, 4, C_DIM);
    int fill = (battery * 14 + 50) / 100;
    if (fill < 1 && battery > 0) fill = 1;
    if (fill > 0) tft.fillRect(battX + 3, battY + 3, fill, 4, battColor);
}

void drawFooter() {
    tft.fillRect(0, FOOT_Y, tftWidth, tftHeight - FOOT_Y, C_BG);
    const int y = FOOT_Y + 2;
    const int gap = 9;
    if (railOpen) {
        int w1 = keycapWidth("M5") + 4 + 4 * 6;
        int w2 = keycapWidth("SIDE") + 4 + 4 * 6;
        int w3 = keycapWidth("HOLD") + 4 + 2 * 6;
        int total = w1 + w2 + w3 + gap * 2;
        int x = (tftWidth - total) / 2;
        x += drawKeycap(x, y, "M5", "next", C_GREEN) + gap;
        x += drawKeycap(x, y, "SIDE", "prev", C_CYAN) + gap;
        drawKeycap(x, y, "HOLD", "ok", C_RED);
    } else {
        int w1 = keycapWidth("M5") + 4 + 4 * 6;
        int w2 = keycapWidth("SIDE") + 4 + 4 * 6;
        int total = w1 + w2 + gap;
        int x = (tftWidth - total) / 2;
        x += drawKeycap(x, y, "M5", "menu", C_GREEN) + gap;
        drawKeycap(x, y, "SIDE", "back", C_CYAN);
    }
}

void paintHome(HudState *hud = nullptr) {
    tft.fillScreen(C_BG);
    drawNyx(tftWidth / 2, CAT_Y, NYX_SCALE);
    drawBrandCaption(tftWidth / 2, CAPTION_Y);
    drawFooter();
    if (hud) {
        drawHud(*hud, true);
    } else {
        HudState fresh;
        drawHud(fresh, true);
    }
}

// ---------------------------------------------------------------------------
// Category rail
// ---------------------------------------------------------------------------
void drawRail(int x, int sel) {
    const int y0 = STAGE_TOP;
    const int h = FOOT_Y - STAGE_TOP;
    tft.fillRoundRect(x, y0, RAIL_W, h, 4, C_PANEL);
    tft.drawRoundRect(x, y0, RAIL_W, h, 4, C_DIM2);
    tft.fillRoundRect(x, y0, RAIL_W, 14, 4, C_PANEL2);
    tft.setTextSize(1);
    tft.setTextColor(C_GREEN, C_PANEL2);
    tft.drawString("Categories", x + 8, y0 + 3, 1);
    tft.setTextColor(C_DIM, C_PANEL2);
    tft.drawRightString("hold=ok", x + RAIL_W - 8, y0 + 3, 1);

    int ry = y0 + 16;
    for (int i = 0; i < RAIL_ROWS; i++) {
        bool chosen = (i == sel);
        bool enabledRow = (i >= 6) || catEnabled[i];
        if (chosen) {
            tft.fillRoundRect(x + 3, ry - 1, RAIL_W - 6, 10, 3, C_PANEL2);
            tft.fillRoundRect(x + 1, ry - 1, 3, 10, 1, C_GREEN);
        }
        uint16_t fg = chosen ? C_GREEN : (enabledRow ? C_WHITE : C_DIM);
        uint16_t iconFg = chosen ? C_GREEN : (enabledRow ? C_CYAN : C_DIM);
        DKIconId id = (i >= 6) ? DK_ICON_GRID : dkIconForLabel(catNames[i]);
        dkDrawIcon(id, x + 6, ry, 10, iconFg);
        tft.setTextSize(1);
        tft.setTextColor(fg, chosen ? C_PANEL2 : C_PANEL);
        String label = (i >= 6) ? String("All apps") : catNames[i];
        tft.drawString(label.substring(0, 17), x + 20, ry + 1, 1);
        if (chosen) {
            tft.drawLine(x + RAIL_W - 10, ry + 2, x + RAIL_W - 7, ry + 5, C_GREEN);
            tft.drawLine(x + RAIL_W - 7, ry + 5, x + RAIL_W - 10, ry + 8, C_GREEN);
        }
        ry += 10;
    }
    tft.setTextColor(C_DIM, C_PANEL);
    tft.drawCentreString("hold Side = close", x + RAIL_W / 2, y0 + h - 11, 1);
}

void loadCategories() {
    std::vector<MenuItemInterface *> items = mainMenu.getItems();
    for (int i = 0; i < 6; i++) {
        catEntries[i] = i < (int)items.size() ? items[i] : nullptr;
        catNames[i] = catEntries[i] ? catEntries[i]->getName() : String("--");
        catEnabled[i] =
            catEntries[i] &&
            std::find(bruceConfig.disabledMenus.begin(), bruceConfig.disabledMenus.end(), catNames[i]) ==
                bruceConfig.disabledMenus.end();
    }
}

// ---------------------------------------------------------------------------
// Behaviour
// ---------------------------------------------------------------------------
void showMessage(const char *msg, uint32_t ms, HudState *hud = nullptr) {
    tft.fillRect(0, 0, tftWidth, 12, C_BG);
    tft.setTextSize(1);
    tft.setTextColor(C_RED, C_BG);
    tft.drawCentreString(msg, tftWidth / 2, 2, 1);
    delay(ms);
    paintHome(hud);
}

void openRail() {
    railOpen = true;
    railSel = 0;
    const int target = railX();
    for (int step = 1; step <= 4; step++) {
        int x = tftWidth - (tftWidth - target) * step / 4;
        paintHome();
        drawRail(x, railSel);
        delay(10);
    }
    drawRail(target, railSel);
}

void closeRail() {
    const int target = railX();
    for (int step = 3; step >= 0; step--) {
        int x = tftWidth - (tftWidth - target) * step / 4;
        paintHome();
        drawRail(x, railSel);
        delay(8);
    }
    railOpen = false;
    paintHome();
}

void catHome() {
    const int savedRot = bruceConfigPins.rotation & 3;
    const bool portrait = (savedRot & 1) == 0;
    if (portrait) applyRotation(savedRot ^ 3);

    palette();
    uint32_t prevCpu = getCpuFrequencyMhz();
    if (prevCpu > 80) setCpuFrequencyMhz(80);

    loadCategories();
    lastKey = millis();
    railOpen = false;
    railSel = 0;

    HudState hud;
    paintHome(&hud);
    uint32_t lastHud = millis();

    while (true) {
        uint32_t now = millis();
        keepSceneClock();

        if (!railOpen) {
            // M5 (short or long) opens the category rail; Side leaves the
            // home screen and lets the normal main menu take over. Read both
            // events so a short press never leaves the long-press flag behind.
            bool m5 = check(NextPress);
            m5 |= check(SelPress);
            bool side = check(PrevPress);
            side |= check(EscPress);
            if (m5) {
                lastKey = now;
                openRail();
            } else if (side) {
                lastKey = now;
                break;
            }
        } else {
            // In the rail: M5 down, Side up, hold M5 selects, hold Side closes.
            bool next = check(NextPress);
            bool prev = check(PrevPress);
            bool ok = check(SelPress);
            bool close = check(EscPress);

            if (ok) {
                lastKey = now;
                int sel = railSel;
                closeRail();
                if (sel == 6) break;  // classic All apps grid
                if (sel == 4) {
                    // Nyx row: the home screen is already showing the cat, so
                    // selecting it simply closes the rail.
                    lastHud = millis();
                    continue;
                }
                if (!catEnabled[sel]) {
                    showMessage("hidden app", 1400, &hud);
                    lastHud = millis();
                    continue;
                }
                if (catEntries[sel]) {
                    // Open the module in the user's saved rotation; the home
                    // screen itself is always drawn in landscape.
                    applyRotation(savedRot);
                    catEntries[sel]->optionsMenu();
                    returnToMenu = false;
                    applyRotation(portrait ? (savedRot ^ 3) : savedRot);
                    palette();
                    loadCategories();
                    lastKey = millis();
                    lastHud = lastKey;
                    paintHome(&hud);
                } else {
                    paintHome(&hud);
                    lastHud = millis();
                }
                continue;
            }
            if (next) {
                lastKey = now;
                railSel = (railSel + 1) % RAIL_ROWS;
                drawRail(railX(), railSel);
            } else if (prev) {
                lastKey = now;
                railSel = (railSel + RAIL_ROWS - 1) % RAIL_ROWS;
                drawRail(railX(), railSel);
            } else if (close) {
                lastKey = now;
                closeRail();
                lastHud = millis();
                continue;
            }
        }

        keepSceneClock();
        if (check(AnyKeyPress)) lastKey = now;

        // Static scene: only the HUD (clock and battery) needs a refresh.
        if (!railOpen && now - lastHud >= HUD_REFRESH_MS) {
            lastHud = now;
            drawHud(hud, false);
        }

        if (bruceConfig.sleepTimeout > 0 &&
            (now - lastKey) >= (uint32_t)bruceConfig.sleepTimeout * 1000UL && !isCharging()) {
            goToDeepSleep();
            break;
        }

        delay(20);
    }

    if (prevCpu > 80) setCpuFrequencyMhz(prevCpu);
    railOpen = false;
    applyRotation(bruceConfigPins.rotation & 3);
    tft.fillScreen(bruceConfig.bgColor);
}

}  // namespace

// ---------------------------------------------------------------------------
// Public entry points
// ---------------------------------------------------------------------------
void deepkitBootScreen() {
    palette();
    const int rot = bruceConfigPins.rotation & 3;
    const int splashRot = (rot & 1) ? (rot ^ 3) : rot;
    tft.setRotation(splashRot);
    tft.setRotation(splashRot);
    if (splashRot & 1) {
        tftWidth = TFT_HEIGHT;
        tftHeight = TFT_WIDTH;
    } else {
        tftWidth = TFT_WIDTH;
        tftHeight = TFT_HEIGHT;
    }
    tft.fillScreen(C_BG);

    const int cx = tftWidth / 2;
    drawNyx(cx, BOOT_CAT_Y, NYX_SCALE);

    const char *title = "DEEPKIT";
    int tx = cx - (int)strlen(title) * 8;
    tft.setTextSize(2);
    tft.setTextColor(C_WHITE, C_BG);
    unsigned long t0 = millis();
    for (int i = 0; title[i]; i++) {
        tft.drawString(String(title[i]), tx + i * 16, 112, 1);
        tft.fillRect(tx + (i + 1) * 16, 112, 8, 16, C_GREEN);
        delay(45);
        tft.fillRect(tx + (i + 1) * 16, 112, 8, 16, C_BG);
        if (check(AnyKeyPress)) break;
    }
    tft.setTextSize(1);
    tft.setTextColor(C_DIM, C_BG);
    tft.drawCentreString("hacker cat firmware", cx, 132, 1);
    tft.setTextColor(C_GREEN_DIM, C_BG);
    tft.drawCentreString("booting nyx...", cx, 148, 1);

    const int barX = 34, barY = 162, barW = tftWidth - 68, barH = 4;
    tft.drawRect(barX, barY, barW, barH, C_DIM2);
    while (millis() - t0 < 2300) {
        unsigned long elapsed = millis() - t0;
        int p = (int)(elapsed * (barW - 2) / 2300);
        tft.fillRect(barX + 1, barY + 1, p, barH - 2, C_GREEN);
        if (check(AnyKeyPress)) break;
        delay(30);
    }
    delay(180);

    applyRotation(rot);
    tft.fillScreen(bgC);
}

void clearKeyEvents() {
    SelPress = false;
    EscPress = false;
    NextPress = false;
    PrevPress = false;
    AnyKeyPress = false;
}

void deepkitHomeScreen() {
    // A press that skipped the boot animation must not also act on the scene.
    clearKeyEvents();
    catHome();
}

void deepkitCatMenu() {
    clearKeyEvents();
    catHome();
}

void deepSleepInfo() {
    palette();
    tft.fillScreen(C_BG);
    // Static Nyx on the left; the sleep summary sits on the right.
    drawNyx(48, 58, 2);

    tft.setTextSize(2);
    tft.setTextColor(C_WHITE, C_BG);
    tft.drawString("Deep Sleep", 94, 16, 1);

    char line[48];
    tft.setTextSize(1);
    tft.setTextColor(C_GREEN, C_BG);
    if (bruceConfig.sleepTimeout > 0)
        snprintf(line, sizeof(line), "%d s idle -> deep sleep", bruceConfig.sleepTimeout);
    else
        snprintf(line, sizeof(line), "idle sleep is off");
    tft.drawString(line, 94, 40, 1);
    tft.setTextColor(C_WHITE, C_BG);
    tft.drawString("preparing sleep", 94, 54, 1);
    tft.setTextColor(C_DIM, C_BG);
    tft.drawString("clock kept", 94, 66, 1);
    tft.drawString("wake: M5 or Side", 94, 78, 1);
    tft.setTextColor(C_DIM2, C_BG);
    tft.drawCentreString("M5 or Side = sleep now", tftWidth / 2, 114, 1);

    for (int i = 3; i > 0; i--) {
        snprintf(line, sizeof(line), "sleeping in %d", i);
        tft.fillRect(94, 92, 136, 14, C_BG);
        tft.setTextSize(1);
        tft.setTextColor(C_RED, C_BG);
        tft.drawString(line, 94, 94, 1);
        unsigned long t = millis();
        while (millis() - t < 700) {
            if (check(AnyKeyPress)) {
                goToDeepSleep();
                return;
            }
            delay(20);
        }
    }
    goToDeepSleep();
}
