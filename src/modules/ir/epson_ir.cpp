#include "epson_ir.h"

#include "core/display.h"
#include "custom_ir.h"

namespace {

struct EpsonCode {
    const char *label;
    const char *cmd;
};

// IRDB "Epson Projector" (NEC2, device 131 = 0x83, subdevice 85 = 0x55).
// 0x91 is Power Off, 0x90 is Power toggle, 0x92 Freeze, 0x93 A/V Mute.
// Some Epson remotes use 81 03; its confirmed power code is F0 0F.
const char *EPSON_ADDR = "83 55";
const char *EPSON_ALT = "81 03";
const char *EPSON_ALT_POWER = "F0 0F";

const EpsonCode EPSON_CODES[] = {
    {"Power (toggle)",     "90 6F"},
    {"Power Off",          "91 6E"},
    {"Freeze",             "92 6D"},
    {"A/V Mute",           "93 6C"},
    {"Source Search",      "8C 73"},
    {"Video / HDMI",       "70 8F"},
    {"Input A / Component","71 8E"},
    {"D4 / SCART",         "7E 81"},
    {"HDMI 1",             "73 8C"},
    {"HDMI 2",             "77 88"},
    {"USB",                "76 89"},
    {"Computer",           "94 6B"},
    {"S-Video",            "9C 63"},
    {"Input B / PC",       "9D 62"},
    {"Auto",               "9E 61"},
    {"LAN / Screen Mirror","74 8B"},
    {"Menu",               "9A 65"},
    {"Esc",                "84 7B"},
    {"Enter",              "85 7A"},
    {"Up",                 "B0 4F"},
    {"Down",               "B2 4D"},
    {"Left",               "B3 4C"},
    {"Right",              "B1 4E"},
    {"Aspect",             "8A 75"},
    {"Color Mode",         "8F 70"},
    {"Memory",             "8B 74"},
    {"Zoom In",            "88 77"},
    {"Zoom Out",           "89 76"},
    {"Contrast",           "2C D3"},
    {"Color Temp",         "2D D2"},
    {"Volume Up",          "98 67"},
    {"Volume Down",        "99 66"},
    {"Home / Help",        "95 6A"},
    {"User",               "9F 60"},
};

void sendCode(const char *addr, const char *cmd) {
    sendNECextCommand(String(addr), String(cmd), false);
}

void epsonCodes(const char *addr) {
    std::vector<Option> opts;
    for (const auto &c : EPSON_CODES) {
        opts.push_back({c.label, [addr, c]() { sendCode(addr, c.cmd); }});
    }
    opts.push_back({"Back", []() {}});
    loopOptions(opts, MENU_TYPE_SUBMENU, "Epson Remote");
}

void shutdownAll() {
    // Only the 83 55 table has a confirmed discrete Power Off code (91 6E).
    // Send it twice with a short gap so one missed frame does not leave the
    // projector on. Never send a toggle here: 81 03 only has the confirmed
    // F0 0F toggle, and a toggle would turn an already-off projector back on.
    sendCode(EPSON_ADDR, "91 6E");
    delay(150);
    sendCode(EPSON_ADDR, "91 6E");
}

} // namespace

void epsonMenu() {
    std::vector<Option> opts = {
        {"Shutdown (discrete off)", shutdownAll},
        {"Power Off (83 55)", []() { sendCode(EPSON_ADDR, "91 6E"); }},
        {"Power toggle (83 55)", []() { sendCode(EPSON_ADDR, "90 6F"); }},
        {"Freeze (83 55)", []() { sendCode(EPSON_ADDR, "92 6D"); }},
        {"A/V Mute (83 55)", []() { sendCode(EPSON_ADDR, "93 6C"); }},
        {"Power toggle (81 03)", []() { sendCode(EPSON_ALT, EPSON_ALT_POWER); }},
        {"Full remote (83 55)", []() { epsonCodes(EPSON_ADDR); }},
        {"Back", []() {}},
    };
    loopOptions(opts, MENU_TYPE_SUBMENU, "Epson Projector");
}
