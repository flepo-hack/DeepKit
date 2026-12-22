#include "GamesMenu.h"
#include "core/display.h"
#include "core/utils.h"
#include "modules/others/mini_apps.h"

void GamesMenu::optionsMenu() {
    options = {
        {"Snake",        snake_game       },
        {"Dino Run",     dino_game        },
        {"Dice",         dice_app         },
        {"Stopwatch",    stopwatch_app    },
        {"Flashlight",   flashlight_app   },
        {"Password Gen", password_gen_app },
    };
    addOptionToMainMenu();
    loopOptions(options, MENU_TYPE_SUBMENU, "Games & Tools");
}

const String &GamesMenu::themePath() {
    static const String empty;
    return empty;
}

void GamesMenu::drawIcon(float scale) {
    clearIconArea();
    uint16_t c = bruceConfig.priColor;
    uint16_t bg = bruceConfig.bgColor;
    int cx = iconCenterX;
    int cy = iconCenterY;

    int w = (int)(scale * 76);
    if (w < 28) w = 28;
    int h = (int)(w * 0.58f);
    int x = cx - w / 2;
    int y = cy - h / 2;

    // Gamepad body
    tft.fillRoundRect(x, y, w, h, h / 2, c);

    // D-pad cut-out on the left
    int px = x + w / 4, py = cy;
    int a = h / 5, b = h / 9;
    if (b < 2) b = 2;
    tft.fillRect(px - a, py - b, 2 * a + 1, 2 * b + 1, bg);
    tft.fillRect(px - b, py - a, 2 * b + 1, 2 * a + 1, bg);

    // Two round buttons cut out on the right
    int br = h / 7;
    if (br < 2) br = 2;
    int bx = x + w - w / 4;
    tft.fillCircle(bx - br, cy - h / 6, br, bg);
    tft.fillCircle(bx + br, cy + h / 6, br, bg);
}
