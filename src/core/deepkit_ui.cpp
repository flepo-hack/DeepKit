#include "deepkit_ui.h"

#include "deepkit_cat_sprite.h"
#include "deepkit_icons.h"
#include "display.h"
#include "main_menu.h"
#include "mykeyboard.h"

#include <algorithm>
#include <esp_attr.h>
#include <stdio.h>
#include <string.h>
#include <vector>

// ---------------------------------------------------------------------------
// DeepKit "hacker cat" home screen.
//
// Nyx sits beside a small laptop, one paw on the keyboard, and the terminal
// fills with code. The room, laptop and chrome are drawn from primitives; Nyx
// is a hand-built 64x64 4-bit sprite so she keeps a deliberate silhouette and
// repaints only a small region. The screen and keyboard use a subtle
// one-point perspective: the left edge is farther away and shorter, while the
// right edge under her paw is nearer, taller and lower. The lid and keyboard
// follow the same slope so the paw lands on the keys. The look is deliberately
// close to Momentum: near-black navy, one mint accent, one cyan secondary, no
// decoration that does not carry information.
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
constexpr uint16_t C_WHITE = 0xF7BF;
constexpr uint16_t C_DIM = 0x5B50;
constexpr uint16_t C_DIM2 = 0x320B;
constexpr uint16_t C_YELLOW = 0xFEED;
constexpr uint16_t C_RED = 0xFA8A;
constexpr uint16_t C_CREAM = 0xFF9B;
constexpr uint16_t C_WINDOW = 0x0884;
constexpr uint16_t C_CITY = 0x10C6;
constexpr uint16_t C_MOON = 0xFFDB;

constexpr int HEADER_H = 18;
constexpr int FOOT_Y = 120;
constexpr int STAGE_TOP = HEADER_H;

constexpr int WIN_X = 8, WIN_Y = 28, WIN_W = 42, WIN_H = 58;
constexpr int DESK_Y = 104;
constexpr int LAP_LX = 62, LAP_RX = 178;
constexpr int LAP_LTY = 38, LAP_RTY = 40;
constexpr int LAP_LBY = 98, LAP_RBY = 102;

// The laptop is seen from Nyx's right shoulder: the left side is farther
// away, so its screen edge is shorter. The right edge is nearer and taller,
// and the keyboard drops slightly toward her paw.
constexpr int SCR_LX = 68, SCR_RX = 174;
constexpr int SCR_LTY = 44, SCR_RTY = 45;
constexpr int SCR_LBY = 94, SCR_RBY = 96;
constexpr int TERM_X = 69, TERM_Y = 53, TERM_COLS = 17, TERM_ROWS = 5, TERM_LH = 8;
constexpr int BASE_LX = 52, BASE_RX = 200;
constexpr int BASE_LTY = 96, BASE_RTY = 98;
constexpr int BASE_LBY = 102, BASE_RBY = 106;
constexpr int CAT_X = 165, CAT_Y = 41;
constexpr int CAT_CLEAR_X = 175;
constexpr int RAIL_W = 132;

// ---------------------------------------------------------------------------
// State
// ---------------------------------------------------------------------------
RTC_DATA_ATTR static uint16_t catLines = 0;

uint32_t lastKey = 0;
uint32_t lastFrame = 0;
uint32_t lastCatDraw = 0;
int8_t lastCatFrame = -1;
uint32_t lastChar = 0;
bool pawDown = false;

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
// Room: window, desk, laptop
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

void drawDeskStatic() {
    tft.fillRect(0, DESK_Y, tftWidth, FOOT_Y - DESK_Y, C_DESK);
    tft.drawFastHLine(0, DESK_Y, tftWidth, C_EDGE);
    tft.fillRect(0, FOOT_Y - 5, tftWidth, 5, C_DESK2);
    tft.drawFastHLine(0, DESK_Y + 1, tftWidth, C_GREEN_DIM);
}

int lerpAt(int a, int b, int x, int x0, int x1) {
    return a + (x - x0) * (b - a) / (x1 - x0);
}

int screenTopAt(int x) { return lerpAt(SCR_LTY, SCR_RTY, x, SCR_LX, SCR_RX); }
int screenBottomAt(int x) { return lerpAt(SCR_LBY, SCR_RBY, x, SCR_LX, SCR_RX); }
int baseTopAt(int x) { return lerpAt(BASE_LTY, BASE_RTY, x, BASE_LX, BASE_RX); }
int baseBottomAt(int x) { return lerpAt(BASE_LBY, BASE_RBY, x, BASE_LX, BASE_RX); }
int lapTopAt(int x) { return lerpAt(LAP_LTY, LAP_RTY, x, LAP_LX, LAP_RX); }
int lapBottomAt(int x) { return lerpAt(LAP_LBY, LAP_RBY, x, LAP_LX, LAP_RX); }

void drawLaptopBase() {
    for (int x = BASE_LX; x <= BASE_RX; x++) {
        int y0 = baseTopAt(x);
        int y1 = baseBottomAt(x);
        tft.drawFastVLine(x, y0, y1 - y0 + 1, C_DESK2);
    }
    tft.drawLine(BASE_LX, BASE_LTY, BASE_RX, BASE_RTY, C_EDGE);
    tft.drawLine(BASE_LX, BASE_LBY, BASE_RX, BASE_RBY, C_EDGE);
    tft.drawFastVLine(BASE_LX, BASE_LTY, BASE_LBY - BASE_LTY + 1, C_EDGE);
    tft.drawFastVLine(BASE_RX, BASE_RTY, BASE_RBY - BASE_RTY + 1, C_EDGE);

    for (int row = 0; row < 2; row++) {
        for (int i = 0; i < 20; i++) {
            int kx = BASE_LX + 6 + i * 7;
            if (kx + 4 > BASE_RX - 4) break;
            tft.fillRect(kx, baseTopAt(kx) + 2 + row * 3, 4, 2, C_DIM);
        }
    }
}

void drawLaptopStatic() {
    for (int x = LAP_LX; x <= LAP_RX; x++) {
        tft.drawFastVLine(x, lapTopAt(x), lapBottomAt(x) - lapTopAt(x) + 1, C_DESK2);
    }
    tft.drawLine(LAP_LX, LAP_LTY, LAP_RX, LAP_RTY, C_EDGE);
    tft.drawLine(LAP_LX, LAP_LBY, LAP_RX, LAP_RBY, C_EDGE);
    tft.drawFastVLine(LAP_LX, LAP_LTY, LAP_LBY - LAP_LTY + 1, C_EDGE);
    tft.drawFastVLine(LAP_RX, LAP_RTY, LAP_RBY - LAP_RTY + 1, C_EDGE);

    for (int x = SCR_LX; x <= SCR_RX; x++) {
        int y0 = screenTopAt(x);
        int y1 = screenBottomAt(x);
        tft.drawFastVLine(x, y0, y1 - y0 + 1, C_SCREEN);
    }
    for (int x = SCR_LX; x <= SCR_RX; x++) {
        int y0 = screenTopAt(x);
        int y1 = min(y0 + 8, screenBottomAt(x));
        tft.drawFastVLine(x, y0, y1 - y0 + 1, C_SCREEN_BAR);
    }
    tft.drawLine(SCR_LX, SCR_LTY, SCR_RX, SCR_RTY, C_GREEN_DIM);
    tft.drawLine(SCR_LX, SCR_LBY, SCR_RX, SCR_RBY, C_GREEN_DIM);
    tft.drawFastVLine(SCR_LX, SCR_LTY, SCR_LBY - SCR_LTY + 1, C_GREEN_DIM);
    tft.drawFastVLine(SCR_RX, SCR_RTY, SCR_RBY - SCR_RTY + 1, C_GREEN_DIM);

    int hdrY = screenTopAt(SCR_LX + 4);
    tft.fillCircle(SCR_LX + 4, hdrY + 4, 1, C_RED);
    tft.fillCircle(SCR_LX + 8, screenTopAt(SCR_LX + 8) + 4, 1, C_YELLOW);
    tft.fillCircle(SCR_LX + 12, screenTopAt(SCR_LX + 12) + 4, 1, C_GREEN);
    tft.setTextSize(1);
    tft.setTextColor(C_DIM, C_SCREEN_BAR);
    tft.drawString("nyx@deepkit", SCR_LX + 18, screenTopAt(SCR_LX + 18) + 1, 1);
    tft.drawPixel((LAP_LX + LAP_RX) / 2, LAP_LTY + 2, C_DIM);
    drawLaptopBase();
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
    pawDown = false;
    srcIndex = 0;
    srcLine = SOURCE[0];
    srcLen = strlen(srcLine);
    lineDone = false;
    lineDoneAt = 0;
}

int termRowX(int row) { return TERM_X + row / 2; }

void termDrawRow(int row) {
    int x = termRowX(row);
    int y = TERM_Y + row * TERM_LH;
    tft.fillRect(x, y, TERM_COLS * 6, TERM_LH, C_SCREEN);
    if (termLen[row] == 0) return;
    tft.setTextSize(1);
    tft.setTextColor(termColor[row], C_SCREEN);
    tft.drawString(String(term[row]), x, y, 1);
}

void termDrawAll() {
    tft.fillRect(TERM_X, TERM_Y, TERM_COLS * 6, TERM_ROWS * TERM_LH, C_SCREEN);
    for (int i = 0; i < TERM_ROWS; i++) termDrawRow(i);
    cursorOn = true;
    cursorBlink = millis();
    if (termCol < TERM_COLS) {
        tft.fillRect(termRowX(termRow) + termCol * 6, TERM_Y + termRow * TERM_LH, 5, 7, C_GREEN);
    }
}

void termCursor(bool on) {
    if (termCol >= TERM_COLS) {
        cursorOn = on;
        return;
    }
    if (on == cursorOn) return;
    cursorOn = on;
    int x = termRowX(termRow) + termCol * 6;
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
    tft.drawString(String(ch), termRowX(termRow) + termCol * 6, TERM_Y + termRow * TERM_LH, 1);
    termCol++;
    pawDown = !pawDown;
    termCursor(false);
    termCursor(true);
}

// ---------------------------------------------------------------------------
// Nyx sprite
// ---------------------------------------------------------------------------
uint8_t catPixel(uint8_t frame, int x, int y) {
    const uint8_t *data = DK_CAT_FRAMES_PTR[frame];
    int idx = y * DK_CAT_W + x;
    uint8_t packed = data[idx >> 1];
    return (idx & 1) ? (packed & 0x0F) : (packed >> 4);
}

void drawCatBackground() {
    const int clearW = CAT_X + DK_CAT_W - CAT_CLEAR_X;
    drawWallRect(CAT_CLEAR_X, CAT_Y, clearW, DESK_Y - CAT_Y);
    tft.fillRect(CAT_CLEAR_X, DESK_Y, clearW, FOOT_Y - DESK_Y, C_DESK);
    tft.fillRect(CAT_CLEAR_X, FOOT_Y - 5, clearW, 5, C_DESK2);
    tft.drawFastHLine(CAT_CLEAR_X, DESK_Y, clearW, C_EDGE);
    tft.drawFastHLine(CAT_CLEAR_X, DESK_Y + 1, clearW, C_GREEN_DIM);
    // The sprite clear also covered the right edge of the lid; restore it
    // before the keyboard and the cat are painted back.
    for (int x = CAT_CLEAR_X; x <= LAP_RX; x++) {
        tft.drawFastVLine(x, lapTopAt(x), lapBottomAt(x) - lapTopAt(x) + 1, C_DESK2);
    }
    tft.drawLine(CAT_CLEAR_X, lapTopAt(CAT_CLEAR_X), LAP_RX, LAP_RTY, C_EDGE);
    tft.drawLine(CAT_CLEAR_X, lapBottomAt(CAT_CLEAR_X), LAP_RX, LAP_RBY, C_EDGE);
    tft.drawFastVLine(LAP_RX, LAP_RTY + 2, LAP_RBY - LAP_RTY - 4, C_EDGE);
    drawLaptopBase();
    tft.fillEllipse(CAT_X + 34, DESK_Y + 1, 22, 2, C_DIM2);
}

void drawCatFrame(uint8_t frame) {
    if (frame >= DK_CAT_FRAMES) frame = 0;
    drawCatBackground();
    for (int y = 0; y < DK_CAT_H; y++) {
        int x = 0;
        while (x < DK_CAT_W) {
            uint8_t v = catPixel(frame, x, y);
            int run = 1;
            while (x + run < DK_CAT_W && catPixel(frame, x + run, y) == v) run++;
            if (v) tft.drawFastHLine(CAT_X + x, CAT_Y + y, run, DK_CAT_PALETTE[v]);
            x += run;
        }
    }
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
    const int gap = 7;
    int w1, w2, w3 = 0;
    if (railOpen) {
        w1 = keycapWidth("M5") + 4 + 4 * 6;
        w2 = keycapWidth("SIDE") + 4 + 4 * 6;
        w3 = keycapWidth("HOLD") + 4 + 2 * 6;
        int total = w1 + w2 + w3 + gap * 2;
        int x = (tftWidth - total) / 2;
        x += drawKeycap(x, y, "M5", "next", C_GREEN) + gap;
        x += drawKeycap(x, y, "SIDE", "prev", C_CYAN) + gap;
        drawKeycap(x, y, "HOLD", "ok", C_MAGENTA);
    } else {
        w1 = keycapWidth("M5") + 4 + 4 * 6;
        w2 = keycapWidth("SIDE") + 4 + 4 * 6;
        int total = w1 + w2 + 9;
        int x = (tftWidth - total) / 2;
        x += drawKeycap(x, y, "M5", "menu", C_GREEN) + 9;
        drawKeycap(x, y, "SIDE", "back", C_CYAN);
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
// Scene painting
// ---------------------------------------------------------------------------
void paintStatic() {
    tft.fillScreen(C_BG);
    drawWallRect(0, STAGE_TOP, tftWidth, FOOT_Y - STAGE_TOP);
    drawWindowStatic();
    drawDeskStatic();
    drawLaptopStatic();
    drawFooter();
}

void paintFull(uint32_t now) {
    keepSceneClock();
    paintStatic();
    drawHeader(now, nullptr, 0);
    termDrawAll();
    drawCatFrame(0);
    lastCatFrame = 0;
    lastCatDraw = now;
}

// ---------------------------------------------------------------------------
// Behaviour
// ---------------------------------------------------------------------------
void showMessage(const char *msg, uint32_t now, uint32_t ms) {
    headerMsg = msg;
    headerMsgUntil = now + ms;
    drawHeader(now, msg, headerMsgUntil);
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
    const uint32_t startMs = millis();
    lastKey = startMs;
    lastChar = startMs;
    lastFrame = 0;
    railOpen = false;
    railSel = 0;
    headerMsg = nullptr;

    paintFull(startMs);

    Rect winRect = {WIN_X + 1, WIN_Y + 1, WIN_W - 2, WIN_H - 2};
    uint32_t frameNo = 0;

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
                openRail(now);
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
                }
                paintFull(now);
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

        const uint32_t frameMs = 80;
        if (now - lastFrame < frameMs) {
            delay(4);
            continue;
        }
        lastFrame = now;
        frameNo++;

        termTick(now);

        bool blink = (now % 4600) < 110;
        int8_t catFrame = (blink ? 2 : 0) + (pawDown ? 0 : 1);
        if (catFrame != lastCatFrame || now - lastCatDraw >= 120) {
            drawCatFrame((uint8_t)catFrame);
            lastCatFrame = catFrame;
            lastCatDraw = now;
        }
        if (frameNo % 4 == 0) {
            tft.fillRect(winRect.x, winRect.y, winRect.w, winRect.h, C_WINDOW);
            drawWindowInner(now);
            tft.fillRect(WIN_X + WIN_W / 2 - 1, WIN_Y + 1, 2, WIN_H - 2, C_DESK2);
            tft.fillRect(WIN_X + 1, WIN_Y + WIN_H / 2 - 1, WIN_W - 2, 2, C_DESK2);
        }

        if (now - cursorBlink > 500) {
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
