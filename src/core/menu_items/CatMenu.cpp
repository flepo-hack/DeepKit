#include "CatMenu.h"
#include "core/deepkit_icons.h"
#include "core/deepkit_ui.h"
#include "core/display.h"

void CatMenu::optionsMenu() { deepkitCatMenu(); }

const String &CatMenu::themePath() {
    static const String empty;
    return empty;
}

void CatMenu::drawIcon(float scale) {
    clearIconArea();
    int box = (int)(scale * 32);
    if (box < 12) box = 12;
    dkDrawIconCentered(DK_ICON_CAT, iconCenterX, iconCenterY, box, bruceConfig.priColor);
}
