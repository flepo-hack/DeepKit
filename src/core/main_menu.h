#ifndef __MAIN_MENU_H__
#define __MAIN_MENU_H__

#include <MenuItemInterface.h>

#include "menu_items/BleMenu.h"
#include "menu_items/ClockMenu.h"
#include "menu_items/ConfigMenu.h"
#include "menu_items/ConnectMenu.h"
#if !defined(DEEPKIT_NO_MODULES)
#include "menu_items/EthernetMenu.h"
#include "menu_items/FMMenu.h"
#endif
#include "menu_items/FileMenu.h"
#include "menu_items/GamesMenu.h"
#include "menu_items/IRMenu.h"
#if !defined(DEEPKIT_NO_MODULES)
#include "menu_items/GpsMenu.h"
#include "menu_items/LoRaMenu.h"
#include "menu_items/NRF24.h"
#endif
#include "menu_items/OthersMenu.h"
#if !defined(DEEPKIT_NO_MODULES)
#include "menu_items/RFIDMenu.h"
#include "menu_items/RFMenu.h"
#endif
#include "menu_items/ScriptsMenu.h"
#include "menu_items/WifiMenu.h"
#include "menu_items/WireToolsMenu.h"
#include "menu_items/CatMenu.h"
#include "menu_items/GroupMenu.h"
class MainMenu {
public:
    FileMenu fileMenu;
    BleMenu bleMenu;
    ClockMenu clockMenu;
    ConnectMenu connectMenu;
    CatMenu catMenu;
    ConfigMenu configMenu;
    IRMenu irMenu;
    GamesMenu gamesMenu;
    OthersMenu othersMenu;
    ScriptsMenu scriptsMenu;
    WifiMenu wifiMenu;

    // Category tiles of the main menu: 6 tiles fit a 3x2 grid on 240x135.
    // IR is its own menu (IRMenu is named "IR Remote") rather than a one-item
    // group, so the tile opens it in a single press.
    GroupMenu wirelessGroup;
    GroupMenu filesGroup;
    GroupMenu toolsGroup;
#if !defined(DEEPKIT_NO_MODULES)
    FMMenu fmMenu;
    GpsMenu gpsMenu;
    NRF24Menu nrf24Menu;
    RFIDMenu rfidMenu;
    RFMenu rfMenu;
#endif
#if !defined(LITE_VERSION)
    WireToolsMenu wireToolsMenu;
#if !defined(DEEPKIT_NO_MODULES)
    LoRaMenu loraMenu;
    EthernetMenu ethernetMenu;
#endif
#endif

    MainMenu();
    ~MainMenu();

    void begin(void);
    // Flat list used by System > Hide/Show Apps: category tiles plus every
    // module inside them, so individual modules stay hideable.
    std::vector<MenuItemInterface *> getItems(void) { return _allItems; }
    void hideAppsMenu();

    // Grid layout rendering (bruceConfig.mainMenuStyle == MAIN_MENU_GRID)
    void drawGrid(int index);
    int gridIndexOf(MenuItemInterface *item);

    // Registered as gridPageTapHandler (see display.h) so loopOptions() can offer a page-up/down
    // tap zone without depending on this header. Returns true and writes newIndex when (x, y)
    // landed in the zone; currentIndex is used to keep roughly the same column on the new page.
    bool handleGridPageTap(int x, int y, int currentIndex, int &newIndex);

private:
    struct GridLayout {
        int x = 0;
        int y = 0;
        int cellW = 0;
        int cellH = 0;
        int cols = 1;
        int rows = 1;
        int visibleRows = 1;
        int iconBox = 0;
        int labelSize = 1;
    };

    void buildGridLayout(int itemCount);
    void drawGridCell(int index, bool selected);
    void drawGridScrollBar();

    int _currentIndex = 0;
    int _totalItems = 0;
    std::vector<MenuItemInterface *> _menuItems;
    std::vector<MenuItemInterface *> _allItems;

    GridLayout _grid;
    int _gridItemCount = 0;
    int _gridScroll = 0;
    int _gridLastIndex = -1;
    uint8_t _gridRotation = ROTATION;
    bool _gridRedrawAll = true;
};
extern MainMenu mainMenu;

#endif
