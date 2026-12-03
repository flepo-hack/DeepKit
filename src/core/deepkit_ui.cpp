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
    tft.fillScreen(bgC);
    stars();
    tft.setTextColor(priC, bgC);
    tft.setTextSize(2);
    tft.drawCentreString("DeepKit", tftWidth / 2, 8, 2);
    cat((tftWidth - DEEPKIT_CAT_W) / 2, 24, CAT_SIT);
    tft.setTextSize(1);
    tft.setTextColor(secC, bgC);
    tft.drawCentreString("BOOTING...", tftWidth / 2, 122, 1);
    unsigned long t0 = millis();
    while (millis() - t0 < 3000) {
        if (check(AnyKeyPress)) break;
        delay(30);
    }
}

void deepkitHomeScreen() {
    palette();
    setCpuFrequencyMhz(80);
    const int N = 44;
    static int sx[N], sy[N], ss[N];
    for (int i = 0; i < N; i++) {
        sx[i] = random(tftWidth);
        sy[i] = random(tftHeight);
        ss[i] = 1 + random(2);
    }
    tft.fillScreen(TFT_BLACK);
    while (!check(AnyKeyPress)) {
        tft.fillRect(0, 0, tftWidth, 56, TFT_BLACK);
        tft.setTextColor(secC, TFT_BLACK);
        tft.setTextSize(3);
        tft.drawCentreString(timeStr, tftWidth / 2, 8, 3);
        tft.setTextSize(1);
        tft.setTextColor(priC, TFT_BLACK);
        tft.drawCentreString("DeepKit", tftWidth / 2, 42, 1);
        for (int i = 0; i < N; i++) {
            tft.fillRect(sx[i], sy[i], ss[i], ss[i], TFT_BLACK);
            sy[i] += ss[i];
            sx[i] += (int)random(3) - 1;
            if (sy[i] >= tftHeight) { sy[i] = 0; sx[i] = random(tftWidth); }
            if (sx[i] < 0) sx[i] = tftWidth - 1;
            if (sx[i] >= tftWidth) sx[i] = 0;
            tft.fillRect(sx[i], sy[i], ss[i], ss[i], (i % 4 == 0) ? priC : secC);
        }
        delay(45);
    }
    tft.fillScreen(bgC);
    setCpuFrequencyMhz(CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ);
}

void deepkitCatMenu() { deepkitHomeScreen(); }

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
