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
// Some Epson remotes use 81 03; both addresses are offered.
const char *EPSON_ADDR = "83 55";
const char *EPSON_ALT = "81 03";

const EpsonCode EPSON_CODES[] = {
    {"Power (toggle)",     "90 6F"},
    {"Power Off",          "91 6E"},
    {"Freeze",             "92 6D"},
    {"A/V Mute",           "93 6C"},
    {"Source Search",      "8C 73"},
    {"Video",              "70 8F"},
    {"Input A / Component","71 8E"},
    {"D4 / SCART",         "72 8D"},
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
    {"Zoom",               "8E 71"},
    {"Gamma",              "7E 81"},
    {"S. Tone",            "2A D5"},
    {"Contrast",           "2C D3"},
    {"Color Temp",         "2D D2"},
    {"Volume Up",          "98 67"},
    {"Volume Down",        "99 66"},
    {"Help",               "95 6A"},
    {"Pattern",            "96 69"},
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
    // Blast every known power code: off + toggle on both addresses.
    sendCode(EPSON_ADDR, "91 6E");
    delay(150);
    sendCode(EPSON_ALT, "91 6E");
    delay(150);
    sendCode(EPSON_ADDR, "90 6F");
    delay(150);
    sendCode(EPSON_ALT, "90 6F");
}

} // namespace

void epsonMenu() {
    std::vector<Option> opts = {
        {"Shutdown (all codes)", shutdownAll},
        {"Power Off (83 55)", []() { sendCode(EPSON_ADDR, "91 6E"); }},
        {"Power toggle (83 55)", []() { sendCode(EPSON_ADDR, "90 6F"); }},
        {"Freeze (83 55)", []() { sendCode(EPSON_ADDR, "92 6D"); }},
        {"A/V Mute (83 55)", []() { sendCode(EPSON_ADDR, "93 6C"); }},
        {"Power Off (81 03)", []() { sendCode(EPSON_ALT, "91 6E"); }},
        {"Power toggle (81 03)", []() { sendCode(EPSON_ALT, "90 6F"); }},
        {"Freeze (81 03)", []() { sendCode(EPSON_ALT, "92 6D"); }},
        {"A/V Mute (81 03)", []() { sendCode(EPSON_ALT, "93 6C"); }},
        {"Full remote (83 55)", []() { epsonCodes(EPSON_ADDR); }},
        {"Full remote (81 03)", []() { epsonCodes(EPSON_ALT); }},
        {"Back", []() {}},
    };
    loopOptions(opts, MENU_TYPE_SUBMENU, "Epson Projector");
}
