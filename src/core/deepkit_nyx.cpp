#include "deepkit_nyx.h"

#include "display.h"
#include <globals.h>

namespace {

uint16_t nyxColor(uint8_t c) {
    switch (c) {
        case DK_NYX_BLACK: return 0x0000;
        case DK_NYX_WHITE: return 0xF7BF;
        default: return 0;
    }
}

}  // namespace

void dkNyxDraw(int cx, int cy, int scale) {
    if (scale <= 0) return;
    const int w = DK_NYX_W * scale;
    const int h = DK_NYX_H * scale;
    const int x0 = cx - w / 2;
    const int y0 = cy - h / 2;
    for (int dy = 0; dy < h; dy++) {
        const uint8_t *row = DK_NYX_HEAD + (dy / scale) * DK_NYX_W;
        int dx = 0;
        while (dx < w) {
            uint8_t c = row[dx / scale];
            if (c == DK_NYX_NONE) {
                dx++;
                continue;
            }
            int run = 1;
            while (dx + run < w && row[(dx + run) / scale] == c) { run++; }
            tft.drawFastHLine(x0 + dx, y0 + dy, run, nyxColor(c));
            dx += run;
        }
    }
}
