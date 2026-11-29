// DeepKit command palette: one flat, searchable-by-category list of every
// useful action.  Reachable from the main menu and from the home screen
// (hold the front button).  Recent commands stay at the top.
#pragma once
#include "views.h"
#include "desktop.h"
#include "app_tools.h"
#include "app_infrared.h"
#include "app_badkb.h"
#include "app_wireless.h"
#include "app_portal.h"
#include <esp_mac.h>

static void mainMenu();
static void commandsSearch();
static void appSettings();
static void appMomentum();
static void appWireless();
static void appApps();
static void aboutScreen();
static void appBruce();

enum CmdCat : uint8_t {
  CC_QUICK, CC_WIRELESS, CC_IR, CC_BADKB, CC_APPS, CC_CAT,
  CC_DISPLAY, CC_POWER, CC_SYSTEM, CC_COUNT
};

struct Command {
  const char* en;
  const char* de;
  CmdCat cat;
  void (*fn)();
  const char* (*value)();
};

// ---------------------------------------------------------------- helpers
static const char* valTheme() { return THEMES[S.theme].name; }
static const char* val_eco() { return ecoName(); }
static const char* valBright() { static char b[16]; snprintf(b, sizeof b, "%d%%", BRIGHT_LV[dk::clampInt(S.brightness, 1, 5)] * 100 / 255); return b; }
static const char* valAutoSleep() {
  static const char* n[] = {"Off", "15s", "30s", "60s", "120s"};
  return n[dk::clampInt(S.autoSleepIdx, 0, 4)];
}
static const char* valMenuStyle() { return S.menuStyle ? "List" : "DSi"; }
static const char* valLang() { return S.lang ? "DE" : "EN"; }
static const char* valAnimSpeed() { static char b[8]; snprintf(b, sizeof b, "%d", dk::clampInt(S.animSpeed, 1, 4)); return b; }
static const char* valIrRepeat() { static char b[8]; snprintf(b, sizeof b, "%d", dk::clampInt(S.irRepeat, 1, 9)); return b; }
static const char* valLevel() { static char b[16]; snprintf(b, sizeof b, "%d", curLevel()); return b; }
#define VAL_ONOFF(field) static const char* val_##field() { return S.field ? "ON" : "OFF"; }
VAL_ONOFF(catPlay)
VAL_ONOFF(cycleAnims)
VAL_ONOFF(showBatPct)
VAL_ONOFF(unlockAll)
#undef VAL_ONOFF

static void infoPopup(const char* title, const char* text) { popup(title, text); }

// ---------------------------------------------------------------- navigation
static void cmdMain() { mainMenu(); }
static void cmdSettings() { appSettings(); }
static void cmdDeepKit() { appMomentum(); }
static void cmdApps() { appApps(); }
static void cmdWireless() { appWireless(); }
static void cmdInfrared() { appInfrared(); }
static void cmdBadKb() { appBadKb(); }
static void cmdPassport() { passport(); }
static void cmdAbout() { aboutScreen(); }

// ---------------------------------------------------------------- wireless
static void cmdPortal() { appBadPortal(); }
static void cmdPortalConfig() { portalConfig(); }
static void cmdPortalCaptures() { portalViewCaptures(); }
static void cmdWifiSpam() { appWifiSpam(); }
static void cmdBleSpam() { appBleSpam(); }
static void cmdWifiScan() { appWifiScan(); }
static void cmdBleScan() { appBleScan(); }
static void cmdWebFiles() { appWebFiles(); }
static void cmdWifiOff() { WiFi.mode(WIFI_OFF); infoPopup(T("Wi-Fi", "WLAN"), T("Radio off", "Funk aus")); }

// ---------------------------------------------------------------- infrared
static bool irQuick(const char* title, const char* btn) {
  for (int i = 0; i < UNI_REMOTE_COUNT; i++) {
    if (!strcmp(UNI_REMOTES[i].title, title)) {
      cv.setPortrait(true);
      bool ok = bruteForce(UNI_REMOTES[i], btn);
      cv.setPortrait(false);
      if (!ok) infoPopup(T("Infrared", "Infrarot"), T("No signal", "Kein Signal"));
      return ok;
    }
  }
  infoPopup(T("Infrared", "Infrarot"), T("Remote missing", "Fernbedienung fehlt"));
  return false;
}
static void cmdIrTvPower() { irQuick("TVs", "Power"); }
static void cmdIrTvMute() { irQuick("TVs", "Mute"); }
static void cmdIrTvVolUp() { irQuick("TVs", "Vol_up"); }
static void cmdIrTvVolDn() { irQuick("TVs", "Vol_dn"); }
static void cmdIrAcOff() { irQuick("ACs", "Off"); }
static void cmdIrAudioPower() { irQuick("Audio", "Power"); }
static void cmdIrAudioMute() { irQuick("Audio", "Mute"); }
static void cmdIrProjectorPower() { irQuick("Projectors", "Power"); }
static void cmdIrFanPower() { irQuick("Fans", "Power"); }
static void cmdIrLedOn() { irQuick("LEDs", "Power_on"); }
static void cmdIrLedOff() { irQuick("LEDs", "Power_off"); }
static void cmdIrMonitorPower() { irQuick("Monitors", "POWER"); }
static void cmdIrBlurayPower() { irQuick("Blu-ray/DVD", "Power"); }
static void cmdIrSearch() { irDiscover(false); }
static void cmdIrStepScan() { irDiscover(true); }
static void cmdIrBlast() { irBlast(); }
static void cmdIrSniffer() { irSniffer(); }
static void cmdIrFound() { irFoundMenu(); }
static void cmdSearch() { commandsSearch(); }
static void cmdTools() { appTools(); }
static void cmdStopwatch() { appStopwatch(); }
static void cmdTimer() { appTimer(); }
static void cmdPassword() { appPassword(); }
static void cmdRandom() { appRandom(); }
static void cmdMorse() { appMorse(); }
static void cmdConverter() { appConverter(); }
static void cmdI2C() { appI2C(); }
static void cmdBruce() { appBruce(); }
static void cmdPowerDash() { appPower(); }

// ---------------------------------------------------------------- Bad KB
static void cmdDuckyDemo() { if (DEMO_SCRIPT_COUNT > 0) badkbRun(DEMO_SCRIPTS[0].name, DEMO_SCRIPTS[0].text); }
static void cmdDuckyMouse() { if (DEMO_SCRIPT_COUNT > 0) badkbRun(DEMO_SCRIPTS[DEMO_SCRIPT_COUNT - 1].name, DEMO_SCRIPTS[DEMO_SCRIPT_COUNT - 1].text); }

// ---------------------------------------------------------------- apps
static void cmdSnake() { appSnake(); }
static void cmdDice() { appDice(); }
static void cmdClock() { appClock(); }
static void cmdFlashlight() { appFlashlight(); }

// ---------------------------------------------------------------- Nyx
static void cmdHiss() { anim.activate(); }
static void cmdBite() { anim.set(2, 2000, "CHOMP!"); beep(520, 70); }
static void cmdHappy() { anim.happy(); }
static void cmdPlay() { anim.set(3, 6500, "Ball!"); beep(2800, 40); S.mood = min(100, S.mood + 20); S.energy = max(0, S.energy - 15); S.hunger = max(0, S.hunger - 5); settingsSave(); }
static void cmdChase() { anim.set(4, 6500, "Squeak!"); beep(3200, 40); }
static void cmdCatSleep() { anim.set(5); S.energy = min(100, S.energy + 30); settingsSave(); }
static void cmdCatWake() { anim.reset(); addXp(1); S.energy = max(0, S.energy - 5); settingsSave(); infoPopup("Nyx", T("Nyaa! +1 XP", "Nyaa! +1 XP")); }
static void cmdPet() { addXp(5); anim.happy(); S.mood = min(100, S.mood + 10); settingsSave(); infoPopup("Nyx", T("Purrr... +5 XP", "Purrr... +5 XP")); }
static void cmdFeed() { addXp(10); anim.set(6, 2200, "Nom!"); S.hunger = min(100, S.hunger + 25); S.energy = min(100, S.energy + 5); S.mood = min(100, S.mood + 5); settingsSave(); infoPopup("Nyx", T("Nom nom! +10 XP", "Nom nom! +10 XP")); }
static void cmdNyxStats() { nyxStats(); }
static void cmdResetXp() {
  if (dialogYesNo(T("Reset XP?", "XP zuruecksetzen?"), T("Nyx goes back to level 1.", "Nyx faellt auf Level 1."), T("Cancel", "Abbrechen"), T("Reset", "Reset"))) {
    S.xp = 0; settingsSave(); anim.reset(); infoPopup(T("Done", "Fertig"), T("XP reset", "XP zurueckgesetzt"));
  }
}
static void cmdCatPlay() { S.catPlay = !S.catPlay; settingsSave(); infoPopup(T("Cat Play", "Katze spielt"), S.catPlay ? T("Enabled", "An") : T("Disabled", "Aus")); }
static void cmdUnlock() { S.unlockAll = !S.unlockAll; settingsSave(); anim.reset(); infoPopup(T("Animations", "Animationen"), S.unlockAll ? T("All unlocked", "Alle frei") : T("Level locked", "Level-gebunden")); }

// ---------------------------------------------------------------- display
static void cmdThemeNext() { S.theme = dk::wrapIndex(S.theme + 1, THEME_COUNT); cv.setTheme(S.theme); settingsSave(); infoPopup(T("Theme", "Thema"), THEMES[S.theme].name); }
static void cmdThemePrev() { S.theme = dk::wrapIndex(S.theme - 1, THEME_COUNT); cv.setTheme(S.theme); settingsSave(); infoPopup(T("Theme", "Thema"), THEMES[S.theme].name); }
static void cmdBrightUp() { S.brightness = dk::clampInt(S.brightness + 1, 1, 5); applyBrightness(); settingsSave(); infoPopup(T("Brightness", "Helligkeit"), valBright()); }
static void cmdBrightDown() { S.brightness = dk::clampInt(S.brightness - 1, 1, 5); applyBrightness(); settingsSave(); infoPopup(T("Brightness", "Helligkeit"), valBright()); }
static void cmdMenuStyle() { S.menuStyle ^= 1; settingsSave(); infoPopup(T("Menu", "Menue"), valMenuStyle()); }
static void cmdLang() { S.lang ^= 1; settingsSave(); infoPopup(T("Language", "Sprache"), S.lang ? "Deutsch" : "English"); }
static void cmdCycle() { S.cycleAnims = !S.cycleAnims; settingsSave(); infoPopup(T("Cycle animations", "Animationen"), S.cycleAnims ? "ON" : "OFF"); }
static void cmdAnimSpeed() { S.animSpeed = S.animSpeed % 4 + 1; settingsSave(); infoPopup(T("Anim speed", "Anim-Tempo"), valAnimSpeed()); }
static void cmdBatPct() { S.showBatPct = !S.showBatPct; settingsSave(); infoPopup(T("Battery %", "Akku-Prozent"), S.showBatPct ? "ON" : "OFF"); }
static void cmdEco() { S.ecoLevel = (S.ecoLevel + 1) % 4; settingsSave(); if (S.ecoLevel) powerIdle(); else powerActive(); infoPopup(T("Eco mode", "Eco-Modus"), ecoName()); }
static void cmdScreenOff() { screenOffNow(); }
static void cmdIrRepeat() { S.irRepeat = S.irRepeat % 9 + 1; settingsSave(); infoPopup(T("IR repeat", "IR-Wiederholung"), valIrRepeat()); }
static void cmdLevel() { S.levelOverride = (S.levelOverride + 1) % 31; settingsSave(); anim.reset(); infoPopup(T("Cat level", "Katzen-Level"), valLevel()); }

// ---------------------------------------------------------------- power
static void cmdAutoSleep() { S.autoSleepIdx = (S.autoSleepIdx + 1) % 5; settingsSave(); infoPopup(T("Auto sleep", "Auto-Sleep"), valAutoSleep()); }
static void cmdSleepNow() { deepSleepNow(); }
static void cmdRestart() {
  if (dialogYesNo(T("Restart?", "Neustart?"), T("The stick restarts now.", "Der Stick startet neu."), T("Cancel", "Abbrechen"), T("Restart", "Neustart"))) ESP.restart();
}

// ---------------------------------------------------------------- system
static void cmdBatteryInfo() {
  char b[64];
  snprintf(b, sizeof b, "%d%%  %.2f V  %s", (int)M5.Power.getBatteryLevel(), M5.Power.getBatteryVoltage() / 1000.0f,
           M5.Power.isCharging() == m5::Power_Class::is_charging ? T("charging", "laedt") : T("battery", "Akku"));
  infoPopup(T("Battery", "Akku"), b);
}
static void cmdHeapInfo() {
  char b[80];
  snprintf(b, sizeof b, "free %lu KB\nmin %lu KB\npsram %lu KB", (unsigned long)(ESP.getFreeHeap() / 1024), (unsigned long)(ESP.getMinFreeHeap() / 1024), (unsigned long)(ESP.getFreePsram() / 1024));
  infoPopup(T("Memory", "Speicher"), b);
}
static void cmdStorageInfo() {
  char b[64];
  snprintf(b, sizeof b, T("%lu of %lu KB used", "%lu von %lu KB belegt"), (unsigned long)(LittleFS.usedBytes() / 1024), (unsigned long)(LittleFS.totalBytes() / 1024));
  infoPopup(T("Storage", "Speicher"), b);
}
static void cmdMac() {
  uint8_t m[6] = {0};
  esp_read_mac(m, ESP_MAC_WIFI_STA);
  char b[24];
  snprintf(b, sizeof b, "%02X:%02X:%02X:%02X:%02X:%02X", m[0], m[1], m[2], m[3], m[4], m[5]);
  infoPopup("MAC", b);
}
static void cmdIp() {
  String s;
  if (WiFi.getMode() & WIFI_AP) s = WiFi.softAPIP().toString();
  else s = WiFi.localIP().toString();
  if (!s.length() || s == "0.0.0.0") s = T("not connected", "nicht verbunden");
  infoPopup("IP", s.c_str());
}
static void cmdUptime() {
  uint32_t s = millis() / 1000;
  char b[32];
  snprintf(b, sizeof b, "%luh %lum %lus", (unsigned long)(s / 3600), (unsigned long)((s / 60) % 60), (unsigned long)(s % 60));
  infoPopup(T("Uptime", "Laufzeit"), b);
}
static void cmdChip() {
  char b[96];
  snprintf(b, sizeof b, "%s rev %d\n%d cores\n%lu MHz", ESP.getChipModel(), ESP.getChipRevision(), ESP.getChipCores(), (unsigned long)getCpuFrequencyMhz());
  infoPopup(T("Chip", "Chip"), b);
}
static void cmdFlash() {
  char b[64];
  snprintf(b, sizeof b, "%lu MB flash\n%lu KB app", (unsigned long)(ESP.getFlashChipSize() / (1024 * 1024)), (unsigned long)(ESP.getSketchSize() / 1024));
  infoPopup(T("Flash", "Flash"), b);
}
static void cmdFormat() {
  if (dialogYesNo(T("Format storage?", "Formatieren?"), T("Deletes remotes, scripts\nand portal captures.", "Loescht Fernbedienungen,\nSkripte und Portal-Daten."), T("Cancel", "Abbrechen"), T("Format", "Formatieren"))) {
    LittleFS.format(); infoPopup(T("Done", "Fertig"), T("Storage formatted", "Speicher formatiert"));
  }
}
static void cmdSave() { settingsSave(); infoPopup(T("Settings", "Einstellungen"), T("Saved", "Gespeichert")); }
static void cmdFactory() {
  if (dialogYesNo(T("Factory reset?", "Werksreset?"), T("Clears all settings and\nrestarts the stick.", "Loescht alle Einstellungen\nund startet neu."), T("Cancel", "Abbrechen"), T("Reset", "Reset"))) {
    settingsReset(); ESP.restart();
  }
}

// ---------------------------------------------------------------- table
static const Command COMMANDS[] = {
  // Quick access
  {"Bad Portal", "Bad Portal", CC_QUICK, cmdPortal, nullptr},
  {"WiFi scan", "WLAN-Scan", CC_QUICK, cmdWifiScan, nullptr},
  {"BLE scan", "BLE-Scan", CC_QUICK, cmdBleScan, nullptr},
  {"IR: TV power", "IR: TV Power", CC_QUICK, cmdIrTvPower, nullptr},
  {"IR: search nearby", "IR: suche in Naehe", CC_QUICK, cmdIrSearch, nullptr},
  {"Search commands", "Befehle suchen", CC_QUICK, cmdSearch, nullptr},
  {"Ducky demo", "Ducky-Demo", CC_QUICK, cmdDuckyDemo, nullptr},
  {"Snake", "Snake", CC_QUICK, cmdSnake, nullptr},
  {"Passport", "Passport", CC_QUICK, cmdPassport, nullptr},
  {"Theme next", "Thema weiter", CC_QUICK, cmdThemeNext, valTheme},
  {"Cat play", "Katze spielt", CC_QUICK, cmdCatPlay, val_catPlay},
  {"Eco mode", "Eco-Modus", CC_QUICK, cmdEco, val_eco},
  {"Sleep now", "Jetzt schlafen", CC_QUICK, cmdSleepNow, nullptr},
  {"Restart", "Neustart", CC_QUICK, cmdRestart, nullptr},

  // Wireless
  {"Bad Portal", "Bad Portal", CC_WIRELESS, cmdPortal, nullptr},
  {"Portal config", "Portal-Konfig", CC_WIRELESS, cmdPortalConfig, nullptr},
  {"View captures", "Daten ansehen", CC_WIRELESS, cmdPortalCaptures, nullptr},
  {"WiFi spam", "WLAN-Spam", CC_WIRELESS, cmdWifiSpam, nullptr},
  {"BLE spam", "BLE-Spam", CC_WIRELESS, cmdBleSpam, nullptr},
  {"WiFi scan", "WLAN-Scan", CC_WIRELESS, cmdWifiScan, nullptr},
  {"BLE scan", "BLE-Scan", CC_WIRELESS, cmdBleScan, nullptr},
  {"Web files", "Web-Dateien", CC_WIRELESS, cmdWebFiles, nullptr},
  {"WiFi off", "WLAN aus", CC_WIRELESS, cmdWifiOff, nullptr},

  // Infrared
  {"Search nearby (smart)", "In der Naehe suchen", CC_IR, cmdIrSearch, nullptr},
  {"Step scan", "Schritt-Scan", CC_IR, cmdIrStepScan, nullptr},
  {"Blast power codes", "Power-Codes blasten", CC_IR, cmdIrBlast, nullptr},
  {"IR sniffer", "IR-Schnueffler", CC_IR, cmdIrSniffer, nullptr},
  {"Found devices", "Gefundene Geraete", CC_IR, cmdIrFound, nullptr},
  {"Universal remotes", "Universal-FB", CC_IR, cmdInfrared, nullptr},
  {"TV power", "TV Power", CC_IR, cmdIrTvPower, nullptr},
  {"TV mute", "TV Mute", CC_IR, cmdIrTvMute, nullptr},
  {"TV volume +", "TV Lauter", CC_IR, cmdIrTvVolUp, nullptr},
  {"TV volume -", "TV Leiser", CC_IR, cmdIrTvVolDn, nullptr},
  {"AC off", "Klima aus", CC_IR, cmdIrAcOff, nullptr},
  {"Audio power", "Audio Power", CC_IR, cmdIrAudioPower, nullptr},
  {"Audio mute", "Audio Mute", CC_IR, cmdIrAudioMute, nullptr},
  {"Projector power", "Beamer Power", CC_IR, cmdIrProjectorPower, nullptr},
  {"Fan power", "Luefter Power", CC_IR, cmdIrFanPower, nullptr},
  {"LED on", "LED an", CC_IR, cmdIrLedOn, nullptr},
  {"LED off", "LED aus", CC_IR, cmdIrLedOff, nullptr},
  {"Monitor power", "Monitor Power", CC_IR, cmdIrMonitorPower, nullptr},
  {"Blu-ray power", "Blu-ray Power", CC_IR, cmdIrBlurayPower, nullptr},
  {"IR repeat", "IR-Wiederholung", CC_IR, cmdIrRepeat, valIrRepeat},

  // Bad KB
  {"Bad KB", "Bad KB", CC_BADKB, cmdBadKb, nullptr},
  {"Ducky demo", "Ducky-Demo", CC_BADKB, cmdDuckyDemo, nullptr},
  {"Ducky mouse", "Ducky-Maus", CC_BADKB, cmdDuckyMouse, nullptr},

  // Apps
  {"Tools menu", "Werkzeuge", CC_QUICK, cmdTools, nullptr},
  {"Snake", "Snake", CC_APPS, cmdSnake, nullptr},
  {"Dice", "Wuerfel", CC_APPS, cmdDice, nullptr},
  {"Clock", "Uhr", CC_APPS, cmdClock, nullptr},
  {"Flashlight", "Taschenlampe", CC_APPS, cmdFlashlight, nullptr},
  {"Tools menu", "Werkzeuge", CC_APPS, cmdTools, nullptr},
  {"Stopwatch", "Stoppuhr", CC_APPS, cmdStopwatch, nullptr},
  {"Timer", "Timer", CC_APPS, cmdTimer, nullptr},
  {"Password generator", "Passwort-Generator", CC_APPS, cmdPassword, nullptr},
  {"Random / 8-ball", "Zufall / 8-ball", CC_APPS, cmdRandom, nullptr},
  {"Morse SOS", "Morse SOS", CC_APPS, cmdMorse, nullptr},
  {"Unit converter", "Umrechner", CC_APPS, cmdConverter, nullptr},
  {"I2C scan (Grove)", "I2C-Scan (Grove)", CC_APPS, cmdI2C, nullptr},
  {"Bruce tools", "Bruce-Werkzeuge", CC_APPS, cmdBruce, nullptr},
  {"Power dashboard", "Energie-Dashboard", CC_APPS, cmdPowerDash, nullptr},

  // Nyx
  {"Hiss", "Fauch", CC_CAT, cmdHiss, nullptr},
  {"Bite", "Biss", CC_CAT, cmdBite, nullptr},
  {"Happy", "Freude", CC_CAT, cmdHappy, nullptr},
  {"Play ball", "Ball spielen", CC_CAT, cmdPlay, nullptr},
  {"Chase mouse", "Maus jagen", CC_CAT, cmdChase, nullptr},
  {"Sleep animation", "Schlaf-Animation", CC_CAT, cmdCatSleep, nullptr},
  {"Wake", "Aufwecken", CC_CAT, cmdCatWake, nullptr},
  {"Pet", "Streicheln", CC_CAT, cmdPet, nullptr},
  {"Feed", "Fuettern", CC_CAT, cmdFeed, nullptr},
  {"Nyx stats", "Nyx-Werte", CC_CAT, cmdNyxStats, nullptr},
  {"Passport", "Passport", CC_CAT, cmdPassport, nullptr},
  {"Cat play", "Katze spielt", CC_CAT, cmdCatPlay, val_catPlay},
  {"Unlock animations", "Anims freischalten", CC_CAT, cmdUnlock, val_unlockAll},
  {"Cat level", "Katzen-Level", CC_CAT, cmdLevel, valLevel},
  {"Reset XP", "XP zuruecksetzen", CC_CAT, cmdResetXp, nullptr},

  // Display
  {"Theme next", "Thema weiter", CC_DISPLAY, cmdThemeNext, valTheme},
  {"Theme previous", "Thema zurueck", CC_DISPLAY, cmdThemePrev, valTheme},
  {"Brightness +", "Helligkeit +", CC_DISPLAY, cmdBrightUp, valBright},
  {"Brightness -", "Helligkeit -", CC_DISPLAY, cmdBrightDown, valBright},
  {"Menu style", "Menue-Stil", CC_DISPLAY, cmdMenuStyle, valMenuStyle},
  {"Language", "Sprache", CC_DISPLAY, cmdLang, valLang},
  {"Cycle animations", "Anims wechseln", CC_DISPLAY, cmdCycle, val_cycleAnims},
  {"Animation speed", "Anim-Tempo", CC_DISPLAY, cmdAnimSpeed, valAnimSpeed},
  {"Battery percent", "Akku-Prozent", CC_DISPLAY, cmdBatPct, val_showBatPct},
  {"Eco mode", "Eco-Modus", CC_DISPLAY, cmdEco, val_eco},
  {"Screen off", "Bildschirm aus", CC_DISPLAY, cmdScreenOff, nullptr},

  // Power
  {"Auto sleep", "Auto-Sleep", CC_POWER, cmdAutoSleep, valAutoSleep},
  {"Sleep now", "Jetzt schlafen", CC_POWER, cmdSleepNow, nullptr},
  {"Restart", "Neustart", CC_POWER, cmdRestart, nullptr},
  {"Battery info", "Akku-Info", CC_POWER, cmdBatteryInfo, nullptr},

  // System
  {"Main menu", "Hauptmenue", CC_SYSTEM, cmdMain, nullptr},
  {"Settings", "Einstellungen", CC_SYSTEM, cmdSettings, nullptr},
  {"Nyx", "Nyx", CC_SYSTEM, cmdDeepKit, nullptr},
  {"Apps", "Apps", CC_SYSTEM, cmdApps, nullptr},
  {"Wireless", "Funk", CC_SYSTEM, cmdWireless, nullptr},
  {"About", "Ueber", CC_SYSTEM, cmdAbout, nullptr},
  {"Battery info", "Akku-Info", CC_SYSTEM, cmdBatteryInfo, nullptr},
  {"Memory info", "Speicher-Info", CC_SYSTEM, cmdHeapInfo, nullptr},
  {"Storage info", "Speicher", CC_SYSTEM, cmdStorageInfo, nullptr},
  {"MAC address", "MAC-Adresse", CC_SYSTEM, cmdMac, nullptr},
  {"IP address", "IP-Adresse", CC_SYSTEM, cmdIp, nullptr},
  {"Uptime", "Laufzeit", CC_SYSTEM, cmdUptime, nullptr},
  {"Chip info", "Chip-Info", CC_SYSTEM, cmdChip, nullptr},
  {"Flash info", "Flash-Info", CC_SYSTEM, cmdFlash, nullptr},
  {"Save settings", "Einstellungen sichern", CC_SYSTEM, cmdSave, nullptr},
  {"Format storage", "Speicher formatieren", CC_SYSTEM, cmdFormat, nullptr},
  {"Factory reset", "Werksreset", CC_SYSTEM, cmdFactory, nullptr},
};
static const int COMMAND_COUNT = sizeof(COMMANDS) / sizeof(COMMANDS[0]);

static const char* cmdCatName(CmdCat c) {
  switch (c) {
    case CC_QUICK: return T("Quick", "Schnell");
    case CC_WIRELESS: return T("Wireless", "Funk");
    case CC_IR: return T("Infrared", "Infrarot");
    case CC_BADKB: return T("Bad KB", "Bad KB");
    case CC_APPS: return T("Apps", "Apps");
    case CC_CAT: return "Nyx";
    case CC_DISPLAY: return T("Display", "Anzeige");
    case CC_POWER: return T("Power", "Energie");
    case CC_SYSTEM: return T("System", "System");
    default: return T("All commands", "Alle Befehle");
  }
}

static String cmdLabel(int i) {
  const Command& c = COMMANDS[i];
  String s = T(c.en, c.de);
  const char* v = c.value ? c.value() : nullptr;
  if (v && *v) { s += ": "; s += v; }
  return s;
}

static int recentCmd[3] = {-1, -1, -1};
static void runCommand(int i) {
  if (i < 0 || i >= COMMAND_COUNT) return;
  if (recentCmd[0] != i) { recentCmd[2] = recentCmd[1]; recentCmd[1] = recentCmd[0]; recentCmd[0] = i; }
  COMMANDS[i].fn();
}

static void commandList(CmdCat cat) {
  int sel = 0;
  while (true) {
    std::vector<String> labels;
    std::vector<int> map;
    for (int i = 0; i < COMMAND_COUNT; i++) {
      if (cat != CC_COUNT && COMMANDS[i].cat != cat) continue;
      labels.push_back(cmdLabel(i));
      map.push_back(i);
    }
    sel = submenu(cmdCatName(cat), labels, sel);
    if (sel < 0) return;
    runCommand(map[sel]);
  }
}

static void commandsSearch() {
  char q[24] = "";
  if (!textInput(T("Search commands", "Befehle suchen"), q, 20)) return;
  String needle(q);
  if (!needle.length()) return;
  std::vector<String> labels;
  std::vector<int> map;
  for (int i = 0; i < COMMAND_COUNT; i++) {
    String s = cmdLabel(i);
    if (dk::containsCI(s.c_str(), needle.c_str())) { labels.push_back(s); map.push_back(i); }
  }
  if (labels.empty()) { popup(T("No match", "Kein Treffer"), q); return; }
  int sel = submenu(T("Results", "Treffer"), labels);
  if (sel >= 0) runCommand(map[sel]);
}

static void commandsMenu() {
  int sel = 0;
  while (true) {
    std::vector<String> items;
    std::vector<int> map;
    for (int r = 0; r < 3; r++) {
      int i = recentCmd[r];
      if (i < 0 || i >= COMMAND_COUNT) continue;
      items.push_back(String("* ") + cmdLabel(i));
      map.push_back(i);
    }
    items.push_back(T("Search...", "Suchen...")); map.push_back(-200);
    for (int c = 0; c < CC_COUNT; c++) { items.push_back(cmdCatName((CmdCat)c)); map.push_back(-1 - c); }
    items.push_back(T("All commands", "Alle Befehle")); map.push_back(-100);
    sel = submenu(T("Commands", "Befehle"), items, sel);
    if (sel < 0) return;
    int m = map[sel];
    if (m >= 0) runCommand(m);
    else if (m == -200) commandsSearch();
    else if (m == -100) commandList(CC_COUNT);
    else commandList((CmdCat)(-1 - m));
  }
}
