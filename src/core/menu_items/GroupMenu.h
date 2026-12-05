#ifndef __GROUP_MENU_H__
#define __GROUP_MENU_H__

#include <MenuItemInterface.h>
#include <vector>

// Icons the category tiles can draw with primitives (no image assets).
enum GroupIcon : uint8_t {
    GROUP_ICON_WIFI = 0,
    GROUP_ICON_FOLDER,
    GROUP_ICON_WRENCH,
};

// A main-menu category: a titled tile that opens a submenu listing the module
// menus inside it. Keeps the top-level grid short and easy to navigate while
// every module stays reachable one level down.
class GroupMenu : public MenuItemInterface {
public:
    GroupMenu() : MenuItemInterface("Group") {}

    void setup(const char *name, GroupIcon icon, std::vector<MenuItemInterface *> items);
    void optionsMenu(void) override;
    void drawIcon(float scale) override;
    bool hasTheme() override { return false; }
    const String &themePath() override;

    const std::vector<MenuItemInterface *> &children() const { return _items; }

private:
    std::vector<MenuItemInterface *> _items;
    GroupIcon _icon = GROUP_ICON_WIFI;
};

#endif // __GROUP_MENU_H__
