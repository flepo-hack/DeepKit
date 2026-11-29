// DeepKit input, settings and power management.
// Buttons: front (M5) short = OK, long = Back; side short = Down, long = Up.
#pragma once
#include <M5Unified.h>
#include <Preferences.h>
#include <WiFi.h>
#include <esp_sleep.h>
#include <driver/rtc_io.h>

enum Key { KeyNone, KeyUp, KeyDown, KeyOk, KeyBack };

struct Settings {
  int theme = 0;
  int brightness = 3;        // 1..5
  int timeoutIdx = 2;        // 0=off,1=15s,2=30s,3=60s,4=120s (display dim)
  int autoSleepIdx = 2;      // 0=off,1=15s,2=30s,3=60s,4=120s (true deep sleep)
  bool cycleAnims = true;
  int animSpeed = 2;         // 1..4 (2 = normal)
  int levelOverride = 0;     // 0 = real level
  bool unlockAll = false;
  bool sound = true;
  bool showBatPct = true;
  bool catPlay = false;      // ball / mouse play on the home screen
  int ecoLevel = 1;          // 0=off, 1=balanced, 2=max, 3=ultra
  int irRepeat = 1;
  int kbLayout = -1;
  bool kbBle = false;
  int menuStyle = 1;         // 0 = DSi carousel, 1 = list (Flipper-style default)
  int lang = 0;              // 0 = English, 1 = Deutsch
  char name[16] = "Stick";
  uint32_t xp = 0;
  uint8_t hunger = 80, energy = 80, mood = 80;
};
static Settings S;
static Preferences prefs;

static void settingsLoad() {
  prefs.begin("mntm", true);
  S.theme = prefs.getInt("theme", 0);
  S.brightness = prefs.getInt("bright", 3);
  S.timeoutIdx = prefs.getInt("tmo", 2);
  S.autoSleepIdx = prefs.getInt("slp", 2);
  S.cycleAnims = prefs.getBool("cycle", true);
  S.animSpeed = prefs.getInt("aspd", 2);
  S.levelOverride = prefs.getInt("lvlo", 0);
  S.unlockAll = prefs.getBool("unlock", false);
  S.sound = prefs.getBool("snd", true);
  S.showBatPct = prefs.getBool("batp", true);
  S.catPlay = prefs.getBool("play", false);
  S.ecoLevel = prefs.getInt("ecol", prefs.getBool("eco", true) ? 1 : 0);
  if (S.ecoLevel < 0 || S.ecoLevel > 3) S.ecoLevel = 1;
  S.irRepeat = prefs.getInt("irrep", 1);
  S.kbLayout = prefs.getInt("kbl", -1);
  S.kbBle = prefs.getBool("kbble", false);
  S.menuStyle = prefs.getInt("mstyle", 1);
  S.lang = prefs.getInt("lang", 0);
  prefs.getString("name", S.name, sizeof(S.name));
  if (!S.name[0]) strcpy(S.name, "Stick");
  S.xp = prefs.getUInt("xp", 0);
  S.hunger = prefs.getUChar("hng", 80);
  S.energy = prefs.getUChar("nrg", 80);
  S.mood = prefs.getUChar("mood", 80);
  prefs.end();
}
static void settingsSave() {
  prefs.begin("mntm", false);
  prefs.putInt("theme", S.theme); prefs.putInt("bright", S.brightness); prefs.putInt("tmo", S.timeoutIdx);
  prefs.putInt("slp", S.autoSleepIdx);
  prefs.putBool("cycle", S.cycleAnims); prefs.putInt("aspd", S.animSpeed); prefs.putInt("lvlo", S.levelOverride);
  prefs.putBool("unlock", S.unlockAll); prefs.putBool("snd", S.sound); prefs.putBool("batp", S.showBatPct);
  prefs.putBool("play", S.catPlay);
  prefs.putInt("ecol", S.ecoLevel); prefs.putBool("eco", S.ecoLevel > 0);
  prefs.putInt("irrep", S.irRepeat); prefs.putInt("kbl", S.kbLayout); prefs.putBool("kbble", S.kbBle);
  prefs.putInt("mstyle", S.menuStyle);
  prefs.putInt("lang", S.lang);
  prefs.putString("name", S.name); prefs.putUInt("xp", S.xp);
  prefs.putUChar("hng", S.hunger); prefs.putUChar("nrg", S.energy); prefs.putUChar("mood", S.mood);
  prefs.end();
}

// English (default) or German, depending on S.lang.
static inline const char* T(const char* en, const char* de) { return S.lang ? de : en; }

static inline bool ecoOn() { return S.ecoLevel > 0; }
static inline uint32_t ecoIdleMs() { return dk::ecoIdleMs(S.ecoLevel); }
static inline const char* ecoName() {
  switch (S.ecoLevel) {
    case 1: return T("Balanced", "Ausgeglichen");
    case 2: return T("Max", "Max");
    case 3: return T("Ultra", "Ultra");
    default: return T("Off", "Aus");
  }
}

static const uint8_t BRIGHT_LV[] = {0, 20, 50, 90, 150, 255};
static const uint32_t TIMEOUT_MS[] = {0, 15000, 30000, 60000, 120000};
static const uint32_t AUTO_SLEEP_MS[] = {0, 15000, 30000, 60000, 120000};

static uint32_t lastInput = 0;
static bool screenOff = false;
static bool forceRedraw = false;

// CPU scaling: 80 MHz for radios/UI work, 40 MHz while the home screen idles.
static void powerActive() { if (getCpuFrequencyMhz() < 80) setCpuFrequencyMhz(80); }
static void powerIdle()   { if (getCpuFrequencyMhz() > 40) setCpuFrequencyMhz(40); }

static void beep(int f = 2000, int ms = 15) {
  if (S.sound) M5.Speaker.tone(f, ms);
}
static void applyBrightness() { M5.Display.setBrightness(BRIGHT_LV[constrain(S.brightness, 1, 5)]); }

static void screenOffNow() {
  if (screenOff) return;
  screenOff = true;
  M5.Display.setBrightness(0);
  M5.Display.sleep();
}
static void wakeScreen() {
  lastInput = millis();
  powerActive();
  if (screenOff) {
    screenOff = false;
    M5.Display.wakeup();
    applyBrightness();
    forceRedraw = true;
  }
}
static void keepAwake() { lastInput = millis(); }

// True sleep: PMIC power-off (near-zero draw). On USB, where power-off can
// return, fall back to ESP deep sleep that wakes on either button. The device
// reboots on wake, like Flipper's power-off.
static void deepSleepNow() {
  settingsSave();
  M5.Display.setBrightness(0);
  M5.Display.sleep();
  M5.Speaker.stop();
  M5.Power.setExtOutput(false);
  WiFi.mode(WIFI_OFF);
  delay(80);

  M5.Power.powerOff();  // cuts the rails on battery; returns when USB keeps it alive

  // Fallback: wake on front (GPIO11) or side (GPIO12) button.
  const uint64_t mask = (1ULL << 11) | (1ULL << 12);
  if (rtc_gpio_is_valid_gpio(GPIO_NUM_11)) {
    rtc_gpio_pullup_en(GPIO_NUM_11);
    rtc_gpio_pulldown_dis(GPIO_NUM_11);
  }
  if (rtc_gpio_is_valid_gpio(GPIO_NUM_12)) {
    rtc_gpio_pullup_en(GPIO_NUM_12);
    rtc_gpio_pulldown_dis(GPIO_NUM_12);
  }
  esp_sleep_enable_ext1_wakeup(mask, ESP_EXT1_WAKEUP_ANY_LOW);
  esp_sleep_enable_timer_wakeup(300ULL * 1000000ULL);  // safety net
  esp_deep_sleep_start();
}

// Non-blocking: enters sleep after the configured idle period.
static void autoSleepTick() {
  uint32_t to = dk::autoSleepMs(S.autoSleepIdx, AUTO_SLEEP_MS, 5);
  bool charging = M5.Power.isCharging() == m5::Power_Class::is_charging;
  if (dk::shouldAutoSleep(millis() - lastInput, to, charging)) deepSleepNow();
}

static void settingsReset() {
  prefs.begin("mntm", false);
  prefs.clear();
  prefs.end();
}

// Returns a key event (non-blocking).
static Key readKey() {
  M5.update();
  Key k = KeyNone;
  if (M5.BtnA.wasHold() || M5.BtnB.wasHold()) k = KeyBack;
  else if (M5.BtnA.wasClicked()) k = KeyOk;
  else if (M5.BtnB.wasClicked()) k = KeyDown;

  if (k != KeyNone) {
    if (screenOff) { wakeScreen(); return KeyNone; }  // first press only wakes
    powerActive();
    lastInput = millis();
  } else if (M5.BtnA.isPressed() || M5.BtnB.isPressed()) {
    if (screenOff) wakeScreen();
  }
  uint32_t to = TIMEOUT_MS[constrain(S.timeoutIdx, 0, 4)];
  if (to && S.ecoLevel >= 3 && to > 10000) to = 10000;
  else if (to && S.ecoLevel == 2 && to > 15000) to = 15000;
  if (to && !screenOff && millis() - lastInput > to) screenOffNow();
  autoSleepTick();
  return k;
}
static void waitRelease() {
  while (M5.BtnA.isPressed() || M5.BtnB.isPressed()) { M5.update(); keepAwake(); delay(5); }
}
