#include "GroupMenu.h"
#include "core/display.h"
#include <algorithm>

void GroupMenu::setup(const char *name, GroupIcon icon, std::vector<MenuItemInterface *> items) {
    _name = name;
    _icon = icon;
    _items = items;
}

const String &GroupMenu::themePath() {
    static const String empty;
    return empty;
}

/*********************************************************************
**  Function: optionsMenu
**  Lists the modules inside this category. Rebuilds after a module
**  returns so Hide/Show Apps and toggles stay in sync.
**********************************************************************/
void GroupMenu::optionsMenu(void) {
    while (true) {
        std::vector<Option> opts;
        opts.reserve(_items.size() + 1);

        for (auto *item : _items) {
            String label = item->getName();
            bool enabled =
                find(bruceConfig.disabledMenus.begin(), bruceConfig.disabledMenus.end(), label) ==
                bruceConfig.disabledMenus.end();
            opts.push_back({label, [item]() { item->optionsMenu(); }, enabled});
        }
        opts.push_back({"Back", []() {}});

        String title = getName();
        int selected = loopOptions(opts, MENU_TYPE_SUBMENU, title.c_str());
        if (selected < 0 || selected >= (int)_items.size()) return;
    }
}

/*********************************************************************
**  Function: drawIcon
**  Category glyph, scaled into whatever box the grid hands us.
**********************************************************************/
void GroupMenu::drawIcon(float scale) {
    clearIconArea();
    uint16_t c = bruceConfig.priColor;
    uint16_t bg = bruceConfig.bgColor;
    int cx = iconCenterX;
    int cy = iconCenterY;
    int s = (int)(scale * 16);
    if (s < 6) s = 6;

    switch (_icon) {
        case GROUP_ICON_WIFI:
            for (int i = 0; i < 3; i++) {
                int r = s - i * (s / 3);
                if (r < 3) break;
                tft.drawArc(cx, cy + s / 2, r, r - 2, 225, 315, c, bg, true);
            }
            tft.fillCircle(cx, cy + s / 2, 2, c);
            break;

        case GROUP_ICON_FOLDER:
            tft.fillRoundRect(cx - s, cy - s / 2, s + 2, s / 2, 2, c);
            tft.drawRoundRect(cx - s, cy - s / 2, 2 * s, s + s / 2, 3, c);
            tft.drawLine(cx - s + 1, cy, cx + s - 1, cy, c);
            break;

        case GROUP_ICON_WRENCH:
        default:
            tft.drawWideLine(cx - s / 2, cy + s / 2, cx + s / 3, cy - s / 3, 3, c, bg);
            tft.drawCircle(cx + s / 2, cy - s / 2, s / 3, c);
            tft.fillRect(cx + s / 3, cy - s / 2 - 1, s / 3, 3, bg);
            break;
    }
}
