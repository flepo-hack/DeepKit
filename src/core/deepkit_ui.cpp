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

void cat(int x, int y, const unsigned char *bmp, bool flip = false) {
    // 4-bit palette sprite: high nibble first, 0 = transparent. Draw runs of
    // the same palette index so a 64x64 frame costs ~64 line calls, not 4096.
    for (int row = 0; row < DEEPKIT_CAT_H; row++) {
        const unsigned char *line = bmp + row * (DEEPKIT_CAT_W / 2);
        int runStart = -1, runColor = 0;
        for (int col = 0; col < DEEPKIT_CAT_W; col++) {
            int srcCol = flip ? (DEEPKIT_CAT_W - 1 - col) : col;
            uint8_t b = line[srcCol >> 1];
            uint8_t idx = (srcCol & 1) ? (b & 0x0F) : (b >> 4);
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
    int ballX = 180, dir = -1, catX = 88, lastCat = -99, lastBall = -99, lastFrame = -1;
    bool flip = false;

    tft.fillScreen(bgC);
    tft.setTextColor(secC, bgC);
    tft.setTextSize(3);
    tft.drawCentreString("DeepKit", 120, 10, 3);
    tft.setTextSize(1);
    tft.setTextColor(priC, bgC);
    tft.drawCentreString("M5StickS3 firmware", 120, 40, 1);

    while (millis() - t0 < 4200) {
        if (check(AnyKeyPress)) break;
        ballX += dir * 2;
        if (ballX < 70) { ballX = 70; dir = 1; }
        if (ballX > 200) { ballX = 200; dir = -1; }
        if (catX + 32 < ballX) catX += 2;
        else if (catX + 32 > ballX) catX -= 2;
        flip = (ballX < catX + 32);
        int frame = (millis() / 140) & 1;
        const unsigned char *bmp = (abs(ballX - (catX + 32)) < 12) ? CAT_PLAY
                                  : (frame ? CAT_WALK1 : CAT_WALK2);
        if (catX != lastCat || ballX != lastBall || frame != lastFrame) {
            tft.fillRect(0, 56, tftWidth, 79, bgC);
            tft.drawFastHLine(0, 126, tftWidth, dimC);
            cat(catX, 58, bmp, flip);
            ball(ballX, 118, 4);
            lastCat = catX; lastBall = ballX; lastFrame = frame;
        }
        delay(40);
    }
}

void deepkitCatMenu() {
    palette();
    setCpuFrequencyMhz(80);
    int ballX = 180, dir = -1, catX = 88, lastCat = -99, lastBall = -99, lastFrame = -1;
    bool flip = false, sleeping = false;
    unsigned long lastInput = millis();

    tft.fillScreen(bgC);
    stars();
    floorLine();
    glyphs();

    while (true) {
        if (check(EscPress)) break;
        unsigned long now = millis();
        if (check(SelPress)) {
            sleeping = false;
            lastInput = now;
            for (int i = 0; i < 10; i++) {
                tft.fillRect(catX - 2, 34, DEEPKIT_CAT_W + 4, DEEPKIT_CAT_H + 4, bgC);
                stars();
                floorLine();
                cat(catX, 36, CAT_PLAY, flip);
                ball(ballX, 92, 4);
                delay(60);
                if (check(EscPress)) break;
            }
        }
        if (check(PrevPress)) {
            sleeping = !sleeping;
            lastInput = now;
        }
        if (now - lastInput > 5000 && getCpuFrequencyMhz() > 80) setCpuFrequencyMhz(80);

        ballX += dir * 2;
        if (ballX < 40) { ballX = 40; dir = 1; }
        if (ballX > 210) { ballX = 210; dir = -1; }
        if (!sleeping) {
            if (catX + 32 < ballX) catX += 2;
            else if (catX + 32 > ballX) catX -= 2;
            flip = (ballX < catX + 32);
        }
        int frame = (now / 140) & 1;
        const unsigned char *bmp = sleeping ? CAT_SLEEP
                                  : ((abs(ballX - (catX + 32)) < 12) ? CAT_PLAY
                                  : (frame ? CAT_WALK1 : CAT_WALK2));
        if (catX != lastCat || ballX != lastBall || frame != lastFrame || sleeping) {
            tft.fillRect(lastCat - 2, 34, DEEPKIT_CAT_W + 4, DEEPKIT_CAT_H + 4, bgC);
            stars();
            floorLine();
            if (lastBall > -50) tft.fillRect(lastBall - 9, 92 - 9, 18, 18, bgC);
            cat(catX, 36, bmp, flip);
            ball(ballX, 92, 4);
            lastCat = catX; lastBall = ballX; lastFrame = frame;
        }
        delay(40);
    }
    tft.fillScreen(bgC);
    setCpuFrequencyMhz(CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ);
}

void deepSleepInfo() {
    palette();
    tft.fillScreen(bgC);
    tft.setTextColor(secC, bgC);
    tft.setTextSize(2);
    tft.drawCentreString("Deep Sleep", 120, 24, 2);
    tft.setTextSize(1);
    tft.drawCentreString("30 s idle -> deep sleep", 120, 54, 1);
    tft.drawCentreString("CPU off, radios off", 120, 70, 1);
    tft.drawCentreString("wake: M5 or Side", 120, 86, 1);
    tft.setTextColor(priC, bgC);
    tft.drawCentreString("Press any key", 120, 106, 1);
    unsigned long t0 = millis();
    while (millis() - t0 < 2500) {
        if (check(AnyKeyPress)) break;
        delay(20);
    }
    goToDeepSleep();
}
