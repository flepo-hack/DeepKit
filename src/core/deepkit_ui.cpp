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
    bgC = rgb565(8, 2, 18);
    priC = rgb565(224, 64, 251);
    secC = rgb565(255, 209, 232);
    dimC = rgb565(60, 9, 108);
    whiteC = rgb565(255, 255, 255);
}

void floorLine() { tft.drawFastHLine(0, 104, tftWidth, dimC); }

void stars() {
    for (int i = 0; i < 48; i++) {
        int x = (i * 53 + 17) % tftWidth;
        int y = (i * 31 + 9) % 112;
        uint16_t c = (i % 7 == 0) ? secC : (i % 3 == 0 ? priC : dimC);
        tft.drawPixel(x, y, c);
    }
}

void ball(int x, int y, int r) {
    tft.fillCircle(x, y, r + 4, rgb565(26, 11, 46));
    tft.fillCircle(x, y, r + 2, dimC);
    tft.fillCircle(x, y, r, secC);
    tft.fillCircle(x, y, r - 2, whiteC);
}

void cat(int x, int y, const unsigned char *bmp) {
    // 4-bit palette sprite: high nibble first, 0 = transparent. Draw runs of
    // the same palette index so a 64x64 frame costs ~64 line calls, not 4096.
    for (int row = 0; row < DEEPKIT_CAT_H; row++) {
        const unsigned char *line = bmp + row * (DEEPKIT_CAT_W / 2);
        int runStart = -1, runColor = 0;
        for (int col = 0; col < DEEPKIT_CAT_W; col++) {
            uint8_t b = line[col >> 1];
            uint8_t idx = (col & 1) ? (b & 0x0F) : (b >> 4);
            if (idx == 0) {
                if (runStart >= 0) {
                    tft.drawFastHLine(
                        x + runStart, y + row, col - runStart, pgm_read_word(&CAT_PALETTE[runColor])
                    );
                    runStart = -1;
                }
            } else if (runStart < 0) {
                runStart = col;
                runColor = idx;
            } else if (idx != runColor) {
                tft.drawFastHLine(
                    x + runStart, y + row, col - runStart, pgm_read_word(&CAT_PALETTE[runColor])
                );
                runStart = col;
                runColor = idx;
            }
        }
        if (runStart >= 0) {
            tft.drawFastHLine(
                x + runStart, y + row, DEEPKIT_CAT_W - runStart, pgm_read_word(&CAT_PALETTE[runColor])
            );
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
            // Cat walks in from the left.
            int x = -70 + (int)((t * 158) / 1200);
            const unsigned char *bmp = ((t / 120) & 1) ? CAT_WALK1 : CAT_WALK2;
            tft.fillScreen(bgC);
            stars();
            floorLine();
            cat(x, 36, bmp);
        } else if (t < 2600) {
            // Ball rolls in, Nyx watches it.
            unsigned long p = t - 1200;
            int bx = 170 + (int)(10 * sinf(p / 190.0f));
            int by = 92 - (int)(10 * fabsf(sinf(p / 150.0f)));
            const unsigned char *bmp;
            if (bx < 168) bmp = CAT_PLAY1;
            else if (bx < 176) bmp = CAT_PLAY2;
            else bmp = CAT_PLAY3;

            tft.fillScreen(bgC);
            stars();
            floorLine();
            cat(88, 36, bmp);
            ball(bx, by, 5);
        } else {
            // Logo: glowing cat, breathing, with orbiting sparks.
            unsigned long p = t - 2600;
            const int cx = 120, cy = 64;
            int pulse = (int)(2 * sinf(p / 220.0f));

            tft.fillScreen(bgC);
            stars();
            for (int r = 50; r > 26; r -= 3) {
                uint8_t rr = 20 + (50 - r) * 3;
                uint8_t bb = 30 + (50 - r) * 2;
                tft.fillCircle(cx, cy, r, rgb565(rr, 0, bb));
            }
            for (int i = 0; i < 10; i++) {
                float a = p / 260.0f + i * 0.6283f;
                int px = cx + (int)(cosf(a) * 56);
                int py = cy + (int)(sinf(a) * 46);
                tft.fillCircle(px, py, (i % 3 == 0) ? 2 : 1, (i % 2) ? secC : priC);
            }
            const unsigned char *bmp = ((p / 520) & 1) ? CAT_SIT : CAT_SIT2;
            cat(cx - DEEPKIT_CAT_W / 2, cy - DEEPKIT_CAT_H / 2 + pulse, bmp);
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
    stars();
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
    unsigned long lastInput = millis();

    while (true) {
        if (check(EscPress)) break;

        unsigned long now = millis();
        if (check(SelPress)) {
            lastInput = now;
            state = ST_PLAY;
            stateStart = now;
            stateUntil = now + 1800;
        }
        if (check(PrevPress)) {
            lastInput = now;
            state = (state == ST_SLEEP) ? ST_IDLE : ST_SLEEP;
            stateStart = now;
            stateUntil = now + 2600;
        }
        if (millis() - lastInput > 5000 && getCpuFrequencyMhz() > 80) setCpuFrequencyMhz(80);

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
                if (x >= 116) {
                    x = 116;
                    dir = -1;
                } else if (x <= 60) {
                    x = 60;
                    dir = 1;
                }
                frameIdx = (now / 140) & 1;
                bmp = frameIdx ? CAT_WALK1 : CAT_WALK2;
                ballX = x + 72;
                ballY = 92 - (int)(10 * fabsf(sinf(now / 220.0f)));
                break;
            case ST_PLAY: {
                unsigned long p = now - stateStart;
                ballX = x + 76 - (int)(12 * sinf(p / 180.0f));
                ballY = 92 - (int)(10 * fabsf(sinf(p / 140.0f)));
                if (ballX < x + 72) {
                    bmp = CAT_PLAY1;
                    frameIdx = 0;
                } else if (ballX < x + 80) {
                    bmp = CAT_PLAY2;
                    frameIdx = 1;
                } else {
                    bmp = CAT_PLAY3;
                    frameIdx = 2;
                }
                break;
            }
            case ST_CHASE:
                x += 2;
                if (x >= 116) {
                    x = 116;
                    state = ST_WALK;
                    dir = -1;
                    stateStart = now;
                    stateUntil = now + 1800;
                }
                frameIdx = (now / 110) & 1;
                bmp = frameIdx ? CAT_CHASE1 : CAT_CHASE2;
                ballX = x + 72;
                ballY = 92 - (int)(12 * fabsf(sinf(now / 180.0f)));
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
            tft.fillRect(prevX - 2, 34, DEEPKIT_CAT_W + 4, DEEPKIT_CAT_H + 4, bgC);
            stars();
            if (prevBallX > -50) tft.fillRect(prevBallX - 9, prevBallY - 9, 18, 18, bgC);
            cat(x, 36, bmp);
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
