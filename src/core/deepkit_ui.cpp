#include "core/deepkit_ui.h"
#include "core/deepkit_art.h"
#include "core/display.h"
#include <cstring>

static void drawAscii(const char *const *lines, int n, int y0, uint16_t color) {
    tft.setTextColor(color, bruceConfig.bgColor);
    tft.setTextFont(1);
    tft.setTextSize(1);
    // M5GFX applies the current text datum to print()/write() as well, and
    // drawCentreString() leaves it at TC_DATUM. Reset it so every ASCII line
    // starts at the same top-left cursor.
    tft.setTextDatum(TL_DATUM);
    size_t maxw = 0;
    for (int i = 0; i < n; i++) {
        size_t l = strlen(lines[i]);
        if (l > maxw) maxw = l;
    }
    const int cw = 6;
    int x0 = (tftWidth - (int)maxw * cw) / 2;
    if (x0 < 2) x0 = 2;
    for (int i = 0; i < n; i++) {
        tft.setCursor(x0, y0 + i * 8);
        tft.print(lines[i]);
    }
}

static void catAnim(const char *const *a, const char *const *b, int n, unsigned long ms, const char *hint) {
    unsigned long t0 = millis();
    int f = 0;
    while (millis() - t0 < ms) {
        if (check(AnyKeyPress)) break;
        tft.fillRect(0, 18, tftWidth, tftHeight - 36, bruceConfig.bgColor);
        drawAscii((f & 1) ? b : a, n, 26, bruceConfig.priColor);
        if (hint) {
            tft.setTextColor(bruceConfig.secColor, bruceConfig.bgColor);
            tft.setTextSize(1);
            tft.drawCentreString(hint, tftWidth / 2, tftHeight - 12, 1);
        }
        f++;
        vTaskDelay(pdMS_TO_TICKS(350));
    }
}

void deepkitBootScreen() {
    tft.fillScreen(bruceConfig.bgColor);
    tft.setTextFont(1);

    // 1) Fast-blinking wordmark.
    unsigned long t0 = millis();
    bool visible = true;
    unsigned long last = t0;
    while (millis() - t0 < 1400) {
        if (check(AnyKeyPress)) {
            tft.fillScreen(bruceConfig.bgColor);
            return;
        }
        if (millis() - last >= 110) {
            last = millis();
            visible = !visible;
            if (visible) {
                tft.setTextColor(bruceConfig.priColor, bruceConfig.bgColor);
                tft.setTextSize(3);
                tft.drawCentreString("DeepKit", tftWidth / 2, tftHeight / 2 - 12, 1);
            } else {
                tft.fillRect(0, tftHeight / 2 - 16, tftWidth, 36, bruceConfig.bgColor);
            }
        }
        vTaskDelay(pdMS_TO_TICKS(10));
    }
    tft.fillScreen(bruceConfig.bgColor);

    // 2) Hissing ASCII cat.
    unsigned long t1 = millis();
    int f = 0;
    while (millis() - t1 < 1800) {
        if (check(AnyKeyPress)) {
            tft.fillScreen(bruceConfig.bgColor);
            return;
        }
        if (millis() - t1 > 300UL * (unsigned long)(f + 1)) {
            f++;
            const char *const *fr = (f & 1) ? CAT_HISS2 : CAT_HISS1;
            int rows = (f & 1) ? CAT_HISS2_N : CAT_HISS1_N;
            drawAscii(fr, rows, (tftHeight - rows * 8) / 2, bruceConfig.priColor);
            tft.setTextColor(bruceConfig.secColor, bruceConfig.bgColor);
            tft.setTextSize(1);
            tft.drawCentreString("HSSS!", tftWidth / 2, tftHeight - 12, 1);
        }
        vTaskDelay(pdMS_TO_TICKS(10));
    }
    tft.fillScreen(bruceConfig.bgColor);

    // 3) Boot card: DeepKit / ASCII cat / device line.
    tft.setTextColor(bruceConfig.priColor, bruceConfig.bgColor);
    tft.setTextSize(2);
    tft.drawCentreString("DeepKit", tftWidth / 2, 4, 1);
    drawAscii(CAT_LOGO, CAT_LOGO_N, 26, bruceConfig.priColor);
    tft.setTextColor(bruceConfig.secColor, bruceConfig.bgColor);
    tft.setTextSize(1);
    tft.drawCentreString("M5Stack Stick S3 firmware", tftWidth / 2, tftHeight - 12, 1);

    unsigned long t2 = millis();
    while (millis() - t2 < 2200) {
        if (check(AnyKeyPress)) break;
        vTaskDelay(pdMS_TO_TICKS(10));
    }
    tft.fillScreen(bruceConfig.bgColor);
}

void deepkitCatMenu() {
    tft.fillScreen(bruceConfig.bgColor);
    tft.setTextColor(bruceConfig.priColor, bruceConfig.bgColor);
    tft.setTextSize(1);
    tft.drawCentreString("Nyx", tftWidth / 2, 3, 1);

    unsigned long last = 0;
    int f = 0;
    while (true) {
        if (millis() - last > 600) {
            last = millis();
            f ^= 1;
            tft.fillRect(0, 18, tftWidth, tftHeight - 36, bruceConfig.bgColor);
            drawAscii(f ? CAT_IDLE2 : CAT_IDLE1, f ? CAT_IDLE2_N : CAT_IDLE1_N, 26, bruceConfig.priColor);
            tft.setTextColor(bruceConfig.secColor, bruceConfig.bgColor);
            tft.setTextSize(1);
            tft.drawCentreString("M5 Play  Side Sleep  Hold Back", tftWidth / 2, tftHeight - 12, 1);
        }
        if (check(SelPress)) {
            catAnim(CAT_PLAY1, CAT_PLAY2, CAT_PLAY1_N, 3000, "playing with the hairball...");
        } else if (check(PrevPress)) {
            catAnim(CAT_SLEEP1, CAT_SLEEP2, CAT_SLEEP1_N, 3000, "zzz...");
        } else if (check(EscPress)) {
            return;
        }
        vTaskDelay(pdMS_TO_TICKS(20));
    }
}
