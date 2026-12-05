#include "deepkit_ui.h"

#include "deepkit_boot_logo.h"
#include "display.h"
#include "mykeyboard.h"

#include <M5Unified.h>
#include <esp_attr.h>
#include <math.h>

// Survives deep sleep: Nyx remembers how many yarn balls she caught.
RTC_DATA_ATTR static uint16_t nyxScore = 0;

namespace {

uint16_t priC, secC, bgC;

// ---------------------------------------------------------------------------
// Nyx palette (RGB565). Everything is drawn from primitives so the scene needs
// no sprites or image assets: a few hundred bytes of flash instead of the old
// 18-frame cat bitmap.
// ---------------------------------------------------------------------------
constexpr uint16_t NYX_BG0 = 0x0823;    // deep night sky
constexpr uint16_t NYX_BG1 = 0x1087;    // sky band
constexpr uint16_t NYX_BG2 = 0x20CA;    // horizon
constexpr uint16_t NYX_FLOOR = 0x290C;  // moonlit floor
constexpr uint16_t NYX_FLOOR_EDGE = 0x49D2;
constexpr uint16_t NYX_FUR = 0xBD3A;
constexpr uint16_t NYX_FUR_MID = 0x8BD5;
constexpr uint16_t NYX_FUR_LIGHT = 0xDE7D;
constexpr uint16_t NYX_CREAM = 0xFF9B;
constexpr uint16_t NYX_PINK = 0xF4F6;
constexpr uint16_t NYX_EYE = 0x57F5;
constexpr uint16_t NYX_GOLD = 0xFE49;
constexpr uint16_t NYX_SHADOW = 0x1886;
constexpr uint16_t NYX_BUBBLE = 0xFFBC;
constexpr uint16_t NYX_INK = 0x1085;
constexpr uint16_t NYX_STAR = 0xFFFF;
constexpr uint16_t NYX_MOON = 0xFFF0;

constexpr int STAGE_TOP = 20;  // status strip above the scene
constexpr int FLOOR_Y = 108;   // where the cat's paws land
constexpr int BODY_Y = 94;     // body centre in the idle pose
constexpr int FOOT_Y = 122;    // footer strip

constexpr int N_STARS = 34;
int16_t starX[N_STARS];
int16_t starY[N_STARS];

enum NyxState : uint8_t { NYX_IDLE, NYX_PLAY, NYX_SLEEP, NYX_GROOM, NYX_HISS };
enum EyeMode : uint8_t { EYES_OPEN, EYES_CLOSED, EYES_HAPPY, EYES_SLIT };

struct Rect {
    int16_t x, y, w, h;
};

Rect unite(const Rect &a, const Rect &b) {
    if (a.w <= 0) return b;
    if (b.w <= 0) return a;
    int x0 = min((int)a.x, (int)b.x);
    int y0 = min((int)a.y, (int)b.y);
    int x1 = max((int)a.x + a.w, (int)b.x + b.w);
    int y1 = max((int)a.y + a.h, (int)b.y + b.h);
    return {(int16_t)x0, (int16_t)y0, (int16_t)(x1 - x0), (int16_t)(y1 - y0)};
}

uint16_t bandColor(int y) {
    if (y < 54) return NYX_BG0;
    if (y < 82) return NYX_BG1;
    if (y < FLOOR_Y) return NYX_BG2;
    return NYX_FLOOR;
}

// ---------------------------------------------------------------------------
// Scene state
// ---------------------------------------------------------------------------
NyxState state = NYX_IDLE;
uint32_t stateSince = 0;
uint32_t idleSince = 0;

float catX = 80.0f;

bool ballAlive = false;
float ballX = 160.0f, ballY = 80.0f;
float ballVX = 1.8f, ballVY = -3.6f;

const char *bubbleText = nullptr;
uint32_t bubbleUntil = 0;

uint16_t drawnScore = 0xFFFF;

void palette() {
    priC = bruceConfig.priColor;
    secC = bruceConfig.secColor;
    bgC = bruceConfig.bgColor;
}

void seedStars() {
    for (int i = 0; i < N_STARS; i++) {
        starX[i] = (int16_t)random(3, tftWidth - 3);
        starY[i] = (int16_t)random(STAGE_TOP + 3, 78);
    }
}

void speech(const char *txt, uint32_t ms, uint32_t now) {
    bubbleText = txt;
    bubbleUntil = now + ms;
}

// ---------------------------------------------------------------------------
// Backdrop: banded night sky, deterministic stars, moon and a lit floor edge.
// Only the dirty rectangle is cleared and repainted, so the per-frame cost stays
// around one cat-sized fill instead of a full 240x135 repaint.
// ---------------------------------------------------------------------------
void drawBackdrop(const Rect &r) {
    int x0 = max(0, (int)r.x);
    int y0 = max(STAGE_TOP, (int)r.y);
    int x1 = min((int)tftWidth - 1, (int)r.x + r.w - 1);
    int y1 = min(FOOT_Y - 1, (int)r.y + r.h - 1);
    if (x1 < x0 || y1 < y0) return;

    int y = y0;
    while (y <= y1) {
        uint16_t c = bandColor(y);
        int end = y;
        while (end + 1 <= y1 && bandColor(end + 1) == c) end++;
        tft.fillRect(x0, y, x1 - x0 + 1, end - y + 1, c);
        y = end + 1;
    }

    for (int i = 0; i < N_STARS; i++) {
        if (starX[i] >= x0 && starX[i] <= x1 && starY[i] >= y0 && starY[i] <= y1)
            tft.drawPixel(starX[i], starY[i], (i % 5 == 0) ? NYX_FUR_LIGHT : ((i % 3 == 0) ? NYX_FUR_MID : NYX_STAR));
    }

    const int mx = 214, my = 32;
    if (mx + 11 >= x0 && mx - 11 <= x1 && my + 11 >= y0 && my - 11 <= y1) {
        tft.fillCircle(mx, my, 9, NYX_MOON);
        tft.fillCircle(mx + 4, my - 2, 8, bandColor(my));
    }

    if (FLOOR_Y >= y0 && FLOOR_Y <= y1) tft.fillRect(x0, FLOOR_Y, x1 - x0 + 1, 1, NYX_FLOOR_EDGE);
}

// ---------------------------------------------------------------------------
// Cat body parts
// ---------------------------------------------------------------------------
void drawTail(int x, int y, int dir, int sway, uint16_t col) {
    for (int i = 0; i < 5; i++) {
        int px = x + dir * i * 4;
        int py = y - (i * i) / 2 + (sway * i) / 4;
        int rad = 4 - i / 2;
        tft.fillEllipse(px, py, rad + 1, rad, (i >= 3) ? NYX_FUR_LIGHT : col);
    }
}

void drawHead(int hx, int hy, EyeMode eyes, bool openMouth = false, bool tongue = false) {
    // Ears sit behind the skull so their bases disappear into the fur.
    tft.fillTriangle(hx - 11, hy - 5, hx - 9, hy - 18, hx - 2, hy - 8, NYX_FUR);
    tft.fillTriangle(hx + 11, hy - 5, hx + 9, hy - 18, hx + 2, hy - 8, NYX_FUR);
    tft.fillTriangle(hx - 9, hy - 7, hx - 8, hy - 15, hx - 4, hy - 8, NYX_PINK);
    tft.fillTriangle(hx + 9, hy - 7, hx + 8, hy - 15, hx + 4, hy - 8, NYX_PINK);

    tft.fillCircle(hx, hy, 12, NYX_FUR);
    tft.fillEllipse(hx - 4, hy - 5, 6, 4, NYX_FUR_LIGHT);  // 2.5D top light
    tft.fillEllipse(hx, hy + 8, 8, 3, NYX_FUR_MID);        // chin shade

    tft.fillEllipse(hx - 3, hy + 4, 5, 4, NYX_CREAM);
    tft.fillEllipse(hx + 5, hy + 4, 5, 4, NYX_CREAM);

    tft.fillTriangle(hx, hy + 2, hx + 4, hy + 2, hx + 2, hy + 4, NYX_PINK);

    switch (eyes) {
        case EYES_OPEN:
            tft.fillEllipse(hx - 4, hy - 1, 2, 3, NYX_EYE);
            tft.fillEllipse(hx + 4, hy - 1, 2, 3, NYX_EYE);
            tft.drawLine(hx - 4, hy - 3, hx - 4, hy + 1, NYX_INK);
            tft.drawLine(hx + 4, hy - 3, hx + 4, hy + 1, NYX_INK);
            tft.drawPixel(hx - 5, hy - 2, NYX_MOON);
            tft.drawPixel(hx + 3, hy - 2, NYX_MOON);
            break;
        case EYES_CLOSED:
            tft.drawLine(hx - 7, hy - 1, hx - 2, hy - 1, NYX_INK);
            tft.drawLine(hx + 2, hy - 1, hx + 7, hy - 1, NYX_INK);
            break;
        case EYES_HAPPY:
            tft.drawLine(hx - 7, hy, hx - 4, hy - 3, NYX_INK);
            tft.drawLine(hx - 4, hy - 3, hx - 1, hy, NYX_INK);
            tft.drawLine(hx + 1, hy, hx + 4, hy - 3, NYX_INK);
            tft.drawLine(hx + 4, hy - 3, hx + 7, hy, NYX_INK);
            break;
        case EYES_SLIT:
            tft.fillRect(hx - 7, hy - 1, 5, 1, NYX_EYE);
            tft.fillRect(hx + 2, hy - 1, 5, 1, NYX_EYE);
            tft.drawLine(hx - 7, hy, hx - 3, hy, NYX_INK);
            tft.drawLine(hx + 3, hy, hx + 7, hy, NYX_INK);
            break;
    }

    if (openMouth) {
        tft.fillEllipse(hx + 2, hy + 7, 4, 3, 0x0861);
        tft.fillTriangle(hx - 1, hy + 5, hx + 1, hy + 5, hx, hy + 8, NYX_MOON);
        tft.fillTriangle(hx + 3, hy + 5, hx + 5, hy + 5, hx + 4, hy + 8, NYX_MOON);
    } else if (tongue) {
        tft.fillEllipse(hx + 2, hy + 8, 3, 3, NYX_PINK);
        tft.drawPixel(hx + 2, hy + 7, 0xD2AA);
    } else {
        tft.drawLine(hx + 2, hy + 5, hx + 2, hy + 6, NYX_INK);
        tft.drawLine(hx + 2, hy + 6, hx - 1, hy + 7, NYX_INK);
        tft.drawLine(hx + 2, hy + 6, hx + 5, hy + 7, NYX_INK);
    }

    tft.drawLine(hx - 4, hy + 4, hx - 15, hy + 2, NYX_FUR_LIGHT);
    tft.drawLine(hx - 4, hy + 5, hx - 16, hy + 6, NYX_FUR_LIGHT);
    tft.drawLine(hx + 8, hy + 4, hx + 19, hy + 2, NYX_FUR_LIGHT);
    tft.drawLine(hx + 8, hy + 5, hx + 20, hy + 6, NYX_FUR_LIGHT);
}

void drawNyxIdle(uint32_t now) {
    int breath = (int)(sinf((float)now * 0.0021f) * 1.5f);
    int sway = (int)(sinf((float)now * 0.0014f) * 5.0f);
    int cx = (int)catX;
    int by = BODY_Y + breath / 2;

    tft.fillEllipse(cx, FLOOR_Y + 1, 23, 3, NYX_SHADOW);
    drawTail(cx - 16, BODY_Y + 3, -1, sway, NYX_FUR);

    tft.fillEllipse(cx - 9, FLOOR_Y - 3, 7, 4, NYX_FUR_MID);
    tft.fillEllipse(cx + 9, FLOOR_Y - 3, 7, 4, NYX_FUR_MID);

    tft.fillEllipse(cx, by, 20, 12 + breath, NYX_FUR);
    tft.fillEllipse(cx - 6, by - 4, 10, 5, NYX_FUR_LIGHT);
    tft.fillEllipse(cx + 2, by + 7, 14, 4, NYX_FUR_MID);

    bool blink = (now % 4200) < 130;
    drawHead(cx + 15, by - 13, blink ? EYES_CLOSED : EYES_OPEN);
}

void drawNyxPlay(uint32_t now) {
    int cx = (int)catX;
    int hop = (int)(fabsf(sinf((float)now * 0.012f)) * 5.0f);
    int by = BODY_Y - hop;

    tft.fillEllipse(cx, FLOOR_Y + 1, 20, 3, NYX_SHADOW);

    // tail streams out behind while running
    int sway = (int)(sinf((float)now * 0.02f) * 4.0f);
    drawTail(cx - 17, by, -1, sway - 4, NYX_FUR);

    // four legs in a run cycle
    int phase = (int)(now / 90) & 1;
    int frontX = cx + 12, backX = cx - 12;
    if (phase) {
        tft.fillEllipse(frontX, FLOOR_Y - 4, 5, 4, NYX_FUR_MID);
        tft.fillEllipse(frontX + 6, FLOOR_Y - 9, 4, 6, NYX_FUR);
        tft.fillEllipse(backX, FLOOR_Y - 4, 5, 4, NYX_FUR_MID);
        tft.fillEllipse(backX + 6, FLOOR_Y - 9, 4, 6, NYX_FUR);
    } else {
        tft.fillEllipse(frontX + 5, FLOOR_Y - 9, 4, 6, NYX_FUR_MID);
        tft.fillEllipse(frontX - 3, FLOOR_Y - 4, 5, 4, NYX_FUR);
        tft.fillEllipse(backX + 5, FLOOR_Y - 9, 4, 6, NYX_FUR_MID);
        tft.fillEllipse(backX - 3, FLOOR_Y - 4, 5, 4, NYX_FUR);
    }

    tft.fillEllipse(cx, by, 21, 11, NYX_FUR);
    tft.fillEllipse(cx - 5, by - 4, 10, 4, NYX_FUR_LIGHT);
    tft.fillEllipse(cx + 2, by + 7, 14, 4, NYX_FUR_MID);

    drawHead(cx + 18, by - 10, EYES_OPEN);

    // speed lines
    for (int i = 0; i < 3; i++) {
        int yy = by - 6 + i * 6;
        tft.drawLine(cx - 30 - i * 3, yy, cx - 22 - i * 3, yy, NYX_FUR_MID);
    }
}

void drawNyxSleep(uint32_t now) {
    int cx = (int)catX + 2;
    int breath = (int)(sinf((float)now * 0.0013f) * 1.5f);

    tft.fillEllipse(cx, FLOOR_Y + 1, 26, 3, NYX_SHADOW);

    // curled body
    tft.fillEllipse(cx + 3, FLOOR_Y - 10, 21, 11 + breath, NYX_FUR);
    tft.fillEllipse(cx, FLOOR_Y - 15, 12, 5, NYX_FUR_LIGHT);
    tft.fillEllipse(cx + 4, FLOOR_Y - 3, 16, 4, NYX_FUR_MID);

    // tail wrapped around the front
    tft.fillEllipse(cx + 20, FLOOR_Y - 7, 6, 5, NYX_FUR_MID);
    tft.fillEllipse(cx + 10, FLOOR_Y - 4, 6, 4, NYX_FUR);
    tft.fillEllipse(cx - 1, FLOOR_Y - 3, 5, 4, NYX_FUR_LIGHT);

    // head tucked into the curl
    int hx = cx - 14, hy = FLOOR_Y - 14;
    tft.fillTriangle(hx - 9, hy - 4, hx - 8, hy - 15, hx - 1, hy - 7, NYX_FUR);
    tft.fillTriangle(hx + 8, hy - 4, hx + 7, hy - 14, hx + 1, hy - 7, NYX_FUR);
    tft.fillTriangle(hx - 7, hy - 6, hx - 7, hy - 12, hx - 3, hy - 7, NYX_PINK);
    tft.fillCircle(hx, hy, 10, NYX_FUR);
    tft.fillEllipse(hx - 3, hy - 4, 5, 3, NYX_FUR_LIGHT);
    tft.fillEllipse(hx - 2, hy + 3, 4, 3, NYX_CREAM);
    tft.fillEllipse(hx + 4, hy + 3, 4, 3, NYX_CREAM);
    tft.fillTriangle(hx + 1, hy + 2, hx + 4, hy + 2, hx + 2, hy + 4, NYX_PINK);
    tft.drawLine(hx - 6, hy - 1, hx - 2, hy - 1, NYX_INK);
    tft.drawLine(hx + 2, hy - 1, hx + 6, hy - 1, NYX_INK);
    tft.drawLine(hx - 3, hy + 4, hx - 11, hy + 3, NYX_FUR_LIGHT);
    tft.drawLine(hx + 6, hy + 4, hx + 14, hy + 3, NYX_FUR_LIGHT);

    // Zzz. setTextColor() with one argument uses the glyph colour as its own
    // background, which paints a solid block, so pass the sky colour per size.
    tft.setTextSize(1);
    tft.setTextColor(NYX_GOLD, bandColor(FLOOR_Y - 36));
    tft.drawString("z", cx + 14, FLOOR_Y - 36, 1);
    tft.setTextSize(2);
    tft.setTextColor(NYX_GOLD, bandColor(FLOOR_Y - 48));
    tft.drawString("Z", cx + 22, FLOOR_Y - 48, 1);
}

void drawNyxGroom(uint32_t now) {
    int cx = (int)catX;
    int by = BODY_Y + 1;
    int sway = (int)(sinf((float)now * 0.0025f) * 4.0f);

    tft.fillEllipse(cx, FLOOR_Y + 1, 20, 3, NYX_SHADOW);
    drawTail(cx + 14, FLOOR_Y - 6, 1, sway, NYX_FUR_MID);

    // sitting body
    tft.fillEllipse(cx, by + 2, 16, 15, NYX_FUR);
    tft.fillEllipse(cx - 4, by - 2, 8, 8, NYX_FUR_LIGHT);
    tft.fillEllipse(cx + 4, by + 9, 10, 4, NYX_FUR_MID);
    tft.fillEllipse(cx - 10, FLOOR_Y - 3, 6, 4, NYX_FUR_MID);
    tft.fillEllipse(cx + 10, FLOOR_Y - 3, 6, 4, NYX_FUR_MID);

    int hx = cx + 6, hy = by - 15;
    drawHead(hx, hy, EYES_HAPPY, false, true);

    // raised paw being licked
    int lick = (int)(sinf((float)now * 0.011f) * 2.0f);
    tft.fillEllipse(hx + 11, hy + 7 + lick, 5, 7, NYX_FUR);
    tft.fillEllipse(hx + 11, hy + 6 + lick, 3, 4, NYX_FUR_LIGHT);
    tft.fillEllipse(hx + 11, hy + 11 + lick, 2, 2, NYX_PINK);

    // clean-paw sparkles
    for (int i = 0; i < 3; i++) {
        int sx = hx + 16 + i * 4;
        int sy = hy + 2 - i * 5 + (int)(sinf((float)now * 0.006f + i) * 2.0f);
        tft.drawPixel(sx, sy, NYX_GOLD);
        tft.drawPixel(sx + 1, sy, NYX_MOON);
        tft.drawPixel(sx, sy + 1, NYX_MOON);
    }
}

// The hiss is drawn as a spray of dots, the way the user asked for it.
void drawNyxHiss(uint32_t now) {
    int cx = (int)catX;
    int by = BODY_Y - 2;

    tft.fillEllipse(cx, FLOOR_Y + 1, 24, 3, NYX_SHADOW);

    // puffed-up tail, bristling upward
    for (int i = 0; i < 5; i++) {
        int px = cx - 18 - i * 2;
        int py = by - 2 - i * 7;
        tft.fillEllipse(px, py, 6 - i / 3, 5 - i / 3, (i >= 3) ? NYX_FUR_LIGHT : NYX_FUR);
    }

    // arched back: body plus a raised spine of fur spikes
    tft.fillEllipse(cx, by + 2, 22, 13, NYX_FUR);
    for (int i = 0; i < 5; i++) {
        int bx = cx - 14 + i * 7;
        int spike = 4 + (i % 2) * 2;
        tft.fillTriangle(bx - 3, by - 10, bx + 3, by - 10, bx, by - 10 - spike, NYX_FUR_LIGHT);
    }
    tft.fillEllipse(cx - 6, by - 1, 11, 5, NYX_FUR_LIGHT);
    tft.fillEllipse(cx + 2, by + 9, 15, 4, NYX_FUR_MID);

    // stiff legs
    tft.fillEllipse(cx - 13, FLOOR_Y - 5, 5, 6, NYX_FUR_MID);
    tft.fillEllipse(cx + 11, FLOOR_Y - 5, 5, 6, NYX_FUR_MID);

    int hx = cx + 18, hy = by - 10;
    drawHead(hx, hy, EYES_SLIT, true);

    // dot spray: deterministic offsets, drifting outward each frame
    static const int8_t dx[14] = {8, 11, 10, 14, 13, 17, 12, 16, 20, 15, 19, 23, 22, 26};
    static const int8_t dy[14] = {-2, -6, 2, -1, 5, -4, 8, 3, -7, 10, 6, -2, 4, -5};
    int drift = (int)((now / 110) % 3);
    for (int i = 0; i < 14; i++) {
        int px = hx + 16 + dx[i] + drift;
        int py = hy + dy[i] - drift;
        uint16_t c = (i % 3 == 0) ? NYX_MOON : ((i % 2 == 0) ? NYX_FUR_LIGHT : NYX_PINK);
        tft.fillRect(px, py, 2, 2, c);
    }
}

void drawCat(uint32_t now) {
    switch (state) {
        case NYX_PLAY: drawNyxPlay(now); break;
        case NYX_SLEEP: drawNyxSleep(now); break;
        case NYX_GROOM: drawNyxGroom(now); break;
        case NYX_HISS: drawNyxHiss(now); break;
        default: drawNyxIdle(now); break;
    }
}

void drawBall() {
    if (!ballAlive) return;
    int x = (int)ballX, y = (int)ballY;
    tft.fillEllipse(x, y, 9, 9, 0x18E5);  // glow
    tft.fillCircle(x, y, 6, NYX_FUR_MID);
    tft.fillCircle(x, y, 5, NYX_GOLD);
    tft.drawLine(x - 3, y - 2, x + 2, y + 3, 0xC2A0);
    tft.drawLine(x - 1, y - 4, x + 3, y + 1, 0xC2A0);
    tft.fillCircle(x - 2, y - 2, 1, NYX_MOON);
}

// Bounds of everything the current pose paints, whiskers and effect dots
// included. The hiss spray is the widest (cx+64) and its tail the tallest, so
// each state gets its own box instead of one optimistic shared rectangle.
Rect catBounds() {
    int cx = (int)catX;
    switch (state) {
        case NYX_HISS: return {(int16_t)(cx - 40), 54, 112, 60};
        case NYX_PLAY: return {(int16_t)(cx - 42), 54, 100, 60};
        case NYX_SLEEP: return {(int16_t)(cx - 36), 54, 92, 60};
        default: return {(int16_t)(cx - 40), 56, 90, 58};
    }
}

Rect ballBounds() {
    if (!ballAlive) return {0, 0, 0, 0};
    return {(int16_t)((int)ballX - 11), (int16_t)((int)ballY - 11), 22, 22};
}

int bubbleX = 0, bubbleY = 0, bubbleW = 0;

void layoutBubble() {
    int n = bubbleText ? (int)strlen(bubbleText) : 0;
    bubbleW = n * 6 + 14;
    if (bubbleW > tftWidth - 10) bubbleW = tftWidth - 10;
    bubbleX = (int)catX + 15 - bubbleW / 2;
    if (bubbleX < 5) bubbleX = 5;
    if (bubbleX + bubbleW > tftWidth - 5) bubbleX = tftWidth - 5 - bubbleW;
    bubbleY = 23;
}

void drawBubble() {
    if (!bubbleText) return;
    tft.fillRoundRect(bubbleX, bubbleY, bubbleW, 18, 6, NYX_BUBBLE);
    tft.drawRoundRect(bubbleX, bubbleY, bubbleW, 18, 6, NYX_INK);
    tft.fillTriangle(
        bubbleX + bubbleW / 2 - 4,
        bubbleY + 17,
        bubbleX + bubbleW / 2 + 4,
        bubbleY + 17,
        bubbleX + bubbleW / 2 - 1,
        bubbleY + 24,
        NYX_BUBBLE
    );
    tft.drawLine(bubbleX + bubbleW / 2 - 4, bubbleY + 18, bubbleX + bubbleW / 2 - 1, bubbleY + 24, NYX_INK);
    tft.drawLine(bubbleX + bubbleW / 2 + 4, bubbleY + 18, bubbleX + bubbleW / 2 - 1, bubbleY + 24, NYX_INK);
    tft.setTextSize(1);
    tft.setTextColor(NYX_INK, NYX_BUBBLE);
    tft.drawCentreString(bubbleText, bubbleX + bubbleW / 2, bubbleY + 5, 1);
}

Rect bubbleBounds() {
    if (!bubbleText) return {0, 0, 0, 0};
    return {(int16_t)(bubbleX - 2), (int16_t)(bubbleY - 2), (int16_t)(bubbleW + 4), 30};
}

// ---------------------------------------------------------------------------
// Chrome: title strip, score and the footer key hints.
// ---------------------------------------------------------------------------
void drawChrome(bool scoreOnly = false) {
    if (!scoreOnly) {
        tft.fillRect(0, 0, tftWidth, STAGE_TOP, NYX_BG0);
        tft.setTextSize(2);
        tft.setTextColor(NYX_FUR_LIGHT, NYX_BG0);
        tft.drawString("NYX", 8, 1, 1);

        tft.setTextSize(1);
        tft.setTextColor(NYX_FUR_MID, NYX_BG0);
        tft.drawString("the yarn cat", 48, 6, 1);

        tft.fillRect(0, FOOT_Y, tftWidth, tftHeight - FOOT_Y, NYX_BG0);
        tft.setTextColor(NYX_FUR_MID, NYX_BG0);
        tft.drawCentreString("M5 play   Side mood   hold: menu", tftWidth / 2, FOOT_Y + 3, 1);
    }

    int sx = tftWidth - 58;
    tft.fillRect(sx, 2, 56, 16, NYX_BG0);
    tft.fillCircle(sx + 6, 9, 5, NYX_GOLD);
    tft.drawLine(sx + 3, 7, sx + 8, 10, 0xC2A0);
    tft.setTextSize(2);
    tft.setTextColor(NYX_GOLD, NYX_BG0);
    char buf[6];
    snprintf(buf, sizeof(buf), "%u", (unsigned)nyxScore);
    tft.drawString(buf, sx + 16, 1, 1);
    drawnScore = nyxScore;
}

// ---------------------------------------------------------------------------
// Behaviour
// ---------------------------------------------------------------------------
void enterState(NyxState s, uint32_t now) {
    state = s;
    stateSince = now;
    idleSince = now;
    // Only a chase owns the yarn; leaving PLAY for any other mood must stop the
    // ball simulation, or it keeps bouncing (and expanding the dirty rect)
    // beside a sleeping cat.
    ballAlive = (s == NYX_PLAY);
    // A chase leaves the cat at the right edge; every other pose draws further
    // right than PLAY, so bring her back or the tail is clipped for a moment.
    if (s != NYX_PLAY && catX > 168.0f) catX = 168.0f;
    switch (s) {
        case NYX_PLAY:
            ballAlive = true;
            ballX = catX + 42;
            if (ballX > tftWidth - 20) ballX = catX - 42;
            ballY = 78;
            ballVX = (ballX > catX) ? 1.6f : -1.6f;
            ballVY = -4.2f;
            speech(random(2) ? "Mine!" : "Yarn!", 1600, now);
            break;
        case NYX_SLEEP: speech("zzz...", 2000, now); break;
        case NYX_GROOM: speech("Clean paw.", 2000, now); break;
        case NYX_HISS:
            // The spray starts at the muzzle, further right than the idle pose.
            if (catX > 150.0f) catX = 150.0f;
            speech("HSSS!", 2000, now);
            break;
        default: speech(random(2) ? "Mrrp?" : "Funny, right?", 2000, now); break;
    }
}

void nextMood(uint32_t now) {
    switch (state) {
        case NYX_IDLE: enterState(NYX_HISS, now); break;
        case NYX_HISS: enterState(NYX_GROOM, now); break;
        case NYX_GROOM: enterState(NYX_SLEEP, now); break;
        case NYX_SLEEP: enterState(NYX_PLAY, now); break;
        default: enterState(NYX_IDLE, now); break;
    }
}

void updateCat(uint32_t now) {
    if (state == NYX_PLAY) {
        // The play pose reaches 58 px right of catX, so 182 is the last column
        // where the back and tail still fit on the 240 px panel.
        float target = ballX - 16;
        if (target < 44) target = 44;
        if (target > 182) target = 182;
        catX += (target - catX) * 0.16f;
        if (catX < 40) catX = 40;
        if (catX > 182) catX = 182;
    } else {
        catX += (80.0f - catX) * 0.08f;
    }
}

void updateBall(uint32_t now) {
    if (!ballAlive) return;
    ballVY += 0.32f;
    ballX += ballVX;
    ballY += ballVY;

    if (ballY > FLOOR_Y - 6) {
        ballY = FLOOR_Y - 6;
        ballVY = -ballVY * 0.62f;
        ballVX *= 0.86f;
        if (fabsf(ballVY) < 0.9f) ballVY = -3.0f;
    }
    if (ballX < 14) {
        ballX = 14;
        ballVX = fabsf(ballVX);
    }
    if (ballX > tftWidth - 14) {
        ballX = tftWidth - 14;
        ballVX = -fabsf(ballVX);
    }

    if (state == NYX_PLAY && fabsf(ballX - (catX + 15)) < 18 && ballY > FLOOR_Y - 22) {
        nyxScore = (nyxScore >= 9) ? 0 : nyxScore + 1;
        drawChrome(true);
        speech(nyxScore == 0 ? "New round!" : (nyxScore == 9 ? "I win!" : "Got it!"), 1200, now);
        if (nyxScore == 9) {
            ballAlive = false;
            enterState(NYX_IDLE, now);
            speech("I win!", 1800, now);  // enterState() sets its own line
            return;
        }
        ballX = catX + ((random(2)) ? 38 : -38);
        if (ballX < 20) ballX = 20;
        if (ballX > tftWidth - 20) ballX = tftWidth - 20;
        ballY = 76;
        ballVX = (ballX > catX) ? 1.8f : -1.8f;
        ballVY = -4.4f;
    }
}

void autoBehaviour(uint32_t now) {
    uint32_t inState = now - stateSince;
    switch (state) {
        case NYX_IDLE:
            if (inState > 9000 + (uint32_t)random(4000)) {
                enterState(random(10) < 6 ? NYX_SLEEP : NYX_GROOM, now);
            }
            break;
        case NYX_SLEEP:
            if (inState > 14000) enterState(NYX_IDLE, now);
            break;
        case NYX_GROOM:
            if (inState > 4500) enterState(NYX_IDLE, now);
            break;
        case NYX_HISS:
            if (inState > 2600) enterState(NYX_IDLE, now);
            break;
        case NYX_PLAY:
            if (inState > 9000) {
                ballAlive = false;
                enterState(NYX_IDLE, now);
            }
            break;
    }
}

void nyxHome() {
    // The scene is laid out for the landscape panel. If the user picked a
    // portrait rotation in Flip Screen, draw at the paired landscape rotation
    // and restore the choice (and the layout globals) before returning.
    // Mask the saved value: a hand-edited config could hold a rotation outside 0..3.
    const int savedRot = bruceConfigPins.rotation & 3;
    const int savedW = tftWidth;
    const int savedH = tftHeight;
    const bool portrait = (savedRot & 1) == 0;
    if (portrait) {
        const int land = savedRot ^ 3;  // 0 -> 3, 2 -> 1
        tft.setRotation(land);
        tft.setRotation(land);  // the S3 sometimes drops the first SPI command
        tftWidth = tft.width();
        tftHeight = tft.height();
    }
    palette();
    uint32_t prevCpu = getCpuFrequencyMhz();
    if (prevCpu > 80) setCpuFrequencyMhz(80);

    seedStars();
    tft.fillScreen(NYX_BG0);
    drawChrome(false);

    state = NYX_IDLE;
    stateSince = millis();
    idleSince = stateSince;
    catX = 80.0f;
    ballAlive = false;
    bubbleText = nullptr;
    bubbleUntil = 0;
    // First-run hint: the category menu opens by holding either button.
    speech("Hi! Hold M5 = menu", 3200, stateSince);

    Rect prev = {0, 0, 0, 0};
    uint32_t lastFrame = 0;
    bool first = true;

    while (true) {
        bool dirty = false;
        uint32_t now = millis();

        if (check(NextPress)) {
            idleSince = now;
            enterState(NYX_PLAY, now);
            dirty = true;
        } else if (check(PrevPress)) {
            idleSince = now;
            nextMood(now);
            dirty = true;
        }
        if (check(SelPress) || check(EscPress)) break;
        if (check(AnyKeyPress)) idleSince = now;

        if (bruceConfig.sleepTimeout > 0 &&
            (now - idleSince) >= (uint32_t)bruceConfig.sleepTimeout * 1000UL && !isCharging()) {
            // Same idle policy as the menus: the cat curls up and the device sleeps.
            goToDeepSleep();
            break;
        }

        if (now - lastFrame < 33 && !dirty) {
            delay(4);
            continue;
        }
        lastFrame = now;

        autoBehaviour(now);
        updateCat(now);
        updateBall(now);
        if (bubbleText && (int32_t)(now - bubbleUntil) >= 0) bubbleText = nullptr;
        layoutBubble();

        Rect cur = unite(catBounds(), ballBounds());
        cur = unite(cur, bubbleBounds());
        Rect area = first ? Rect{0, STAGE_TOP, (int16_t)tftWidth, (int16_t)(FOOT_Y - STAGE_TOP)}
                          : unite(prev, cur);
        first = false;

        drawBackdrop(area);
        drawBall();
        drawCat(now);
        drawBubble();
        prev = cur;

        if (drawnScore != nyxScore) drawChrome(true);
    }

    if (prevCpu > 80) setCpuFrequencyMhz(prevCpu);
    ballAlive = false;
    bubbleText = nullptr;
    tft.fillScreen(bruceConfig.bgColor);
    if (portrait) {
        tft.setRotation(savedRot);
        tft.setRotation(savedRot);
        tftWidth = savedW;
        tftHeight = savedH;
    }
}

}  // namespace

// ---------------------------------------------------------------------------
// Public entry points
// ---------------------------------------------------------------------------
void deepkitBootScreen() {
    palette();
    // The supplied boot logo is portrait; the StickS3 panel is 135x240 in
    // rotation 0. Draw it on the portrait pair of the configured rotation, then
    // restore that rotation: begin_tft() ran before this screen, and nothing
    // after it sets the rotation again (the menus inherit whatever we leave).
    const int rot = bruceConfigPins.rotation & 3;  // a hand-edited config could hold 4..255
    const int splashRot = (rot & 1) ? (rot ^ 3) : rot;  // 3 -> 0, 1 -> 2
    tft.setRotation(splashRot);
    tft.setRotation(splashRot);  // the S3 sometimes drops the first SPI command
    tft.fillScreen(TFT_BLACK);
    // The logo is 8-bit indexed (24 KB instead of 49 KB). tft_logger has no
    // palette overload, so expand one row at a time into a small buffer.
    static uint16_t row[BOOT_LOGO_W];
    for (int y = 0; y < BOOT_LOGO_H; y++) {
        const uint8_t *src = &BOOT_LOGO[y * BOOT_LOGO_W];
        for (int x = 0; x < BOOT_LOGO_W; x++) row[x] = BOOT_LOGO_PAL[src[x]];
        tft.pushImage(0, BOOT_LOGO_Y + y, BOOT_LOGO_W, 1, row);
    }
    unsigned long t0 = millis();
    while (millis() - t0 < 3000) {
        if (check(AnyKeyPress)) break;
        delay(30);
    }
    tft.setRotation(rot);
    tft.setRotation(rot);
    tft.fillScreen(bgC);
}

// Boot home screen and the Nyx menu tile both open the same cat scene.
void deepkitHomeScreen() { nyxHome(); }
void deepkitCatMenu() { nyxHome(); }

void deepSleepInfo() {
    palette();
    tft.fillScreen(bgC);
    tft.setTextColor(secC, bgC);
    tft.setTextSize(1);  // Font2 at 1x is 16 px: a title that still leaves room
    tft.drawCentreString("Deep Sleep", tftWidth / 2, 18, 2);
    tft.setTextColor(priC, bgC);
    char timeoutLine[40];
    if (bruceConfig.sleepTimeout > 0)
        snprintf(timeoutLine, sizeof(timeoutLine), "%d s idle -> deep sleep", bruceConfig.sleepTimeout);
    else
        snprintf(timeoutLine, sizeof(timeoutLine), "idle sleep is off");
    // The 16 px title ends at y=34, so the body starts at 48.
    tft.drawCentreString(timeoutLine, tftWidth / 2, 48, 1);
    tft.drawCentreString("CPU, WiFi and Bluetooth off", tftWidth / 2, 62, 1);
    tft.drawCentreString("Nyx keeps her yarn score", tftWidth / 2, 76, 1);
    tft.drawCentreString("wake: M5 or Side", tftWidth / 2, 90, 1);
    tft.setTextColor(secC, bgC);
    tft.drawCentreString("any key sleeps now", tftWidth / 2, 110, 1);
    unsigned long t0 = millis();
    while (millis() - t0 < 2500) {
        if (check(AnyKeyPress)) break;
        delay(20);
    }
    goToDeepSleep();
}
