#include "deepkit_ui.h"

#include "deepkit_icons.h"
#include "display.h"
#include "main_menu.h"
#include "mykeyboard.h"

#include <algorithm>
#include <esp_attr.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#include <vector>

// ---------------------------------------------------------------------------
// DeepKit "hacker cat" home screen.
//
// Nyx sits behind a small laptop, types on the keyboard and the terminal fills
// with code. Everything is drawn from primitives and the shared 16x16 icon
// set, so the whole scene costs a few kilobytes of flash and repaints only the
// small regions that move. The look is deliberately close to Momentum:
// near-black navy, one mint accent, one cyan secondary, no decoration that
// does not carry information.
// ---------------------------------------------------------------------------

namespace {

uint16_t priC, secC, bgC;

// Palette (RGB565)
constexpr uint16_t C_BG = 0x0042;        // near-black navy
constexpr uint16_t C_WALL = 0x0884;      // wall
constexpr uint16_t C_WALL_DOT = 0x10E6;
constexpr uint16_t C_PANEL = 0x08A4;
constexpr uint16_t C_PANEL2 = 0x10E6;
constexpr uint16_t C_DESK = 0x18A4;
constexpr uint16_t C_DESK2 = 0x2907;
constexpr uint16_t C_EDGE = 0x5B50;
constexpr uint16_t C_SCREEN = 0x0041;
constexpr uint16_t C_SCREEN_BAR = 0x10E6;
constexpr uint16_t C_GREEN = 0x5FF2;
constexpr uint16_t C_GREEN_DIM = 0x2D4C;
constexpr uint16_t C_CYAN = 0x573F;
constexpr uint16_t C_MAGENTA = 0xFA32;
constexpr uint16_t C_PINK = 0xFCB7;
constexpr uint16_t C_WHITE = 0xF7BF;
constexpr uint16_t C_DIM = 0x5B50;
constexpr uint16_t C_DIM2 = 0x320B;
constexpr uint16_t C_ORANGE = 0xFD48;
constexpr uint16_t C_YELLOW = 0xFEED;
constexpr uint16_t C_RED = 0xFA8A;
constexpr uint16_t C_FUR = 0xD5BF;
constexpr uint16_t C_FUR_LIGHT = 0xE6FF;
constexpr uint16_t C_FUR2 = 0xA41B;
constexpr uint16_t C_FUR3 = 0x7AD6;
constexpr uint16_t C_CREAM = 0xFF9B;
constexpr uint16_t C_INK = 0x0841;
constexpr uint16_t C_EYE = 0x5FF2;
constexpr uint16_t C_WINDOW = 0x0884;
constexpr uint16_t C_CITY = 0x10C6;
constexpr uint16_t C_MOON = 0xFFDB;
constexpr uint16_t C_WOOD = 0x3946;

constexpr int HEADER_H = 18;
constexpr int FOOT_Y = 120;
constexpr int STAGE_TOP = HEADER_H;

constexpr int WIN_X = 8, WIN_Y = 28, WIN_W = 42, WIN_H = 58;
constexpr int DESK_Y = 104;
constexpr int LAP_X = 62, LAP_Y = 36, LAP_W = 116, LAP_H = 64;
constexpr int SCR_X = 66, SCR_Y = 40, SCR_W = 108, SCR_H = 56;
constexpr int TERM_X = 69, TERM_Y = 50, TERM_COLS = 17, TERM_ROWS = 5, TERM_LH = 8;
constexpr int BASE_X = 54, BASE_Y = 100, BASE_W = 132, BASE_H = 8;
constexpr int HEAD_X = 120, HEAD_Y = 21;
constexpr int RAIL_W = 132;

// ---------------------------------------------------------------------------
// State
// ---------------------------------------------------------------------------
enum CatMode : uint8_t { CAT_TYPING, CAT_BURST, CAT_PET, CAT_SLEEP };

RTC_DATA_ATTR static uint16_t catLines = 0;

CatMode mode = CAT_TYPING;
uint32_t modeSince = 0;
uint32_t lastKey = 0;
uint32_t lastFrame = 0;
uint32_t lastHead = 0;
uint32_t lastChar = 0;
uint32_t burstUntil = 0;
uint32_t petUntil = 0;

char term[TERM_ROWS][TERM_COLS + 1];
uint8_t termLen[TERM_ROWS];
uint16_t termColor[TERM_ROWS];
uint8_t termRow = 0;
uint8_t termCol = 0;
uint8_t srcIndex = 0;
const char *srcLine = nullptr;
uint8_t srcLen = 0;
bool lineDone = false;
uint32_t lineDoneAt = 0;
uint32_t cursorBlink = 0;
bool cursorOn = false;
uint16_t drawnLines = 0xFFFF;

const char *headerMsg = nullptr;
uint32_t headerMsgUntil = 0;

const char *const SOURCE[] = {
    "$ ssh nyx@deepkit",   "> ./hack --cat",    "[ok] wifi DeepKit", "[ok] bt nyx-0x1f",
    "[ok] ir 8355",        "loading payload",   "####------ 42%",    "########-- 84%",
    "########## 100%",     "ACCESS GRANTED",    "$ echo purr",       "purr",
    "$ cat secrets",       "nyan nyan nyan",    "$ ./nyx --type",    "typing...",
    "$ git commit -m",     "[main 0xcat] meow", "$ exit",            "connection closed",
};
constexpr int SOURCE_COUNT = sizeof(SOURCE) / sizeof(SOURCE[0]);

// Rail
bool railOpen = false;
int railSel = 0;
MenuItemInterface *catEntries[6] = {};
String catNames[6];
bool catEnabled[6] = {};

constexpr int RAIL_ROWS = 7;
int railX() { return tftWidth - RAIL_W - 4; }

// ---------------------------------------------------------------------------
// Small helpers
// ---------------------------------------------------------------------------
struct Rect {
    int16_t x, y, w, h;
};

void palette() {
    priC = bruceConfig.priColor;
    secC = bruceConfig.secColor;
    bgC = bruceConfig.bgColor;
}

// Rotation helpers: the scene is laid out for the landscape panel, exactly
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

// Keycap: one small rounded box plus the action word. This replaces the old
// "M5 yarn  Side mood" sentence with something that reads at a glance.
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

void drawWallRect(int x, int y, int w, int h) {
    if (w <= 0 || h <= 0) return;
    tft.fillRect(x, y, w, h, C_WALL);
    int startY = ((y + 3) / 8) * 8 + 4;
    for (int yy = startY; yy < y + h; yy += 8) {
        if (yy < y) continue;
        int startX = ((x + 3) / 8) * 8 + 4;
        for (int xx = startX; xx < x + w; xx += 8) {
            if (xx < x) continue;
            tft.drawPixel(xx, yy, C_WALL_DOT);
        }
    }
}

// ---------------------------------------------------------------------------
// Room: window, shelf, note, desk, laptop, mug
// ---------------------------------------------------------------------------
void drawWindowInner(uint32_t now) {
    const int ix = WIN_X + 3, iy = WIN_Y + 3, iw = WIN_W - 6, ih = WIN_H - 6;
    tft.fillRect(ix, iy, iw, ih, C_WINDOW);

    // Moon and stars
    tft.fillCircle(ix + iw - 11, iy + 13, 5, C_MOON);
    tft.fillCircle(ix + iw - 8, iy + 11, 4, C_WINDOW);
    tft.drawPixel(ix + 7, iy + 9, C_CREAM);
    tft.drawPixel(ix + 15, iy + 18, C_CREAM);
    tft.drawPixel(ix + 24, iy + 7, C_CREAM);

    // City silhouette
    static const uint8_t skyline[9] = {8, 14, 6, 18, 11, 16, 7, 13, 9};
    for (int i = 0; i < 9; i++) {
        int bx = ix + 2 + i * 4;
        int bh = skyline[i];
        tft.fillRect(bx, iy + ih - bh, 4, bh, C_CITY);
        tft.drawPixel(bx + 1, iy + ih - bh + 3, C_YELLOW);
        tft.drawPixel(bx + 3, iy + ih - bh + 7, C_YELLOW);
    }

    // Rain: four drops, deterministic positions, drifting with time.
    for (int i = 0; i < 4; i++) {
        int rx = ix + 4 + (i * 9 + (int)(now / 90) + i * 3) % (iw - 6);
        int ry = iy + 4 + ((int)(now / 70) + i * 17) % (ih - 16);
        tft.drawFastVLine(rx, ry, 4, C_CYAN);
        tft.drawPixel(rx - 1, ry + 4, C_GREEN_DIM);
    }
}

void drawWindowStatic() {
    tft.fillRoundRect(WIN_X - 1, WIN_Y - 1, WIN_W + 2, WIN_H + 2, 3, C_DESK2);
    tft.fillRect(WIN_X + 1, WIN_Y + 1, WIN_W - 2, WIN_H - 2, C_WINDOW);
    drawWindowInner(millis());
    tft.fillRect(WIN_X + WIN_W / 2 - 1, WIN_Y + 1, 2, WIN_H - 2, C_DESK2);
    tft.fillRect(WIN_X + 1, WIN_Y + WIN_H / 2 - 1, WIN_W - 2, 2, C_DESK2);
    tft.drawRoundRect(WIN_X - 1, WIN_Y - 1, WIN_W + 2, WIN_H + 2, 3, C_EDGE);
}

void drawShelf() {
    const int x = 196, y = 30, w = 40;
    tft.fillRect(x, y, w, 2, C_DESK2);
    static const uint16_t cols[4] = {C_MAGENTA, C_CYAN, C_ORANGE, C_FUR2};
    for (int i = 0; i < 4; i++) {
        tft.fillRect(x + 2 + i * 6, y - 9, 4, 9, cols[i]);
        tft.drawFastVLine(x + 2 + i * 6, y - 9, 9, C_INK);
    }
    tft.fillRect(x + 30, y - 6, 6, 6, C_WOOD);
    tft.drawLine(x + 33, y - 6, x + 33, y - 12, C_GREEN_DIM);
    tft.drawLine(x + 33, y - 9, x + 30, y - 11, C_GREEN);
    tft.drawLine(x + 33, y - 8, x + 36, y - 10, C_GREEN);
}

void drawNote() {
    const int x = 8, y = 90, w = 28, h = 14;
    tft.fillRect(x, y, w, h, C_CREAM);
    tft.drawRect(x, y, w, h, C_DIM);
    tft.fillRect(x + w - 6, y, 6, 3, C_DESK2);
    tft.setTextSize(1);
    tft.setTextColor(C_INK, C_CREAM);
    tft.drawString("TODO", x + 3, y + 2, 1);
    tft.drawFastHLine(x + 3, y + 10, 20, C_DIM);
    tft.drawRect(x + 3, y + 6, 3, 3, C_INK);
}

void drawDeskStatic() {
    tft.fillRect(0, DESK_Y, tftWidth, FOOT_Y - DESK_Y, C_DESK);
    tft.drawFastHLine(0, DESK_Y, tftWidth, C_EDGE);
    tft.fillRect(0, FOOT_Y - 5, tftWidth, 5, C_DESK2);
    tft.drawFastHLine(0, DESK_Y + 1, tftWidth, C_GREEN_DIM);
}

void drawMugStatic() {
    const int x = 220, y = 98, w = 12, h = 12;
    tft.fillRoundRect(x, y, w, h, 2, C_WOOD);
    tft.drawCircle(x + w + 2, y + 6, 3, C_WOOD);
    tft.fillRect(x + 1, y + 2, w - 2, 2, C_DESK2);
    tft.drawFastVLine(x + 1, y + 1, h - 2, C_EDGE);
}

void drawLaptopStatic() {
    tft.fillRoundRect(BASE_X, BASE_Y, BASE_W, BASE_H, 2, C_DESK2);
    tft.drawFastHLine(BASE_X + 2, BASE_Y, BASE_W - 4, C_EDGE);
    for (int row = 0; row < 2; row++) {
        for (int i = 0; i < 16; i++) {
            int kx = BASE_X + 6 + i * 7;
            if (kx + 4 > BASE_X + BASE_W - 4) break;
            tft.fillRect(kx, BASE_Y + 2 + row * 3, 4, 2, C_DIM2);
        }
    }
    tft.fillRoundRect(LAP_X, LAP_Y, LAP_W, LAP_H, 4, C_DESK2);
    tft.drawRoundRect(LAP_X, LAP_Y, LAP_W, LAP_H, 4, C_EDGE);
    tft.fillRect(SCR_X, SCR_Y, SCR_W, SCR_H, C_SCREEN);
    tft.drawRect(SCR_X - 1, SCR_Y - 1, SCR_W + 2, SCR_H + 2, C_GREEN_DIM);
    tft.fillRect(SCR_X, SCR_Y, SCR_W, 8, C_SCREEN_BAR);
    tft.fillCircle(SCR_X + 4, SCR_Y + 4, 1, C_RED);
    tft.fillCircle(SCR_X + 8, SCR_Y + 4, 1, C_YELLOW);
    tft.fillCircle(SCR_X + 12, SCR_Y + 4, 1, C_GREEN);
    tft.setTextSize(1);
    tft.setTextColor(C_DIM, C_SCREEN_BAR);
    tft.drawString("nyx@deepkit", SCR_X + 18, SCR_Y + 1, 1);
    tft.drawPixel(LAP_X + LAP_W / 2, LAP_Y + 2, C_DIM);
}

// ---------------------------------------------------------------------------
// Terminal
// ---------------------------------------------------------------------------
uint16_t lineColorFor(const char *s) {
    if (s[0] == '$' || s[0] == '>') return C_CYAN;
    if (strncmp(s, "[ok]", 4) == 0) return C_GREEN;
    if (strncmp(s, "ACCESS", 6) == 0) return C_YELLOW;
    if (strncmp(s, "loading", 7) == 0) return C_GREEN_DIM;
    if (s[0] == '#') return C_GREEN_DIM;
    return C_GREEN;
}

void termClear() {
    for (int i = 0; i < TERM_ROWS; i++) {
        termLen[i] = 0;
        termColor[i] = C_GREEN;
        term[i][0] = 0;
    }
    termRow = 0;
    termCol = 0;
    srcIndex = 0;
    srcLine = SOURCE[0];
    srcLen = strlen(srcLine);
    lineDone = false;
    lineDoneAt = 0;
}

void termDrawRow(int row) {
    int y = TERM_Y + row * TERM_LH;
    tft.fillRect(TERM_X, y, SCR_W - 6, TERM_LH, C_SCREEN);
    if (termLen[row] == 0) return;
    tft.setTextSize(1);
    tft.setTextColor(termColor[row], C_SCREEN);
    tft.drawString(String(term[row]), TERM_X, y, 1);
}

void termDrawAll() {
    tft.fillRect(TERM_X, TERM_Y, SCR_W - 6, TERM_ROWS * TERM_LH, C_SCREEN);
    for (int i = 0; i < TERM_ROWS; i++) termDrawRow(i);
    cursorOn = true;
    cursorBlink = millis();
    if (termCol < TERM_COLS) {
        tft.fillRect(TERM_X + termCol * 6, TERM_Y + termRow * TERM_LH, 5, 7, C_GREEN);
    }
}

void termSleepScreen() {
    tft.fillRect(TERM_X, TERM_Y, SCR_W - 6, TERM_ROWS * TERM_LH, C_SCREEN);
    tft.setTextSize(1);
    tft.setTextColor(C_GREEN_DIM, C_SCREEN);
    tft.drawCentreString("zzz...", SCR_X + SCR_W / 2, TERM_Y + 14, 1);
    tft.setTextColor(C_DIM, C_SCREEN);
    tft.drawCentreString("nyx is sleeping", SCR_X + SCR_W / 2, TERM_Y + 26, 1);
}

void termCursor(bool on) {
    if (termCol >= TERM_COLS) {
        cursorOn = on;
        return;
    }
    if (on == cursorOn) return;
    cursorOn = on;
    int x = TERM_X + termCol * 6;
    int y = TERM_Y + termRow * TERM_LH;
    if (on) tft.fillRect(x, y, 5, 7, C_GREEN);
    else tft.fillRect(x, y, 5, 7, C_SCREEN);
}

void termNextSource() {
    srcIndex = (srcIndex + 1) % SOURCE_COUNT;
    srcLine = SOURCE[srcIndex];
    srcLen = strlen(srcLine);
    termCol = 0;
}

void termScroll() {
    for (int i = 0; i < TERM_ROWS - 1; i++) {
        memcpy(term[i], term[i + 1], TERM_COLS + 1);
        termLen[i] = termLen[i + 1];
        termColor[i] = termColor[i + 1];
    }
    termLen[TERM_ROWS - 1] = 0;
    term[TERM_ROWS - 1][0] = 0;
    termColor[TERM_ROWS - 1] = C_GREEN;
    termRow = TERM_ROWS - 1;
    termCol = 0;
    termDrawAll();
    termNextSource();
    if (catLines < 9999) catLines++;
}

void termTick(uint32_t now) {
    if (mode == CAT_SLEEP) return;

    if (lineDone) {
        if ((int32_t)(now - lineDoneAt) >= 0) {
            lineDone = false;
            termScroll();
            lastChar = now;
        }
        return;
    }

    if (now - lastChar < 58) return;
    lastChar = now;

    if (termCol >= srcLen) {
        lineDone = true;
        lineDoneAt = now + 260;
        return;
    }

    char ch = srcLine[termCol];
    term[termRow][termCol] = ch;
    term[termRow][termCol + 1] = 0;
    termLen[termRow] = termCol + 1;
    termColor[termRow] = lineColorFor(srcLine);
    tft.setTextSize(1);
    tft.setTextColor(termColor[termRow], C_SCREEN);
    tft.drawString(String(ch), TERM_X + termCol * 6, TERM_Y + termRow * TERM_LH, 1);
    termCol++;
    termCursor(false);
    termCursor(true);
}

void termMatrix(uint32_t now) {
    static const char glyphs[] = "01<>[]{}#$%&*+=/\\|";
    tft.fillRect(TERM_X, TERM_Y, SCR_W - 6, TERM_ROWS * TERM_LH, C_SCREEN);
    tft.setTextSize(1);
    for (int row = 0; row < TERM_ROWS; row++) {
        for (int col = 0; col < TERM_COLS; col++) {
            if ((int)((now / 40 + row * 7 + col * 13) % 5) == 0) continue;
            char g[2] = {glyphs[(row * 13 + col * 7 + (int)(now / 60)) % (int)(sizeof(glyphs) - 1)], 0};
            tft.setTextColor((row + col) % 4 ? C_GREEN_DIM : C_GREEN, C_SCREEN);
            tft.drawString(String(g), TERM_X + col * 6, TERM_Y + row * TERM_LH, 1);
        }
    }
}

// ---------------------------------------------------------------------------
// Nyx
// ---------------------------------------------------------------------------
void drawCatHead(uint32_t now, bool blink, int bob, int ear, int pupilDx) {
    (void)now;
    const int hx = HEAD_X;
    const int hy = HEAD_Y + bob;

    tft.fillTriangle(hx - 18, hy - 5, hx - 13 + ear, hy - 21, hx - 2, hy - 9, C_FUR3);
    tft.fillTriangle(hx + 18, hy - 5, hx + 13 - ear, hy - 21, hx + 2, hy - 9, C_FUR3);
    tft.fillTriangle(hx - 16, hy - 7, hx - 13 + ear, hy - 19, hx - 4, hy - 10, C_FUR);
    tft.fillTriangle(hx + 16, hy - 7, hx + 13 - ear, hy - 19, hx + 4, hy - 10, C_FUR);
    tft.fillTriangle(hx - 13, hy - 9, hx - 12 + ear, hy - 16, hx - 7, hy - 11, C_PINK);
    tft.fillTriangle(hx + 13, hy - 9, hx + 12 - ear, hy - 16, hx + 7, hy - 11, C_PINK);

    tft.fillEllipse(hx, hy, 17, 16, C_FUR3);
    tft.fillEllipse(hx, hy, 16, 15, C_FUR);
    tft.fillEllipse(hx - 5, hy - 7, 10, 5, C_FUR_LIGHT);
    tft.fillTriangle(hx - 16, hy + 4, hx - 22, hy + 7, hx - 15, hy + 9, C_FUR2);
    tft.fillTriangle(hx + 16, hy + 4, hx + 22, hy + 7, hx + 15, hy + 9, C_FUR2);
    tft.drawLine(hx - 2, hy - 15, hx - 4, hy - 19, C_FUR_LIGHT);
    tft.drawLine(hx + 2, hy - 15, hx + 4, hy - 19, C_FUR_LIGHT);

    for (int side = -1; side <= 1; side += 2) {
        int ex = hx + side * 7;
        int ey = hy - 2;
        if (blink || mode == CAT_SLEEP) {
            tft.drawLine(ex - 4, ey, ex, ey + 1, C_INK);
            tft.drawLine(ex, ey + 1, ex + 4, ey, C_INK);
        } else if (mode == CAT_PET) {
            tft.drawLine(ex - 4, ey + 1, ex, ey - 2, C_INK);
            tft.drawLine(ex, ey - 2, ex + 4, ey + 1, C_INK);
        } else {
            tft.fillEllipse(ex, ey, 4, 5, C_EYE);
            tft.fillEllipse(ex + pupilDx, ey + 1, 2, 3, C_INK);
            tft.drawPixel(ex + pupilDx - 1, ey - 2, C_WHITE);
            tft.drawPixel(ex + pupilDx + 1, ey + 3, C_GREEN_DIM);
        }
    }

    tft.fillEllipse(hx - 4, hy + 6, 4, 3, C_CREAM);
    tft.fillEllipse(hx + 4, hy + 6, 4, 3, C_CREAM);
    tft.fillEllipse(hx, hy + 7, 5, 3, C_CREAM);
    tft.fillTriangle(hx - 2, hy + 5, hx + 2, hy + 5, hx, hy + 7, C_PINK);
    if (mode == CAT_BURST) {
        tft.fillEllipse(hx, hy + 9, 3, 2, C_INK);
        tft.fillTriangle(hx - 2, hy + 8, hx, hy + 8, hx - 1, hy + 10, C_WHITE);
        tft.fillTriangle(hx + 2, hy + 8, hx, hy + 8, hx + 1, hy + 10, C_WHITE);
    } else {
        tft.drawLine(hx, hy + 7, hx - 2, hy + 9, C_INK);
        tft.drawLine(hx, hy + 7, hx + 2, hy + 9, C_INK);
    }

    tft.drawLine(hx - 8, hy + 5, hx - 20, hy + 2, C_CREAM);
    tft.drawLine(hx - 8, hy + 7, hx - 21, hy + 7, C_CREAM);
    tft.drawLine(hx - 8, hy + 9, hx - 20, hy + 12, C_CREAM);
    tft.drawLine(hx + 8, hy + 5, hx + 20, hy + 2, C_CREAM);
    tft.drawLine(hx + 8, hy + 7, hx + 21, hy + 7, C_CREAM);
    tft.drawLine(hx + 8, hy + 9, hx + 20, hy + 12, C_CREAM);

    if (mode == CAT_PET) {
        tft.fillEllipse(hx - 12, hy + 6, 4, 2, C_PINK);
        tft.fillEllipse(hx + 12, hy + 6, 4, 2, C_PINK);
    }

    tft.fillRect(hx - 13, hy + 13, 26, 4, C_MAGENTA);
    tft.fillRect(hx - 13, hy + 13, 26, 1, C_PINK);
    tft.fillCircle(hx, hy + 15, 1, C_YELLOW);
    tft.drawPixel(hx, hy + 15, C_INK);
}

void drawPaw(int x, int y, bool lifted) {
    int py = y - (lifted ? 2 : 0);
    tft.fillEllipse(x, py, 6, 4, C_FUR3);
    tft.fillEllipse(x, py, 5, 3, C_FUR);
    tft.drawLine(x - 3, py + 1, x - 3, py + 3, C_FUR2);
    tft.drawLine(x, py + 2, x, py + 4, C_FUR2);
    tft.drawLine(x + 3, py + 1, x + 3, py + 3, C_FUR2);
    if (lifted) {
        tft.drawPixel(x - 4, py - 4, C_CYAN);
        tft.drawPixel(x + 4, py - 5, C_GREEN);
    }
}

void drawPaws(uint32_t now, bool typing) {
    tft.fillRect(84, BASE_Y - 1, 72, 10, C_DESK2);
    tft.drawFastHLine(84, BASE_Y, 72, C_EDGE);
    for (int row = 0; row < 2; row++) {
        for (int i = 0; i < 16; i++) {
            int kx = BASE_X + 6 + i * 7;
            if (kx < 84 || kx + 4 > 156) continue;
            tft.fillRect(kx, BASE_Y + 2 + row * 3, 4, 2, C_DIM2);
        }
    }
    bool tap = typing && (now - lastChar) < 70;
    bool left = tap && ((termCol + termRow) & 1) == 0;
    bool right = tap && !left;
    drawPaw(98, BASE_Y + 3, left);
    drawPaw(142, BASE_Y + 3, right);
}

void drawTail(uint32_t now) {
    tft.fillRect(187, 84, 29, DESK_Y - 84, C_WALL);
    for (int yy = 88; yy < DESK_Y; yy += 8) tft.drawPixel(189, yy, C_WALL_DOT);
    tft.fillRect(187, DESK_Y, 29, 8, C_DESK);
    tft.drawFastHLine(187, DESK_Y, 29, C_GREEN_DIM);

    int sway = (int)(sinf((float)now * 0.0031f) * 4.0f);
    int px[4] = {188, 196, 204, 211};
    int py[4] = {106, 101 + sway / 2, 94 - sway / 2, 89 + sway};
    for (int i = 0; i < 3; i++) {
        for (int s = 0; s <= 8; s++) {
            int x = px[i] + (px[i + 1] - px[i]) * s / 8;
            int y = py[i] + (py[i + 1] - py[i]) * s / 8;
            tft.fillCircle(x, y, 3, C_FUR3);
        }
    }
    for (int i = 0; i < 3; i++) {
        for (int s = 0; s <= 8; s++) {
            int x = px[i] + (px[i + 1] - px[i]) * s / 8;
            int y = py[i] + (py[i + 1] - py[i]) * s / 8;
            tft.fillCircle(x, y, 2, C_FUR2);
        }
    }
    tft.fillCircle(px[3], py[3], 3, C_FUR);
    tft.fillCircle(px[3] - 1, py[3] - 1, 1, C_FUR_LIGHT);
}

void drawSteam(uint32_t now) {
    tft.fillRect(219, 82, 20, 15, C_WALL);
    for (int k = 0; k < 2; k++) {
        for (int i = 0; i < 8; i++) {
            int y = 95 - i * 2;
            int x = 224 + k * 5 + (int)(sinf((float)now * 0.004f + i * 0.8f + k) * 2.0f);
            tft.drawPixel(x, y, i < 3 ? C_DIM : C_WALL_DOT);
        }
    }
}

void drawHearts(uint32_t now) {
    if (mode != CAT_PET) return;
    for (int i = 0; i < 3; i++) {
        int t = (int)((now - modeSince) / 12 + i * 70) % 120;
        int x = 96 + i * 18 + (int)(sinf((float)t * 0.15f) * 3.0f);
        int y = 30 - t / 4;
        if (y < 2) continue;
        tft.drawPixel(x, y, C_PINK);
        tft.drawPixel(x - 1, y - 1, C_PINK);
        tft.drawPixel(x + 1, y - 1, C_PINK);
        tft.drawPixel(x, y + 1, C_PINK);
        tft.drawPixel(x - 2, y, C_PINK);
        tft.drawPixel(x + 2, y, C_PINK);
    }
}

void drawZzz(uint32_t now) {
    if (mode != CAT_SLEEP) return;
    int off = (int)((now / 300) % 3);
    tft.setTextSize(1);
    tft.setTextColor(C_CYAN, C_WALL);
    tft.drawString("z", 146, 22 - off, 1);
    tft.drawString("z", 154, 16 - off, 1);
    tft.setTextColor(C_DIM, C_WALL);
    tft.drawString("z", 162, 11 - off, 1);
}

// ---------------------------------------------------------------------------
// Chrome
// ---------------------------------------------------------------------------
void drawLoc() {
    char buf[8];
    snprintf(buf, sizeof(buf), "%04u", (unsigned)catLines);
    tft.fillRect(tftWidth - 48, 9, 46, 8, C_BG);
    tft.setTextSize(1);
    tft.setTextColor(C_DIM, C_BG);
    tft.drawString("LOC", tftWidth - 48, 9, 1);
    tft.setTextColor(C_GREEN, C_BG);
    tft.drawString(buf, tftWidth - 26, 9, 1);
    drawnLines = catLines;
}

void drawHeader(uint32_t now, const char *message, uint32_t messageUntil) {
    tft.fillRect(0, 0, tftWidth, HEADER_H, C_BG);
    dkDrawIcon(DK_ICON_CAT, 5, 2, 14, C_MAGENTA);
    tft.setTextSize(2);
    tft.setTextColor(C_WHITE, C_BG);
    tft.drawString("NYX", 23, 1, 1);

    tft.setTextSize(1);
    bool msg = message && (int32_t)(now - messageUntil) < 0;
    if (msg) {
        tft.setTextColor(C_GREEN, C_BG);
        tft.drawString(message, 62, 6, 1);
    } else {
        tft.setTextColor(C_DIM, C_BG);
        tft.drawString("// DEEPKIT", 62, 6, 1);
    }

    bool on = (now % 1600) < 1100;
    if (on) tft.fillRect(tftWidth - 58, 2, 3, 3, C_GREEN);
    tft.setTextColor(C_GREEN_DIM, C_BG);
    tft.drawString("ONLINE", tftWidth - 52, 1, 1);
    drawLoc();

    tft.drawFastHLine(0, HEADER_H - 1, tftWidth, C_DIM2);
}

void drawFooter() {
    tft.fillRect(0, FOOT_Y, tftWidth, tftHeight - FOOT_Y, C_BG);
    const int y = FOOT_Y + 2;
    int w1 = keycapWidth("M5") + 4 + 4 * 6;
    int w2 = keycapWidth("SIDE") + 4 + 3 * 6;
    int w3 = keycapWidth("HOLD") + 4 + 4 * 6;
    int gap = 7;
    int total = w1 + w2 + w3 + gap * 2;
    int x = (tftWidth - total) / 2;
    x += drawKeycap(x, y, "M5", "hack", C_GREEN) + gap;
    x += drawKeycap(x, y, "SIDE", "pet", C_CYAN) + gap;
    drawKeycap(x, y, "HOLD", "menu", C_MAGENTA);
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
    tft.drawString("MENU", x + 8, y0 + 3, 1);
    tft.setTextColor(C_DIM, C_PANEL2);
    tft.drawRightString("hold", x + RAIL_W - 8, y0 + 3, 1);

    int ry = y0 + 16;
    for (int i = 0; i < RAIL_ROWS; i++) {
        bool chosen = (i == sel);
        bool enabledRow = (i >= 6) || catEnabled[i];
        if (chosen) {
            tft.fillRoundRect(x + 3, ry - 1, RAIL_W - 6, 10, 3, C_GREEN);
            tft.fillRect(x + 1, ry - 1, 2, 10, C_CYAN);
        }
        uint16_t fg = chosen ? C_INK : (enabledRow ? C_WHITE : C_DIM);
        uint16_t iconFg = chosen ? C_INK : (enabledRow ? C_CYAN : C_DIM);
        DKIconId id = (i >= 6) ? DK_ICON_GRID : dkIconForLabel(catNames[i]);
        dkDrawIcon(id, x + 6, ry, 10, iconFg);
        tft.setTextSize(1);
        tft.setTextColor(fg, chosen ? C_GREEN : C_PANEL);
        String label = (i >= 6) ? String("All apps") : catNames[i];
        tft.drawString(label.substring(0, 17), x + 20, ry + 1, 1);
        if (chosen) {
            tft.drawLine(x + RAIL_W - 10, ry + 2, x + RAIL_W - 7, ry + 5, C_INK);
            tft.drawLine(x + RAIL_W - 7, ry + 5, x + RAIL_W - 10, ry + 8, C_INK);
        }
        ry += 10;
    }
    tft.setTextColor(C_DIM, C_PANEL);
    tft.drawCentreString("M5 open   Side back", x + RAIL_W / 2, y0 + h - 11, 1);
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
// Scene painting
// ---------------------------------------------------------------------------
void paintStatic() {
    tft.fillScreen(C_BG);
    drawWallRect(0, STAGE_TOP, tftWidth, FOOT_Y - STAGE_TOP);
    drawWindowStatic();
    drawShelf();
    drawNote();
    drawDeskStatic();
    drawMugStatic();
    drawLaptopStatic();
    drawFooter();
}

void paintFull(uint32_t now) {
    keepSceneClock();
    paintStatic();
    drawHeader(now, nullptr, 0);
    drawTail(now);
    drawSteam(now);
    if (mode == CAT_SLEEP) {
        termSleepScreen();
        drawCatHead(now, true, 2, 0, 0);
        drawZzz(now);
    } else {
        termDrawAll();
        drawCatHead(now, false, 0, 0, 0);
    }
    drawPaws(now, false);
}

// ---------------------------------------------------------------------------
// Behaviour
// ---------------------------------------------------------------------------
void showMessage(const char *msg, uint32_t now, uint32_t ms) {
    headerMsg = msg;
    headerMsgUntil = now + ms;
    drawHeader(now, msg, headerMsgUntil);
}

void enterMode(CatMode m, uint32_t now) {
    CatMode prev = mode;
    mode = m;
    modeSince = now;
    if (prev == CAT_SLEEP && m != CAT_SLEEP) {
        drawWallRect(144, 0, 28, 30);
        termDrawAll();
    }
    if (m == CAT_SLEEP) {
        termSleepScreen();
    } else if (m == CAT_BURST) {
        burstUntil = now + 1800;
        showMessage("HACK MODE", now, 1600);
    } else if (m == CAT_PET) {
        petUntil = now + 2600;
        showMessage("purr...", now, 2400);
    }
}

void updateIdle(uint32_t now) {
    if (mode == CAT_TYPING && (now - lastKey) > 15000) enterMode(CAT_SLEEP, now);
    if (mode == CAT_BURST && (int32_t)(now - burstUntil) >= 0) {
        mode = CAT_TYPING;
        modeSince = now;
        termDrawAll();
    }
    if (mode == CAT_PET && (int32_t)(now - petUntil) >= 0) {
        mode = CAT_TYPING;
        modeSince = now;
    }
}

// ---------------------------------------------------------------------------
// Home loop
// ---------------------------------------------------------------------------
void openRail(uint32_t now) {
    railOpen = true;
    railSel = 0;
    const int target = railX();
    for (int step = 1; step <= 4; step++) {
        int x = tftWidth - (tftWidth - target) * step / 4;
        paintFull(now);
        drawRail(x, railSel);
        delay(10);
    }
    drawRail(target, railSel);
}

void closeRail(uint32_t now) {
    const int target = railX();
    for (int step = 3; step >= 0; step--) {
        int x = tftWidth - (tftWidth - target) * step / 4;
        paintFull(now);
        drawRail(x, railSel);
        delay(8);
    }
    railOpen = false;
    paintFull(now);
}

void catHome() {
    const int savedRot = bruceConfigPins.rotation & 3;
    const bool portrait = (savedRot & 1) == 0;
    if (portrait) applyRotation(savedRot ^ 3);

    palette();
    uint32_t prevCpu = getCpuFrequencyMhz();
    if (prevCpu > 80) setCpuFrequencyMhz(80);

    loadCategories();
    if (catLines > 9999) catLines = 0;

    randomSeed(micros());
    termClear();
    mode = CAT_TYPING;
    modeSince = millis();
    lastKey = modeSince;
    lastChar = modeSince;
    lastFrame = 0;
    lastHead = 0;
    railOpen = false;
    railSel = 0;
    headerMsg = nullptr;

    paintFull(modeSince);

    Rect headRect = {96, 0, 48, 38};
    Rect winRect = {WIN_X + 1, WIN_Y + 1, WIN_W - 2, WIN_H - 2};
    uint32_t frameNo = 0;

    while (true) {
        uint32_t now = millis();
        keepSceneClock();

        if (!railOpen) {
            if (check(NextPress)) {
                lastKey = now;
                enterMode(CAT_BURST, now);
            } else if (check(PrevPress)) {
                lastKey = now;
                enterMode(CAT_PET, now);
            } else if (check(SelPress) || check(EscPress)) {
                lastKey = now;
                if (mode == CAT_SLEEP) enterMode(CAT_TYPING, now);
                openRail(now);
            }
        } else {
            bool moved = false;
            if (check(NextPress)) {
                lastKey = now;
                railSel = (railSel + 1) % RAIL_ROWS;
                moved = true;
            } else if (check(PrevPress)) {
                lastKey = now;
                railSel = (railSel + RAIL_ROWS - 1) % RAIL_ROWS;
                moved = true;
            }
            if (moved) drawRail(railX(), railSel);

            if (check(SelPress)) {
                lastKey = now;
                int sel = railSel;
                closeRail(now);
                if (sel == 6) break;  // classic All apps grid
                if (!catEnabled[sel]) {
                    showMessage("hidden app", now, 1400);
                    continue;
                }
                if (sel != 4 && catEntries[sel]) {
                    catEntries[sel]->optionsMenu();
                    returnToMenu = false;
                    int rot = bruceConfigPins.rotation & 3;
                    applyRotation((rot & 1) ? rot : (rot ^ 3));
                    palette();
                    loadCategories();
                    now = millis();
                    lastKey = now;
                    paintFull(now);
                } else {
                    paintFull(now);
                    showMessage("still here", now, 1200);
                }
                continue;
            }
            if (check(EscPress)) {
                lastKey = now;
                closeRail(now);
                continue;
            }
        }

        keepSceneClock();
        if (check(AnyKeyPress)) lastKey = now;

        if (headerMsg && (int32_t)(now - headerMsgUntil) >= 0) {
            headerMsg = nullptr;
            drawHeader(now, nullptr, 0);
        }

        if (bruceConfig.sleepTimeout > 0 &&
            (now - lastKey) >= (uint32_t)bruceConfig.sleepTimeout * 1000UL && !isCharging()) {
            goToDeepSleep();
            break;
        }

        if (railOpen) {
            delay(10);
            continue;
        }

        updateIdle(now);

        uint32_t frameMs = (mode == CAT_SLEEP) ? 240 : (mode == CAT_BURST ? 45 : 80);
        if (now - lastFrame < frameMs) {
            delay(4);
            continue;
        }
        lastFrame = now;
        frameNo++;

        if (mode == CAT_BURST) {
            if (frameNo % 2 == 0) termMatrix(now);
        } else {
            termTick(now);
        }

        bool blink = (mode == CAT_SLEEP) || ((now % 4600) < 110);
        int bob = (mode == CAT_SLEEP) ? 2 : (int)(sinf((float)now * 0.0022f) * 1.4f);
        int ear = ((now / 3700) % 2) ? 1 : 0;
        int pupil = (int)(termCol % 3) - 1;
        if (now - lastHead >= 70 || blink) {
            lastHead = now;
            drawWallRect(headRect.x, headRect.y, headRect.w, headRect.h);
            tft.fillRect(headRect.x, 36, headRect.w, 2, C_DESK2);
            if (mode == CAT_SLEEP) drawWallRect(144, 0, 28, 30);
            drawCatHead(now, blink, bob, ear, pupil);
            if (mode == CAT_PET) drawHearts(now);
            if (mode == CAT_SLEEP) drawZzz(now);
        }

        if (mode != CAT_SLEEP && (now - lastChar < 80 || frameNo % 3 == 0)) {
            drawPaws(now, mode == CAT_TYPING || mode == CAT_BURST);
        }

        if (frameNo % 2 == 0) drawTail(now);
        if (frameNo % 3 == 0) drawSteam(now);
        if (frameNo % 4 == 0) {
            tft.fillRect(winRect.x, winRect.y, winRect.w, winRect.h, C_WINDOW);
            drawWindowInner(now);
            tft.fillRect(WIN_X + WIN_W / 2 - 1, WIN_Y + 1, 2, WIN_H - 2, C_DESK2);
            tft.fillRect(WIN_X + 1, WIN_Y + WIN_H / 2 - 1, WIN_W - 2, 2, C_DESK2);
        }

        if (mode == CAT_TYPING && now - cursorBlink > 500) {
            cursorBlink = now;
            termCursor(!cursorOn);
        }

        if (drawnLines != catLines) drawLoc();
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

    dkDrawIconCentered(DK_ICON_CAT, tftWidth / 2, 50, 76, C_PANEL);
    dkDrawIconCentered(DK_ICON_CAT, tftWidth / 2, 50, 64, C_MAGENTA);

    const char *title = "DEEPKIT";
    int tx = tftWidth / 2 - (int)strlen(title) * 8;
    tft.setTextSize(2);
    tft.setTextColor(C_WHITE, C_BG);
    unsigned long t0 = millis();
    for (int i = 0; title[i]; i++) {
        tft.drawString(String(title[i]), tx + i * 16, 90, 1);
        tft.fillRect(tx + (i + 1) * 16, 90, 8, 16, C_GREEN);
        delay(45);
        tft.fillRect(tx + (i + 1) * 16, 90, 8, 16, C_BG);
        if (check(AnyKeyPress)) break;
    }
    tft.setTextSize(1);
    tft.setTextColor(C_DIM, C_BG);
    tft.drawCentreString("hacker cat firmware", tftWidth / 2, 108, 1);

    const int barX = 34, barY = 126, barW = tftWidth - 68, barH = 4;
    tft.drawRect(barX, barY, barW, barH, C_DIM2);
    while (millis() - t0 < 2300) {
        int p = (int)((millis() - t0) * (barW - 2) / 2300);
        tft.fillRect(barX + 1, barY + 1, p, barH - 2, C_GREEN);
        if (check(AnyKeyPress)) break;
        delay(30);
    }
    tft.setTextColor(C_GREEN_DIM, C_BG);
    tft.drawCentreString("booting nyx...", tftWidth / 2, 118, 1);
    delay(180);

    tft.setRotation(rot);
    tft.setRotation(rot);
    tft.fillScreen(bgC);
}

void deepkitHomeScreen() { catHome(); }
void deepkitCatMenu() { catHome(); }

void deepSleepInfo() {
    palette();
    tft.fillScreen(C_BG);
    dkDrawIconCentered(DK_ICON_SLEEP, tftWidth / 2, 30, 32, C_CYAN);
    tft.setTextSize(2);
    tft.setTextColor(C_WHITE, C_BG);
    tft.drawCentreString("Deep Sleep", tftWidth / 2, 48, 1);

    char line[48];
    tft.setTextSize(1);
    tft.setTextColor(C_GREEN, C_BG);
    if (bruceConfig.sleepTimeout > 0)
        snprintf(line, sizeof(line), "%d s idle -> deep sleep", bruceConfig.sleepTimeout);
    else
        snprintf(line, sizeof(line), "idle sleep is off");
    tft.drawCentreString(line, tftWidth / 2, 70, 1);
    tft.setTextColor(C_DIM, C_BG);
    tft.drawCentreString("WiFi + Bluetooth off   LOC kept", tftWidth / 2, 84, 1);
    tft.drawCentreString("wake: M5 or Side", tftWidth / 2, 96, 1);

    for (int i = 3; i > 0; i--) {
        snprintf(line, sizeof(line), "sleeping in %d", i);
        tft.fillRect(60, 110, tftWidth - 120, 12, C_BG);
        tft.setTextColor(C_MAGENTA, C_BG);
        tft.drawCentreString(line, tftWidth / 2, 110, 1);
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
