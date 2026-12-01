#ifndef __CAT_MENU_H__
#define __CAT_MENU_H__

#include <MenuItemInterface.h>

class CatMenu : public MenuItemInterface {
public:
    CatMenu() : MenuItemInterface("Nyx") {}

    void optionsMenu(void) override;
    void drawIcon(float scale) override;
    bool hasTheme() override { return false; }
    const String &themePath() override;
};

#endif // __CAT_MENU_H__
