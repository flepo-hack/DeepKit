#include "core/deepkit_ui.h"
#include "core/deepkit_cat_assets.h"
#include "core/display.h"

#include <cmath>
#include <esp_system.h>
#include <esp32-hal-cpu.h>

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
    randomSeed(esp_random());
    setCpuFrequencyMhz(80); // Nyx is a light UI: 80 MHz saves battery

    tft.fillScreen(bgC);
    floorLine();
    glyphs();

    enum CatState { ST_IDLE, ST_WALK, ST_PLAY, ST_CHASE, ST_SLEEP, ST_GROOM, ST_STRETCH, ST_YAWN };

    int x = 88;
    int dir = 1;
    CatState state = ST_IDLE;
    unsigned long stateStart = millis();
    unsigned long stateUntil = stateStart + 1600;
    int prevX = x, prevBallX = -99, prevBallY = -99;
    long lastKey = -1;

    while (true) {
        if (check(EscPress)) break;

        unsigned long now = millis();
        if (check(SelPress)) {
            state = ST_PLAY;
            stateStart = now;
            stateUntil = now + 1800;
        }
        if (check(PrevPress)) {
            state = (state == ST_SLEEP) ? ST_IDLE : ST_SLEEP;
            stateStart = now;
            stateUntil = now + 2600;
        }

        // Autonomous behaviour: the cat picks its own next activity.
        if (now >= stateUntil) {
            int r = random(0, 100);
            stateStart = now;
            if (r < 26) {
                state = ST_WALK;
                stateUntil = now + random(1800, 3400);
            } else if (r < 46) {
                state = ST_PLAY;
                stateUntil = now + random(1400, 2400);
            } else if (r < 56) {
                state = ST_CHASE;
                stateUntil = now + random(1200, 2200);
            } else if (r < 70) {
                state = ST_IDLE;
                stateUntil = now + random(1200, 2600);
            } else if (r < 82) {
                state = ST_GROOM;
                stateUntil = now + random(1200, 2200);
            } else if (r < 90) {
                state = ST_STRETCH;
                stateUntil = now + random(1000, 1800);
            } else if (r < 96) {
                state = ST_YAWN;
                stateUntil = now + random(900, 1600);
            } else {
                state = ST_SLEEP;
                stateUntil = now + random(2400, 4200);
            }
        }

        const unsigned char *bmp = CAT_SIT;
        int ballX = -99, ballY = -99;
        int frameIdx = 0;

        switch (state) {
            case ST_IDLE:
                if ((now % 3200) < 120) {
                    bmp = CAT_BLINK;
                    frameIdx = 2;
                } else {
                    frameIdx = (now / 520) & 1;
                    bmp = frameIdx ? CAT_SIT : CAT_SIT2;
                }
                break;
            case ST_WALK:
                x += dir * 2;
                if (x >= 160) {
                    x = 160;
                    dir = -1;
                } else if (x <= 16) {
                    x = 16;
                    dir = 1;
                }
                frameIdx = (now / 140) & 1;
                bmp = frameIdx ? CAT_WALK1 : CAT_WALK2;
                ballX = x + (dir > 0 ? 74 : -10);
                ballY = 88 - (int)(10 * fabsf(sinf(now / 220.0f)));
                break;
            case ST_PLAY: {
                unsigned long p = now - stateStart;
                ballX = x + 30 - (int)(28 * sinf(p / 180.0f));
                ballY = 84 - (int)(16 * fabsf(sinf(p / 140.0f)));
                if (ballX < x + 20) {
                    bmp = CAT_PLAY1;
                    frameIdx = 0;
                } else if (ballX < x + 40) {
                    bmp = CAT_PLAY2;
                    frameIdx = 1;
                } else {
                    bmp = CAT_PLAY3;
                    frameIdx = 2;
                }
                break;
            }
            case ST_CHASE:
                x += 3;
                if (x >= 160) {
                    x = 160;
                    state = ST_WALK;
                    dir = -1;
                    stateStart = now;
                    stateUntil = now + 1800;
                }
                frameIdx = (now / 110) & 1;
                bmp = frameIdx ? CAT_CHASE1 : CAT_CHASE2;
                ballX = x + 80;
                ballY = 88 - (int)(12 * fabsf(sinf(now / 180.0f)));
                break;
            case ST_SLEEP:
                frameIdx = (now / 650) % 3;
                bmp = (frameIdx == 0) ? CAT_SLEEP : (frameIdx == 1 ? CAT_SLEEP2 : CAT_SLEEP3);
                break;
            case ST_GROOM:
                frameIdx = (now / 420) & 1;
                bmp = frameIdx ? CAT_GROOM : CAT_GROOM2;
                break;
            case ST_STRETCH:
                frameIdx = (now / 600) & 1;
                bmp = frameIdx ? CAT_STRETCH : CAT_STRETCH2;
                break;
            case ST_YAWN: bmp = CAT_YAWN; break;
        }

        if (ballX > -50) {
            if (ballX < 8) ballX = 8;
            if (ballX > 232) ballX = 232;
            if (ballY < 70) ballY = 70;
            if (ballY > 90) ballY = 90;
        }

        // Skip the redraw when nothing moved. This cuts display work a lot in
        // idle/sleep/groom/yawn, where the stick spends most of its time.
        long key = ((long)state << 26) ^ ((long)x << 14) ^ ((long)(ballX + 100) << 7) ^
                   (long)(ballY + 100) ^ ((long)frameIdx << 2);
        if (key != lastKey) {
            tft.fillRect(prevX, 34, DEEPKIT_CAT_W, DEEPKIT_CAT_H, bgC);
            if (prevBallX > -50) tft.fillRect(prevBallX - 9, prevBallY - 9, 18, 18, bgC);
            cat(x, 34, bmp, priC);
            if (ballX > -50) ball(ballX, ballY, 4);
            prevX = x;
            prevBallX = ballX;
            prevBallY = ballY;
            lastKey = key;
        }
        vTaskDelay(pdMS_TO_TICKS(90));
    }
    tft.fillScreen(bgC);
    setCpuFrequencyMhz(CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ);
}
