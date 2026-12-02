#include "epson_ir.h"

#include "core/display.h"
#include "custom_ir.h"

namespace {

struct EpsonCode {
    const char *label;
    const char *cmd;
};

// Address 83 55 is the common Epson projector NECext address.
const char *EPSON_ADDR = "83 55";

const EpsonCode EPSON_CODES[] = {
    {"Power (toggle)",     "90 6F"},
    {"Power Off",          "91 6E"},
    {"Source Search",      "8C 73"},
    {"HDMI",               "70 8F"},
    {"USB",                "76 89"},
    {"LAN / Screen Mirror","74 8B"},
    {"Computer",           "94 6B"},
    {"Menu",               "9A 65"},
    {"Esc",                "84 7B"},
    {"Up",                 "B0 4F"},
    {"Down",               "B2 4D"},
    {"Left",               "B3 4C"},
    {"Right",              "B1 4E"},
    {"Enter",              "85 7A"},
    {"Aspect",             "8A 75"},
    {"Color Mode",         "8F 70"},
    {"Freeze",             "92 6D"},
    {"Mute",               "93 6C"},
    {"Volume Up",          "98 67"},
    {"Volume Down",        "99 66"},
    {"Zoom In",            "88 77"},
    {"Zoom Out",           "89 76"},
    {"Home",               "95 6A"},
    {"Split Screen",       "82 7D"},
    {"Page Up",            "86 79"},
    {"Page Down",          "87 78"},
    {"User",               "9F 60"},
    {"Pointer",            "9B 64"},
    {"ID",                 "31 CE"},
};

} // namespace

void epsonMenu() {
    std::vector<Option> opts;
    for (const auto &c : EPSON_CODES) {
        opts.push_back({c.label, [c]() { sendNECextCommand(EPSON_ADDR, c.cmd, false); }});
    }
    opts.push_back({"Back", []() {}});
    loopOptions(opts, MENU_TYPE_SUBMENU, "Epson Projector");
}
