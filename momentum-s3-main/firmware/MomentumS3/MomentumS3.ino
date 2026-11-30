// =====================================================================
//  DeepKit BIOS 5.2 - M5StickS3 (ESP32-S3, 8 MB) firmware
//  Flipper-Class toolkit in the spirit of Momentum-Firmware (GPL-3.0):
//   - DeepKit home screen with "Nyx", the black cat mascot (blue eyes,
//     hiss + bite animations, tamagotchi-style XP/levels, optional play)
//   - Infrared universal remotes + learning
//   - Bad KB (DuckyScript over USB or BLE HID)
//   - Wireless: Bad Portal, Wi-Fi/BLE spam, scanners, web file manager
//   - Deep sleep after a configurable idle time (near-zero draw)
//  No Sub-GHz / NFC / RFID / iButton / GPIO (hardware not present).
//  Buttons: M5 short = OK, M5 long = Back, side short = Down, side long = Up.
// =====================================================================
#include <M5Unified.h>
#include <LittleFS.h>
#include <vector>
#include <algorithm>
#include "gui.h"
#include "input.h"
#include "views.h"
#include "desktop.h"
#include "app_infrared.h"
#include "app_badkb.h"
#include "app_tools.h"
#include "app_wireless.h"
#include "app_portal.h"
#include "commands.h"
#include "app_bruce.h"
#include "gen_boot.h"

#define FW_VERSION "DeepKit BIOS 5.2"

// ---------------------------------------------------------------- boot animation
static uint16_t bootLine[BOOT_W];

static void blitBoot(const BootFrame& f) {
  const uint8_t* p = f.rle;
  const uint8_t* end = p + f.len;
  int px = 0, row = 0;
  M5.Display.startWrite();
  while (p + 1 < end && row < BOOT_H) {
    int cnt = *p++;
    int idx = *p++ & 0xF;
    uint16_t col = BOOT_PAL565[idx];
    while (cnt-- && row < BOOT_H) {
      bootLine[px++] = col;
      if (px == BOOT_W) {
        M5.Display.pushImage(0, row, BOOT_W, 1, bootLine);
        px = 0;
        row++;
      }
    }
  }
  M5.Display.endWrite();
}

// Nyx in a box -> jump -> stretch -> Nyx card.  Any button skips.
static void bootScreen() {
  for (int i = 0; i < BOOT_FRAME_COUNT; i++) {
    M5.update();
    if (M5.BtnA.isPressed() || M5.BtnB.isPressed()) break;
    blitBoot(BOOT_FRAMES[i]);
    if (i == 0) beep(1500, 22);
    if (i == 4) beep(2000, 22);
    if (i == 7) beep(2600, 26);
    if (i == 12) { beep(3000, 30); delay(35); beep(3800, 40); }
    delay(i < 12 ? 95 : 150);
  }
  if (BOOT_FRAME_COUNT == 1) {
    // Static BIOS splash: keep the operator image clean and readable.
    delay(1800);
  } else {
    delay(450);
    M5.Display.setTextFont(1);
    M5.Display.setTextSize(1);
    M5.Display.setTextDatum(textdatum_t::middle_center);
    M5.Display.setTextColor(DK_DIM, DK_BG);
    M5.Display.drawString("HOLD M5: COMMANDS", 120, 128);
    delay(300);
  }
  M5.Display.fillScreen(DK_BG);
}

// ---------------------------------------------------------------- Momentum app
static void appMomentum() {
  std::vector<VarItem> v = {
    {T("Language", "Sprache"), [] { return String(S.lang ? "Deutsch" : "English"); }, [](int) { S.lang ^= 1; }},
    {T("Menu Style", "Menue-Stil"), [] { return String(S.menuStyle == 0 ? "DSi" : T("List", "Liste")); }, [](int) { S.menuStyle ^= 1; }},
    {T("Color Theme", "Farb-Thema"), [] { return String(THEMES[S.theme].name); }, [](int) { S.theme = (S.theme + 1) % THEME_COUNT; cv.setTheme(S.theme); }},
    {T("Cycle Animations", "Animationen wechseln"), [] { return String(S.cycleAnims ? "ON" : "OFF"); }, [](int) { S.cycleAnims = !S.cycleAnims; }},
    {T("Anim Speed", "Anim-Tempo"), [] { const char* n[] = {"", T("Slow", "Langsam"), "Normal", T("Fast", "Schnell"), "Turbo"}; return String(n[constrain(S.animSpeed, 1, 4)]); }, [](int) { S.animSpeed = S.animSpeed % 4 + 1; }},
    {T("Cat Level", "Katzen-Level"), [] { return S.levelOverride ? String(S.levelOverride) : String(T("Real (", "Echt (")) + levelFromXp(S.xp) + ")"; }, [](int) { S.levelOverride = (S.levelOverride + 1) % 31; anim.reset(); }},
    {T("Unlock All Anims", "Alle Anims frei"), [] { return String(S.unlockAll ? "ON" : "OFF"); }, [](int) { S.unlockAll = !S.unlockAll; anim.reset(); }},
    {T("Battery Percent", "Akku-Prozent"), [] { return String(S.showBatPct ? "ON" : "OFF"); }, [](int) { S.showBatPct = !S.showBatPct; }},
    {T("Device Name", "Geraete-Name"), [] { return String(S.name); }, [](int) { char b[16]; strlcpy(b, S.name, sizeof b); if (textInput(T("Device name", "Geraete-Name"), b, 12)) strlcpy(S.name, b, sizeof S.name); }},
    {T("Nyx stats", "Nyx-Werte"), [] { return String(""); }, [](int) { nyxStats(); }},
  };
  varItemList("Nyx", v);
}

// ---------------------------------------------------------------- settings
static void aboutScreen() {
  int page = 0;
  waitRelease();
  while (true) {
    Key k = readKey();
    if (k == KeyBack) return;
    if (k == KeyOk || k == KeyDown) page = (page + 1) % 2;
    cv.clear();
    cv.setFont(FontPrimary);
    if (page == 0) {
      cv.drawStr(2, 16, "Nyx");
      cv.setFont(FontSecondary);
      cv.drawStr(2, 30, FW_VERSION);
      cv.drawStr(2, 40, T("Flipper-class toolkit", "Flipper-Klasse Toolkit"));
      cv.drawStr(2, 50, "Momentum / Flipper Zero (GPL-3.0)");
      cv.drawStr(2, 60, T("Mascot: Nyx the cat", "Maskottchen: Nyx"));
    } else {
      cv.drawStr(2, 10, T("Device", "Geraet"));
      cv.setFont(FontSecondary);
      char b[48];
      snprintf(b, sizeof b, "Battery: %d%%  %.2fV", (int)M5.Power.getBatteryLevel(), M5.Power.getBatteryVoltage() / 1000.0f); cv.drawStr(2, 22, b);
      snprintf(b, sizeof b, "Heap: %lu KB  PSRAM: %lu KB", (unsigned long)(ESP.getFreeHeap() / 1024), (unsigned long)(ESP.getFreePsram() / 1024)); cv.drawStr(2, 32, b);
      snprintf(b, sizeof b, T("Storage: %lu / %lu KB", "Speicher: %lu / %lu KB"), (unsigned long)(LittleFS.usedBytes() / 1024), (unsigned long)(LittleFS.totalBytes() / 1024)); cv.drawStr(2, 42, b);
      snprintf(b, sizeof b, "Flash: %lu KB   Cmds: %d", (unsigned long)(ESP.getSketchSize() / 1024), COMMAND_COUNT); cv.drawStr(2, 52, b);
      snprintf(b, sizeof b, "Level %d   CPU %lu MHz", curLevel(), (unsigned long)getCpuFrequencyMhz()); cv.drawStr(2, 62, b);
    }
    el_button_center(T("More", "Mehr"));
    cv.flush();
    delay(60);
  }
}

static void appSettings() {
  int sel = 0;
  while (true) {
    sel = submenu(T("Settings", "Einstellungen"), {
      T("Display & Sound", "Anzeige & Ton"), T("Power", "Energie"), "Passport",
      T("Storage", "Speicher"), T("About", "Ueber"), T("Restart", "Neustart")
    }, sel);
    if (sel < 0) return;
    if (sel == 0) {
      std::vector<VarItem> v = {
        {T("Brightness", "Helligkeit"), [] { return String(S.brightness * 20) + "%"; }, [](int) { S.brightness = S.brightness % 5 + 1; applyBrightness(); }},
        {T("Screen Timeout", "Bildschirm aus"), [] { const char* n[] = {T("Never", "Nie"), "15s", "30s", "60s", "120s"}; return String(n[constrain(S.timeoutIdx, 0, 4)]); }, [](int) { S.timeoutIdx = (S.timeoutIdx + 1) % 5; }},
        {T("Sound", "Ton"), [] { return String(S.sound ? "ON" : "OFF"); }, [](int) { S.sound = !S.sound; if (!S.sound) M5.Speaker.stop(); }},
      };
      varItemList(T("Display", "Anzeige"), v);
    }
    if (sel == 1) {
      std::vector<VarItem> v = {
        {T("Auto Sleep", "Auto-Sleep"), [] { const char* n[] = {T("Off", "Aus"), "15s", "30s", "60s", "120s"}; return String(n[constrain(S.autoSleepIdx, 0, 4)]); }, [](int) { S.autoSleepIdx = (S.autoSleepIdx + 1) % 5; }},
        {T("Cat Play", "Katze spielt"), [] { return String(S.catPlay ? "ON" : "OFF"); }, [](int) { S.catPlay = !S.catPlay; }},
        {T("Eco Level", "Eco-Stufe"), [] { return String(ecoName()); }, [](int) { S.ecoLevel = (S.ecoLevel + 1) % 4; if (S.ecoLevel) powerIdle(); else powerActive(); }},
        {T("Sleep Now", "Jetzt schlafen"), [] { return String(""); }, [](int) { deepSleepNow(); }},
      };
      varItemList(T("Power", "Energie"), v);
    }
    if (sel == 2) passport();
    if (sel == 3) {
      char b[48]; snprintf(b, sizeof b, T("Used %u of %u KB", "%u von %u KB belegt"), LittleFS.usedBytes() / 1024, LittleFS.totalBytes() / 1024);
      int c = submenu(b, {T("Format storage", "Speicher formatieren"), T("Reset XP / Level", "XP / Level zuruecksetzen")});
      if (c == 0 && dialogYesNo(T("Format storage?", "Formatieren?"), T("Deletes all saved remotes,\nBad KB scripts and portal\ncaptures.", "Loescht alle Fernbedienungen,\nBad-KB-Skripte und Portal-\nDaten."), T("Cancel", "Abbrechen"), T("Format", "Formatieren"))) {
        LittleFS.format(); popup(T("Done", "Fertig"), T("Storage formatted", "Speicher formatiert"));
      }
      if (c == 1 && dialogYesNo(T("Reset XP?", "XP zuruecksetzen?"), T("Nyx goes back to level 1.", "Nyx faellt zurueck auf\nLevel 1."), T("Cancel", "Abbrechen"), T("Reset", "Reset"))) { S.xp = 0; settingsSave(); anim.reset(); }
    }
    if (sel == 4) aboutScreen();
    if (sel == 5 && dialogYesNo(T("Restart?", "Neustart?"), T("The stick restarts now.", "Der Stick startet neu."), T("Cancel", "Abbrechen"), T("Restart", "Neustart"))) ESP.restart();
  }
}

// ---------------------------------------------------------------- main menu
struct MainItem { const char* name; const Icon* icon; void (*fn)(); };

static void appWireless() {
  int sel = 0;
  while (true) {
    sel = submenu(T("Wireless", "Funk"), {
      T("Bad Portal", "Bad Portal"), T("WiFi Spam", "WLAN-Spam"), T("BLE Spam", "BLE-Spam"),
      T("WiFi Scanner", "WLAN-Scanner"), T("BLE Scanner", "BLE-Scanner"), T("Web Files", "Web-Dateien"),
    }, sel);
    if (sel < 0) return;
    switch (sel) {
      case 0: appBadPortal(); break;
      case 1: appWifiSpam(); break;
      case 2: appBleSpam(); break;
      case 3: appWifiScan(); break;
      case 4: appBleScan(); break;
      case 5: appWebFiles(); break;
    }
  }
}

static const MainItem MAIN_ITEMS[] = {
  {"Commands", &A_Momentum_14, commandsMenu},
  {"Infrared", &A_Infrared_14, appInfrared},
  {"Bad KB", &A_BadUsb_14, appBadKb},
  {"Wireless", &A_Sub1ghz_14, appWireless},
  {"Bruce", &A_Plugins_14, appBruce},
  {"Apps", &A_Plugins_14, appApps},
  {"Tools", &A_Plugins_14, appTools},
  {"Nyx", &I_CC_Momentum_16x16, appMomentum},
  {"Settings", &A_Settings_14, appSettings},
};
static const int MAIN_COUNT = sizeof(MAIN_ITEMS) / sizeof(MAIN_ITEMS[0]);
static int mainPos = 0;

static const char* mainName(const char* n) {
  if (!strcmp(n, "Commands")) return T("Commands", "Befehle");
  if (!strcmp(n, "Infrared")) return T("Infrared", "Infrarot");
  if (!strcmp(n, "Wireless")) return T("Wireless", "Funk");
  if (!strcmp(n, "Bruce")) return "Bruce";
  if (!strcmp(n, "Nyx")) return "Nyx";
  if (!strcmp(n, "Settings")) return T("Settings", "Einstellungen");
  if (!strcmp(n, "Tools")) return T("Tools", "Werkzeuge");
  return n;
}

static void mainMenu() {
  uint32_t lastDraw = 0;
  bool dirty = true;
  waitRelease();
  while (true) {
    Key k = readKey();
    if (k == KeyDown) { mainPos = (mainPos + 1) % MAIN_COUNT; beep(3000, 5); dirty = true; }
    if (k == KeyUp) { mainPos = (mainPos + MAIN_COUNT - 1) % MAIN_COUNT; beep(3000, 5); dirty = true; }
    if (k == KeyBack) return;
    if (k == KeyOk) { beep(); MAIN_ITEMS[mainPos].fn(); waitRelease(); dirty = true; M5.Display.fillScreen(DK_BG); }
    // Animated icons need ~16 fps; otherwise idle without repainting.
    if (!dirty && millis() - lastDraw < 60) { delay(5); continue; }
    lastDraw = millis(); dirty = false;
    cv.clear();
    if (S.menuStyle == 0) {
      for (int i = -2; i <= 2; i++) {
        int sp = (mainPos + MAIN_COUNT * 2 + i) % MAIN_COUNT;
        const MainItem& it = MAIN_ITEMS[sp];
        int width = 24, height = 26, px = 64, py = 40;
        if (i == 0) {
          width += 6; height += 4;
          el_bold_rounded_frame(px - width / 2, py - height / 2, width, height + 5);
          cv.setFont(FontBatteryPercent);
          cv.drawStrAligned(px - 9, py + height / 2 + 1, AlignCenter, AlignBottom, "S");
          cv.drawStrAligned(px, py + height / 2 + 1, AlignCenter, AlignBottom, "TAR");
          cv.drawStrAligned(px + 9, py + height / 2 + 1, AlignCenter, AlignBottom, "T");
          cv.drawRFrame(0, 0, 128, 18, 3);
          drawMenuBattery(104, 5, false);
          cv.drawLine(60, 18, 64, 26);
          cv.drawLine(64, 26, 68, 18);
          cv.setColor(ColorWhite);
          cv.drawLine(60, 17, 68, 17);
          cv.drawBox(62, 21, 5, 2);
          cv.setColor(ColorBlack);
          cv.setFont(FontPrimary);
          cv.drawStrAligned(px, py - height / 2 - 6, AlignCenter, AlignBottom, mainName(it.name));
        } else {
          px += (width + 6) * i;
          py += 2;
          el_slightly_rounded_frame(px - width / 2, py - height / 2, width, height);
        }
        const Icon* ic = it.icon;
        if (i == 0) cv.drawIconAnim(px - 7, py - 7, ic); else cv.drawIcon(px - 7, py - 7, ic, 0);
      }
      el_scrollbar_horizontal(0, 64, 128, mainPos, MAIN_COUNT);
      cv.flush();
      continue;
    }
    for (int i = 0; i < 3; i++) {
      cv.setFont(i == 1 ? FontPrimary : FontSecondary);
      int sp = (mainPos + MAIN_COUNT + i - 1) % MAIN_COUNT;
      const MainItem& it = MAIN_ITEMS[sp];
      const Icon* ic = it.icon;
      int ix = 4 + (14 - ic->w) / 2, iy = 3 + 22 * i + (14 - ic->h) / 2;
      if (i == 1) cv.drawIconAnim(ix, iy, ic); else cv.drawIcon(ix, iy, ic, 0);
      cv.drawStr(22, 14 + 22 * i, mainName(it.name));
    }
    el_frame(0, 21, 128 - 5, 21);
    el_scrollbar(mainPos, MAIN_COUNT);
    drawMenuBattery(104, 2, false);
    cv.flush();
  }
}

// ---------------------------------------------------------------- lifecycle
void setup() {
  auto cfg = M5.config();
  M5.begin(cfg);
  setCpuFrequencyMhz(80);          // plenty for UI + Wi-Fi; much cooler than 240
  M5.Imu.sleep();                  // DeepKit does not use the IMU
  M5.Power.setExtOutput(false);    // Grove 5 V rail off until an IR tool needs it
  M5.BtnA.setHoldThresh(550);
  M5.BtnB.setHoldThresh(450);
  settingsLoad();
  M5.Speaker.setVolume(70);
  applyBrightness();
  bootScreen();
  cv.begin();
  cv.setTheme(S.theme);
  if (!LittleFS.begin(true)) { /* formatted on first boot */ }
  randomSeed(esp_random());
  rtcToSystem();
  lastInput = millis();
}

void loop() { desktop(); }
