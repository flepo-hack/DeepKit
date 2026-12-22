#ifndef __GAMES_MENU_H__
#define __GAMES_MENU_H__

#include "MenuItemInterface.h"

// Built-in games and small tools that work on a bare StickS3 without an SD
// card. The apps live in src/modules/others/mini_apps.cpp.
class GamesMenu : public MenuItemInterface {
public:
    GamesMenu() : MenuItemInterface("Games & Tools") {}

    void optionsMenu(void) override;
    void drawIcon(float scale) override;
    bool hasTheme() override { return false; }
    const String &themePath() override;
};

#endif
