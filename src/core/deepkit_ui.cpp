#include "core/deepkit_ui.h"
#include "core/deepkit_cat_assets.h"
#include "core/display.h"

#include <cmath>

namespace {

uint16_t bgC, priC, secC, dimC, whiteC;

uint16_t rgb565(uint8_t r, uint8_t g, uint8_t b) {
    return (uint16_t)(((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3));
}

void palette() {
    bgC = bruceConfig.bgColor;
    priC = bruceConfig.priColor;
    secC = bruceConfig.secColor;
    dimC = rgb565(8, 48, 72);
    whiteC = rgb565(255, 255, 255);
}

void floorLine() { tft.drawFastHLine(0, 104, tftWidth, dimC); }

void ball(int x, int y, int r) {
    tft.fillCircle(x, y, r + 4, rgb565(4, 26, 42));
    tft.fillCircle(x, y, r + 2, dimC);
    tft.fillCircle(x, y, r, secC);
    tft.fillCircle(x, y, r - 2, whiteC);
}

void cat(int x, int y, const unsigned char *bmp, uint16_t color) {
    // Our own run-length decoder: M5GFX's draw_xbitmap walks bits LSB-first
    // and does not reset the run state between rows, so a plain drawXBitmap
    // can drop or mirror runs. The generator packs MSB-first; decode that here.
    const int bytesPerRow = (DEEPKIT_CAT_W + 7) / 8;
    for (int row = 0; row < DEEPKIT_CAT_H; row++) {
        const unsigned char *line = bmp + row * bytesPerRow;
        int col = 0;
        while (col < DEEPKIT_CAT_W) {
            while (col < DEEPKIT_CAT_W && !(line[col >> 3] & (0x80 >> (col & 7)))) col++;
            int start = col;
            while (col < DEEPKIT_CAT_W && (line[col >> 3] & (0x80 >> (col & 7)))) col++;
            if (col > start) tft.drawFastHLine(x + start, y + row, col - start, color);
        }
    }
}

// Button glyphs instead of text: play, sleep, back.
void glyphs() {
    tft.fillTriangle(18, 121, 18, 131, 28, 126, secC);
    tft.fillCircle(120, 126, 6, secC);
    tft.fillCircle(123, 124, 6, bgC);
    tft.fillTriangle(218, 126, 226, 121, 226, 131, secC);
    tft.drawFastHLine(226, 126, 8, secC);
}

void playAnim(int x) {
    unsigned long t0 = millis();
    while (millis() - t0 < 1800) {
        if (check(EscPress)) return;
        unsigned long p = millis() - t0;
        int bx = x + 58 - (int)(40 * fabsf(sinf(p / 180.0f)));
        int by = 84 - (int)(16 * fabsf(sinf(p / 140.0f)));
        const unsigned char *bmp;
        if (bx < x + 30) bmp = CAT_PLAY1;
        else if (bx < x + 50) bmp = CAT_PLAY2;
        else bmp = CAT_PLAY3;

        tft.fillScreen(bgC);
        floorLine();
        cat(x, 34, bmp, priC);
        ball(bx, by, 4);
        glyphs();
        vTaskDelay(pdMS_TO_TICKS(70));
    }
}

} // namespace

void deepkitBootScreen() {
    palette();
    unsigned long t0 = millis();

    while (true) {
        unsigned long t = millis() - t0;
        if (t >= 5200) break;
        if (check(AnyKeyPress)) break;

        if (t < 1200) {
            // Walk in from the left.
            int x = -70 + (int)((t * 158) / 1200);
            const unsigned char *bmp = ((t / 120) & 1) ? CAT_WALK1 : CAT_WALK2;
            tft.fillScreen(bgC);
            floorLine();
            cat(x, 34, bmp, priC);
        } else if (t < 2600) {
            // Ball rolls in, the cat bats it.
            unsigned long p = t - 1200;
            int bx = 120 + (int)(28 * sinf(p / 190.0f));
            int by = 84 - (int)(16 * fabsf(sinf(p / 150.0f)));
            const unsigned char *bmp;
            if (bx < 110) bmp = CAT_PLAY1;
            else if (bx < 135) bmp = CAT_PLAY2;
            else bmp = CAT_PLAY3;

            tft.fillScreen(bgC);
            floorLine();
            cat(88, 34, bmp, priC);
            ball(bx, by, 5);
        } else {
            // Logo: glowing cat, breathing, with orbiting sparks.
            unsigned long p = t - 2600;
            const int cx = 120, cy = 64;
            int pulse = (int)(2 * sinf(p / 220.0f));

            tft.fillScreen(bgC);
            for (int r = 50; r > 26; r -= 3) {
                uint8_t g = 24 + (50 - r) * 2;
                uint8_t b = 36 + (50 - r) * 3;
                tft.fillCircle(cx, cy, r, rgb565(0, g, b));
            }
            for (int i = 0; i < 10; i++) {
                float a = p / 260.0f + i * 0.6283f;
                int px = cx + (int)(cosf(a) * 56);
                int py = cy + (int)(sinf(a) * 46);
                tft.fillCircle(px, py, (i % 3 == 0) ? 2 : 1, (i % 2) ? secC : priC);
            }
            const unsigned char *bmp = ((p / 520) & 1) ? CAT_SIT : CAT_SIT2;
            cat(cx - DEEPKIT_CAT_W / 2, cy - DEEPKIT_CAT_H / 2 + pulse, bmp, priC);
        }
        vTaskDelay(pdMS_TO_TICKS(60));
    }
    tft.fillScreen(bgC);
}

void deepkitCatMenu() {
    palette();
    int x = 88;
    int dir = 1;
    bool sleeping = false;

    while (true) {
        if (check(EscPress)) break;
        if (check(SelPress)) {
            playAnim(x);
            continue;
        }
        if (check(PrevPress)) sleeping = !sleeping;

        tft.fillScreen(bgC);
        floorLine();
        if (sleeping) {
            const unsigned char *bmp = ((millis() / 650) & 1) ? CAT_SLEEP : CAT_SLEEP2;
            cat(x, 34, bmp, priC);
        } else {
            x += dir * 3;
            if (x >= 160) {
                x = 160;
                dir = -1;
            } else if (x <= 16) {
                x = 16;
                dir = 1;
            }
            const unsigned char *bmp = ((millis() / 140) & 1) ? CAT_WALK1 : CAT_WALK2;
            cat(x, 34, bmp, priC);
            int bx = x + (dir > 0 ? 74 : -10);
            int by = 88 - (int)(10 * fabsf(sinf(millis() / 220.0f)));
            ball(bx, by, 4);
        }
        glyphs();
        vTaskDelay(pdMS_TO_TICKS(70));
    }
    tft.fillScreen(bgC);
}
