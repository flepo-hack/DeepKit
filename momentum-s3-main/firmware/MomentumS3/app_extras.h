// DeepKit extra tools: stopwatch, timer, password, random, Morse, converter,
// Grove I2C scan and a live power dashboard.  All pure local code.
#pragma once
#include "views.h"
#include "desktop.h"

// ---------------------------------------------------------------- stopwatch
static void appStopwatch() {
  uint32_t start = 0, elapsed = 0;
  bool run = false;
  waitRelease();
  while (true) {
    Key k = readKey();
    if (k == KeyBack) break;
    if (k == KeyOk) {
      if (run) { elapsed += millis() - start; run = false; }
      else { start = millis(); run = true; }
      beep(2600, 15);
    }
    if (k == KeyDown) { elapsed = 0; run = false; beep(2000, 25); }
    if (run) keepAwake();
    uint32_t ms = elapsed + (run ? millis() - start : 0);
    char b[24];
    snprintf(b, sizeof b, "%02lu:%02lu.%02lu", (unsigned long)(ms / 60000),
             (unsigned long)((ms / 1000) % 60), (unsigned long)((ms % 1000) / 10));
    cv.clear();
    cv.setFont(FontPrimary);
    cv.drawStr(2, 8, T("Stopwatch", "Stoppuhr"));
    cv.setFont(FontBigNumbers);
    cv.drawStrAligned(64, 32, AlignCenter, AlignCenter, b);
    cv.setFont(FontSecondary);
    cv.drawStrAligned(64, 50, AlignCenter, AlignCenter,
                      run ? T("OK stop   Down reset", "OK Stop   Runter Reset")
                          : T("OK start  Down reset", "OK Start  Runter Reset"));
    cv.flush();
    delay(20);
  }
}

// ---------------------------------------------------------------- timer
static void appTimer() {
  static const int mins[] = {1, 5, 10, 15, 30, 60};
  int mi = 1;
  bool run = false;
  uint32_t endAt = 0, remain = mins[mi] * 60000UL;
  waitRelease();
  while (true) {
    Key k = readKey();
    if (k == KeyBack) break;
    if (k == KeyUp && !run) { mi = (mi + 1) % 6; remain = mins[mi] * 60000UL; beep(3000, 8); }
    if (k == KeyDown && !run) { mi = (mi + 5) % 6; remain = mins[mi] * 60000UL; beep(3000, 8); }
    if (k == KeyOk) {
      if (run) { remain = endAt > millis() ? endAt - millis() : 0; run = false; }
      else { endAt = millis() + remain; run = true; }
      beep(2600, 15);
    }
    if (run) {
      keepAwake();
      uint32_t now = millis();
      remain = now >= endAt ? 0 : endAt - now;
      if (remain == 0) {
        run = false;
        beep(4200, 250);
        popup(T("Timer", "Timer"), T("Time!", "Zeit!"));
      }
    }
    char b[16];
    snprintf(b, sizeof b, "%02lu:%02lu", (unsigned long)(remain / 60000),
             (unsigned long)((remain / 1000) % 60));
    cv.clear();
    cv.setFont(FontPrimary);
    cv.drawStr(2, 8, T("Timer", "Timer"));
    cv.setFont(FontBigNumbers);
    cv.drawStrAligned(64, 32, AlignCenter, AlignCenter, b);
    cv.setFont(FontSecondary);
    char u[24];
    snprintf(u, sizeof u, "%d min", mins[mi]);
    cv.drawStrAligned(64, 48, AlignCenter, AlignCenter, u);
    cv.drawStrAligned(64, 58, AlignCenter, AlignCenter,
                      run ? T("OK pause  Back exit", "OK Pause  Back raus")
                          : T("OK start  Up/Down set", "OK Start  Hoch/Runter"));
    cv.flush();
    delay(25);
  }
}

// ---------------------------------------------------------------- password
static void appPassword() {
  static const char* sets[] = {
    "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789",
    "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789!@#$%^&*-_=+",
    "0123456789ABCDEF",
  };
  int len = 16, set = 1;
  char pw[33];
  auto gen = [&]() {
    const char* cs = sets[set];
    int n = strlen(cs);
    for (int i = 0; i < len; i++) pw[i] = cs[esp_random() % n];
    pw[len] = 0;
  };
  gen();
  waitRelease();
  while (true) {
    Key k = readKey();
    if (k == KeyBack) break;
    if (k == KeyOk) { gen(); beep(2600, 10); }
    if (k == KeyDown) { len = len == 8 ? 12 : len == 12 ? 16 : len == 16 ? 24 : 8; gen(); }
    if (k == KeyUp) { set = (set + 1) % 3; gen(); }
    cv.clear();
    cv.setFont(FontPrimary);
    cv.drawStr(2, 8, T("Password", "Passwort"));
    cv.setFont(FontSecondary);
    char b[40];
    snprintf(b, sizeof b, "%d chars  set %d", len, set + 1);
    cv.drawStr(2, 19, b);
    cv.setFont(FontSecondary);
    for (int i = 0; i < len; i += 16) {
      char line[17];
      int n = min(16, len - i);
      memcpy(line, pw + i, n); line[n] = 0;
      cv.drawStr(2, 31 + (i / 16) * 11, line);
    }
    cv.setFont(FontSecondary);
    cv.drawStr(2, 57, T("OK new  Down len  Up set", "OK neu  Runter Laenge  Hoch Satz"));
    cv.flush();
    delay(20);
  }
}

// ---------------------------------------------------------------- random
static void appRandom() {
  static const char* answers[] = {
    "Yes.", "No.", "Maybe.", "Definitely.", "Never.", "Ask again.", "Soon.", "Not today.",
  };
  int mode = 0;  // 0 coin, 1 dice, 2 magic 8-ball
  int value = 0;
  waitRelease();
  while (true) {
    Key k = readKey();
    if (k == KeyBack) break;
    if (k == KeyDown) { mode = (mode + 1) % 3; value = 0; beep(3000, 8); }
    if (k == KeyOk) {
      if (mode == 0) value = esp_random() & 1;
      else if (mode == 1) value = esp_random() % 6 + 1;
      else value = esp_random() % 8;
      beep(2800, 20);
    }
    cv.clear();
    cv.setFont(FontPrimary);
    cv.drawStr(2, 8, T("Random", "Zufall"));
    cv.setFont(FontSecondary);
    const char* title = mode == 0 ? T("Coin", "Muenze") : mode == 1 ? T("Dice", "Wuerfel") : "Magic 8-ball";
    cv.drawStr(2, 20, title);
    cv.setFont(FontBigNumbers);
    char b[24];
    if (mode == 0) snprintf(b, sizeof b, "%s", value ? "TAIL" : "HEAD");
    else if (mode == 1) snprintf(b, sizeof b, "%d", value);
    else snprintf(b, sizeof b, "%s", answers[value]);
    cv.drawStrAligned(64, 34, AlignCenter, AlignCenter, b);
    cv.setFont(FontSecondary);
    cv.drawStr(2, 57, T("OK roll  Down mode", "OK rollen  Runter Modus"));
    cv.flush();
    delay(20);
  }
}

// ---------------------------------------------------------------- Morse
static void appMorse() {
  const char* pat = "...---...";
  waitRelease();
  while (true) {
    Key k = readKey();
    if (k == KeyBack) break;
    cv.clear();
    cv.setFont(FontPrimary);
    cv.drawStr(2, 8, T("Morse SOS", "Morse SOS"));
    cv.setFont(FontBigNumbers);
    cv.drawStrAligned(64, 32, AlignCenter, AlignCenter, "SOS");
    cv.setFont(FontSecondary);
    cv.drawStrAligned(64, 52, AlignCenter, AlignCenter, T("Blinking...", "Blinkt..."));
    cv.flush();
    for (int i = 0; pat[i]; i++) {
      bool dash = pat[i] == '-';
      M5.Display.fillScreen(dash ? DK_WHITE : DK_FG);
      beep(dash ? 2400 : 3200, dash ? 320 : 110);
      delay(dash ? 320 : 110);
      M5.Display.fillScreen(DK_BG);
      delay(110);
      M5.update();
      if (M5.BtnB.wasClicked() || M5.BtnA.wasHold()) return;
    }
    delay(900);
  }
}

// ---------------------------------------------------------------- converter
static void appConverter() {
  int mode = 0;  // 0 cm/in, 1 kg/lb, 2 C/F
  float v = 10.0f;
  waitRelease();
  while (true) {
    Key k = readKey();
    if (k == KeyBack) break;
    if (k == KeyUp) { v += 1.0f; beep(3000, 6); }
    if (k == KeyDown) { v = max(0.0f, v - 1.0f); beep(3000, 6); }
    if (k == KeyOk) { mode = (mode + 1) % 3; beep(2600, 12); }
    float r = mode == 0 ? v / 2.54f : mode == 1 ? v * 2.20462f : v * 9.0f / 5.0f + 32.0f;
    const char* a = mode == 0 ? "cm" : mode == 1 ? "kg" : "C";
    const char* b = mode == 0 ? "in" : mode == 1 ? "lb" : "F";
    cv.clear();
    cv.setFont(FontPrimary);
    cv.drawStr(2, 8, T("Converter", "Umrechner"));
    cv.setFont(FontSecondary);
    char s[32];
    snprintf(s, sizeof s, "%.1f %s", v, a);
    cv.drawStr(2, 22, s);
    cv.setFont(FontBigNumbers);
    snprintf(s, sizeof s, "%.2f %s", r, b);
    cv.drawStrAligned(64, 38, AlignCenter, AlignCenter, s);
    cv.setFont(FontSecondary);
    cv.drawStr(2, 57, T("Up/Down value  OK unit", "Hoch/Runter Wert  OK Einheit"));
    cv.flush();
    delay(20);
  }
}

// ---------------------------------------------------------------- I2C scan
static void appI2C() {
  waitRelease();
  while (true) {
    Key k = readKey();
    if (k == KeyBack) break;
    uint8_t found[16];
    int n = 0;
    M5.Ex_I2C.begin();
    for (uint8_t a = 1; a < 127 && n < 16; a++) {
      bool ok = M5.Ex_I2C.start(a, false, 100000);
      M5.Ex_I2C.stop();
      if (ok) found[n++] = a;
    }
    cv.clear();
    cv.setFont(FontPrimary);
    cv.drawStr(2, 8, T("I2C scan", "I2C-Scan"));
    cv.setFont(FontSecondary);
    char b[40];
    snprintf(b, sizeof b, "%d device(s) on Grove", n);
    cv.drawStr(2, 20, b);
    for (int i = 0; i < n && i < 5; i++) {
      snprintf(b, sizeof b, "0x%02X", found[i]);
      cv.drawStr(4 + (i % 5) * 24, 34, b);
    }
    if (!n) cv.drawStr(2, 34, T("Nothing found.", "Nichts gefunden."));
    cv.drawStr(2, 57, T("OK rescan  Back exit", "OK neu  Back raus"));
    cv.flush();
    delay(40);
    if (k != KeyOk) { delay(500); }
  }
}

// ---------------------------------------------------------------- power
static void appPower() {
  waitRelease();
  while (true) {
    Key k = readKey();
    if (k == KeyBack) break;
    int lvl = M5.Power.getBatteryLevel();
    float v = M5.Power.getBatteryVoltage() / 1000.0f;
    bool chg = M5.Power.isCharging() == m5::Power_Class::is_charging;
    cv.clear();
    cv.setFont(FontPrimary);
    cv.drawStr(2, 8, T("Power", "Energie"));
    cv.setFont(FontSecondary);
    char b[40];
    snprintf(b, sizeof b, "%d%%   %.2f V   %s", lvl, v, chg ? "CHG" : "BAT");
    cv.drawStr(2, 20, b);
    el_progress(2, 30, 124, lvl / 100.0f);
    snprintf(b, sizeof b, "CPU %lu MHz  Eco %s", (unsigned long)getCpuFrequencyMhz(), ecoName());
    cv.drawStr(2, 38, b);
    snprintf(b, sizeof b, "Sleep %s  Panel %s", T("auto", "auto"), screenOff ? "off" : "on");
    cv.drawStr(2, 48, b);
    snprintf(b, sizeof b, "Heap %lu KB", (unsigned long)(ESP.getFreeHeap() / 1024));
    cv.drawStr(2, 57, b);
    cv.flush();
    delay(200);
  }
}

// ---------------------------------------------------------------- menu
static void appTools() {
  int sel = 0;
  while (true) {
    sel = submenu(T("Tools", "Werkzeuge"),
                  {T("Stopwatch", "Stoppuhr"), T("Timer", "Timer"), T("Password", "Passwort"),
                   T("Random", "Zufall"), T("Morse SOS", "Morse SOS"), T("Converter", "Umrechner"),
                   T("I2C scan", "I2C-Scan"), T("Power", "Energie")}, sel);
    if (sel < 0) return;
    switch (sel) {
      case 0: appStopwatch(); break;
      case 1: appTimer(); break;
      case 2: appPassword(); break;
      case 3: appRandom(); break;
      case 4: appMorse(); break;
      case 5: appConverter(); break;
      case 6: appI2C(); break;
      case 7: appPower(); break;
    }
  }
}
