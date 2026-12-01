#include "CatMenu.h"
#include "core/deepkit_ui.h"
#include "core/display.h"

void CatMenu::optionsMenu() { deepkitCatMenu(); }

const String &CatMenu::themePath() {
    static const String empty;
    return empty;
}

void CatMenu::drawIcon(float scale) {
    clearIconArea();
    uint16_t c = bruceConfig.priColor;
    int r = (int)(scale * 16);
    if (r < 6) r = 6;
    int cx = iconCenterX;
    int cy = iconCenterY;

    tft.drawCircle(cx, cy, r, c);
    // Ears
    tft.fillTriangle(cx - r, cy - r / 3, cx - (2 * r) / 3, cy - (4 * r) / 3, cx - r / 3, cy - r / 2, c);
    tft.fillTriangle(cx + r, cy - r / 3, cx + (2 * r) / 3, cy - (4 * r) / 3, cx + r / 3, cy - r / 2, c);
    // Eyes
    int er = (int)(scale * 2);
    if (er < 1) er = 1;
    tft.fillCircle(cx - r / 3, cy - r / 5, er, c);
    tft.fillCircle(cx + r / 3, cy - r / 5, er, c);
    // Nose
    int nr = (int)(scale * 2);
    if (nr < 1) nr = 1;
    tft.fillTriangle(cx - nr, cy + r / 4, cx + nr, cy + r / 4, cx, cy + r / 2, c);
    // Whiskers
    tft.drawLine(cx - r / 2, cy + r / 3, cx - r, cy + r / 2, c);
    tft.drawLine(cx + r / 2, cy + r / 3, cx + r, cy + r / 2, c);
}
