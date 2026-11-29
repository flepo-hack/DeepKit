// DeepKit home screen: colour mascot "Nyx" (black cat, blue eyes) drawn at
// native 240x135, plus passport.  The menus stay 1-bit Flipper style.
#pragma once
#include "views.h"
#include "gen_cat.h"
#include <time.h>

static const uint16_t DK_BG    = rgb565(10, 6, 24);
static const uint16_t DK_PANEL = rgb565(24, 16, 52);
static const uint16_t DK_FG    = rgb565(155, 123, 255);
static const uint16_t DK_DIM   = rgb565(96, 78, 150);
static const uint16_t DK_WHITE = rgb565(240, 238, 255);
static const uint16_t DK_EYE   = rgb565(92, 200, 255);

// ---------------------------------------------------------------- RLE blit
static uint16_t catLine[CAT_W];

static void blitCatFrame(const CatFrame& f, int ox, int oy, uint16_t bg) {
  const uint8_t* p = f.rle;
  const uint8_t* end = p + f.len;
  int px = 0, row = 0;
  M5.Display.startWrite();
  while (p + 1 < end && row < CAT_H) {
    int cnt = *p++;
    int idx = *p++;
    uint16_t col = idx ? CAT_PAL565[idx] : bg;
    while (cnt-- && row < CAT_H) {
      catLine[px++] = col;
      if (px == CAT_W) {
        M5.Display.pushImage(ox, oy + row, CAT_W, 1, catLine);
        px = 0;
        row++;
      }
    }
  }
  if (px) {  // flush a partial row defensively
    while (px < CAT_W) catLine[px++] = bg;
    M5.Display.pushImage(ox, oy + row, CAT_W, 1, catLine);
    row++;
  }
  for (int i = 0; i < CAT_W; i++) catLine[i] = bg;
  while (row < CAT_H) { M5.Display.pushImage(ox, oy + row, CAT_W, 1, catLine); row++; }
  M5.Display.endWrite();
}

// ---------------------------------------------------------------- mascot
struct CatPlayer {
  int idx = 0;               // CAT_ANIMS index
  int frame = 0;
  uint32_t nextFrame = 0;
  uint32_t oneShotUntil = 0;
  bool oneShot = false;
  uint32_t bubbleUntil = 0;
  const char* bubble = nullptr;

  const CatAnim& A() const { return CAT_ANIMS[idx]; }
  bool busy() const { return oneShot; }

  void set(int i, uint32_t dur = 0, const char* text = nullptr) {
    idx = constrain(i, 0, CAT_ANIM_COUNT - 1);
    frame = 0;
    nextFrame = 0;
    oneShot = dur > 0;
    oneShotUntil = millis() + dur;
    if (text) { bubble = text; bubbleUntil = millis() + 1600; }
  }
  void reset() { set(0); }
  void pick() {
    static const int pool[] = {0, 0, 0, 6, 5};  // mostly idle, sometimes happy/sleep
    set(pool[random(sizeof(pool) / sizeof(pool[0]))]);
  }
  void activate() { set(2, 1500, "*HISS*"); beep(620, 70); }
  void happy() { set(6, 2200, "Purrr..."); beep(2600, 40); }
  void randomTrick() {
    int r = random(3);
    if (r == 0) activate();
    else if (r == 1) { set(1, 1800, "*hiss*"); beep(700, 60); }
    else happy();
  }

  void tick() {
    uint32_t now = millis();
    const CatAnim& a = A();
    static const uint8_t SPEED[] = {0, 1, 2, 3, 4};
    int sp = SPEED[constrain(S.animSpeed, 1, 4)];
    uint32_t step = 1000 / max(1, (int)(a.fps ? a.fps : 6) * sp);
    if (now >= nextFrame) {
      nextFrame = now + step;
      frame++;
      if (frame >= a.count) {
        if (oneShot && now < oneShotUntil) frame = 0;
        else { oneShot = false; set(0); return; }
      }
    }
    if (oneShot && now >= oneShotUntil) { oneShot = false; set(0); }
  }

  void draw(int ox, int oy) {
    const CatAnim& a = A();
    int f = a.count ? (frame % a.count) : 0;
    blitCatFrame(a.frames[f], ox, oy, DK_BG);
  }
};
static CatPlayer anim;

// ---------------------------------------------------------------- chrome
static void drawBatteryPill(int x, int y) {
  int pct = M5.Power.getBatteryLevel();
  if (pct < 0) pct = 0; if (pct > 100) pct = 100;
  bool chg = M5.Power.isCharging() == m5::Power_Class::is_charging;
  M5.Display.drawRect(x, y, 22, 10, DK_DIM);
  M5.Display.fillRect(x + 22, y + 3, 2, 4, DK_DIM);
  M5.Display.fillRect(x + 2, y + 2, (pct * 18) / 100, 6, chg ? DK_WHITE : DK_FG);
  char b[8];
  snprintf(b, sizeof b, chg ? "+%d" : "%d", pct);
  M5.Display.setTextFont(1);
  M5.Display.setTextSize(1);
  M5.Display.setTextColor(DK_FG, DK_BG);
  M5.Display.setTextDatum(textdatum_t::middle_right);
  M5.Display.drawString(b, x - 3, y + 5);
}

static void drawHomeChrome() {
  auto& d = M5.Display;
  d.fillRect(0, 0, 240, 13, DK_BG);
  d.setTextFont(1);
  d.setTextSize(1);
  d.setTextDatum(textdatum_t::middle_left);
  d.setTextColor(DK_FG, DK_BG);
  d.drawString("DEEPKIT", 14, 7);
  // paw
  d.fillCircle(6, 8, 2, DK_FG);
  d.fillCircle(3, 5, 1, DK_FG);
  d.fillCircle(5, 3, 1, DK_FG);
  d.fillCircle(8, 3, 1, DK_FG);
  d.fillCircle(10, 5, 1, DK_FG);
  // divider
  d.drawFastHLine(0, 13, 240, DK_DIM);
  // clock
  time_t n = time(nullptr);
  if (n > 1700000000) {
    struct tm t; localtime_r(&n, &t);
    char b[12]; snprintf(b, sizeof b, "%02d:%02d", t.tm_hour, t.tm_min);
    d.setTextDatum(textdatum_t::middle_center);
    d.setTextColor(DK_WHITE, DK_BG);
    d.drawString(b, 120, 7);
  }
  drawBatteryPill(212, 2);
  // sleep / play indicator
  d.setTextDatum(textdatum_t::middle_left);
  d.setTextColor(DK_DIM, DK_BG);
  if (S.catPlay) d.drawString("PLAY", 48, 7);

  // thin XP bar along the bottom edge
  int lv = curLevel();
  uint32_t lo = lv <= 1 ? 0 : DOLPHIN_LEVELS[lv - 2];
  uint32_t hi = lv <= DOLPHIN_LEVEL_COUNT ? DOLPHIN_LEVELS[lv - 1] : 9999;
  uint32_t span = hi > lo ? hi - lo : 1;
  int pct = (int)(((S.xp > lo ? S.xp - lo : 0) * 100) / span);
  if (pct > 100) pct = 100;
  d.fillRect(0, 133, 240, 2, DK_PANEL);
  d.fillRect(0, 133, (240 * pct) / 100, 2, DK_FG);
}

// Word-wrapped bubble in the top-right corner (inside the sprite rect).
static void drawBubble(const char* text, uint32_t until) {
  if (!text || millis() > until) return;
  const int x = 148, y = 17, w = 86, lh = 10;
  char buf[40];
  strlcpy(buf, text, sizeof buf);
  int lines = 1;
  for (char* c = buf; *c; c++) if (*c == '\n') lines++;
  int h = lines * lh + 8;
  auto& d = M5.Display;
  d.fillRoundRect(x, y, w, h, 5, DK_PANEL);
  d.drawRoundRect(x, y, w, h, 5, DK_FG);
  d.setTextFont(1);
  d.setTextSize(1);
  d.setTextDatum(textdatum_t::top_left);
  d.setTextColor(DK_WHITE, DK_PANEL);
  d.setCursor(x + 5, y + 5);
  d.print(text);
}

// ---------------------------------------------------------------- desktop loop
static void mainMenu();
static void passport();
static void commandsMenu();

static void desktop() {
  waitRelease();
  uint32_t playNext = millis() + 9000;
  int playAlt = 0;
  uint32_t lastChrome = 0;
  int lastIdx = -1, lastFrame = -1;
  bool lastBubble = false;
  M5.Display.fillScreen(DK_BG);
  M5.Power.setExtOutput(false);   // IR tools re-enable the Grove rail themselves
  while (true) {
    Key k = readKey();
    if (forceRedraw) { forceRedraw = false; lastChrome = 0; lastIdx = -1; }
    if (k == KeyOk) { mainMenu(); waitRelease(); M5.Display.fillScreen(DK_BG); lastChrome = 0; lastIdx = -1; }
    else if (k == KeyDown) { passport(); waitRelease(); M5.Display.fillScreen(DK_BG); lastChrome = 0; lastIdx = -1; }
    else if (k == KeyUp) { anim.randomTrick(); }
    else if (k == KeyBack) { commandsMenu(); waitRelease(); M5.Display.fillScreen(DK_BG); lastChrome = 0; lastIdx = -1; }

    // Pet behaviour (only when enabled in Settings).
    uint32_t idle = millis() - lastInput;
    if (dk::petShouldPlay(S.catPlay, anim.busy(), idle, 7000) && millis() > playNext) {
      anim.set(playAlt ? 4 : 3, 6500, playAlt ? "Squeak!" : "Ball!");
      playAlt ^= 1;
      playNext = millis() + 15000;
    }
    // Tired cat dozes off when left alone.
    if (!S.catPlay && !anim.busy() && idle > 20000 && anim.idx != 5) anim.set(5);

    // Eco: stop the animation clock and drop to 40 MHz after 15 s of no input.
    bool ecoIdle = ecoOn() && (screenOff || (!anim.busy() && idle > ecoIdleMs()));
    if (ecoIdle) powerIdle(); else powerActive();
    static uint8_t ecoTick = 0;
    bool tickAnim = true;
    if (S.ecoLevel >= 2 && !screenOff) {
      ecoTick++;
      tickAnim = (ecoTick % (S.ecoLevel >= 3 ? 4 : 2)) == 0;
    }
    if (!ecoIdle && tickAnim) anim.tick();
    static uint32_t lastDecay = 0;
    if (millis() - lastDecay > 60000) {
      lastDecay = millis();
      if (S.hunger > 0) S.hunger--;
      if (S.energy > 0) S.energy--;
      if (S.hunger < 20 || S.energy < 20) { if (S.mood > 0) S.mood--; }
      else if (S.mood < 100) S.mood++;
      static uint8_t saveTick = 0;
      if (++saveTick >= 10) { saveTick = 0; settingsSave(); }
    }
    if (screenOff) { delay(40); continue; }
    bool bubbleOn = anim.bubble && millis() < anim.bubbleUntil;
    if (anim.idx != lastIdx || anim.frame != lastFrame || bubbleOn != lastBubble) {
      anim.draw((240 - CAT_W) / 2, 135 - CAT_H - 3);
      drawBubble(anim.bubble, anim.bubbleUntil);
      lastIdx = anim.idx; lastFrame = anim.frame; lastBubble = bubbleOn;
    }
    if (millis() - lastChrome > 900) { drawHomeChrome(); lastChrome = millis(); }
    delay(12);
  }
}

// ---------------------------------------------------------------- passport
static void nyxStats() {
  waitRelease();
  while (true) {
    Key k = readKey();
    if (k == KeyBack) break;
    if (k == KeyOk) { S.mood = min(100, S.mood + 5); addXp(1); beep(2600, 12); }
    if (k == KeyDown) { S.hunger = min(100, S.hunger + 20); S.mood = min(100, S.mood + 3); beep(2200, 12); }
    if (k == KeyUp) { S.energy = min(100, S.energy + 20); beep(2400, 12); }
    cv.clear();
    cv.setFont(FontPrimary);
    cv.drawStr(2, 8, "Nyx");
    cv.setFont(FontSecondary);
    char b[40];
    snprintf(b, sizeof b, "Lv %d   XP %lu   Bond %u", curLevel(), (unsigned long)S.xp, (unsigned)(S.xp / 10));
    cv.drawStr(2, 20, b);
    cv.drawStr(2, 33, T("Hunger", "Hunger"));
    el_progress(50, 32, 74, S.hunger / 100.0f);
    cv.drawStr(2, 43, T("Energy", "Energie"));
    el_progress(50, 42, 74, S.energy / 100.0f);
    cv.drawStr(2, 53, T("Mood", "Laune"));
    el_progress(50, 52, 74, S.mood / 100.0f);
    cv.drawStr(2, 61, T("OK pet  Down feed  Up rest", "OK streicheln  Runter fressen  Hoch ruhen"));
    cv.flush();
    delay(20);
  }
  settingsSave();
}

static void passport() {
  waitRelease();
  uint32_t t0 = millis();
  while (true) {
    Key k = readKey();
    if (k != KeyNone || millis() - t0 > 15000) return;
    int lv = curLevel();
    uint32_t xp = S.xp;
    cv.clear();
    cv.setColor(ColorBlack);
    drawPaw(12, 14, 2);
    cv.setFont(FontPrimary);
    cv.drawStr(32, 19, S.name);
    cv.setFont(FontSecondary);
    cv.drawStr(32, 30, T("Mood: Curious", "Laune: Neugierig"));
    char b[32];
    snprintf(b, sizeof b, T("Level %d   Bond %u", "Level %d   Bindung %u"), lv, (unsigned)(S.xp / 10));
    cv.drawStr(6, 44, b);
    // XP bar
    uint32_t lo = lv >= 2 ? DOLPHIN_LEVELS[lv - 2] : 0, hi = DOLPHIN_LEVELS[min(lv - 1, DOLPHIN_LEVEL_COUNT - 1)];
    int prog = 0;
    if (hi > lo) prog = (int)((min(xp, hi) - min(xp, lo)) * 100 / (hi - lo));
    cv.drawRFrame(6, 50, 116, 9, 2);
    cv.drawBox(8, 52, prog, 5);
    cv.setFont(FontSecondary);
    snprintf(b, sizeof b, "%d%%", prog);
    cv.drawStr(6, 70, b);
    cv.drawStr(40, 70, T("OK/DOWN = back", "OK/RUNTER = zurueck"));
    cv.flush();
    delay(60);
  }
}
