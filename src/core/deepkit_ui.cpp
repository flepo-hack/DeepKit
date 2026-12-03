#include "deepkit_ui.h"
#include "deepkit_boot_logo.h"
#include <M5Unified.h>
#include "mykeyboard.h"
#include "settings.h"

namespace {
uint16_t priC, secC, bgC;

void palette() {
    priC = bruceConfig.priColor;
    secC = bruceConfig.secColor;
    bgC = bruceConfig.bgColor;
}
} // namespace

void deepkitBootScreen() {
    palette();
    // The supplied boot logo is portrait; the StickS3 panel is 135x240 in
    // rotation 0. Show the image unchanged, then switch back to landscape.
    tft.setRotation(0);
    tft.fillScreen(TFT_BLACK);
    tft.pushImage(0, BOOT_LOGO_Y, BOOT_LOGO_W, BOOT_LOGO_H, BOOT_LOGO);
    unsigned long t0 = millis();
    while (millis() - t0 < 3000) {
        if (check(AnyKeyPress)) break;
        delay(30);
    }
    tft.setRotation(1);
    tft.fillScreen(bgC);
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
        tft.fillRect(0, 0, tftWidth, 58, TFT_BLACK);
        tft.fillRoundRect(10, 3, tftWidth - 20, 52, 6, 0x1002);
        tft.setTextColor(secC, 0x1002);
        tft.setTextSize(3);
        tft.drawCentreString(timeStr, tftWidth / 2, 8, 3);
        tft.setTextSize(1);
        tft.setTextColor(priC, 0x1002);
        tft.drawCentreString("DeepKit", tftWidth / 2, 44, 1);
        for (int i = 0; i < N; i++) {
            tft.fillRect(sx[i], sy[i], ss[i], ss[i], TFT_BLACK);
            sy[i] += ss[i];
            sx[i] += (int)random(3) - 1;
            if (sy[i] >= tftHeight) {
                sy[i] = 0;
                sx[i] = random(tftWidth);
            }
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
    tft.drawCentreString("Deep Sleep", tftWidth / 2, 24, 2);
    tft.setTextSize(1);
    tft.drawCentreString("30 s idle -> deep sleep", tftWidth / 2, 54, 1);
    tft.drawCentreString("CPU off, radios off", tftWidth / 2, 70, 1);
    tft.drawCentreString("wake: M5 or Side", tftWidth / 2, 86, 1);
    tft.setTextColor(priC, bgC);
    tft.drawCentreString("Press any key", tftWidth / 2, 106, 1);
    unsigned long t0 = millis();
    while (millis() - t0 < 2500) {
        if (check(AnyKeyPress)) break;
        delay(20);
    }
    goToDeepSleep();
}
