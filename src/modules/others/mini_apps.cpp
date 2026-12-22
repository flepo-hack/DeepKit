// Built-in mini apps for the DeepKit "Games & Tools" menu.
//
// Every app is drawn with TFT primitives only and uses the firmware button
// flags (NextPress = M5 click, PrevPress = Side click, SelPress = hold/double
// M5, EscPress = hold/double Side). Nothing here needs an SD card, WiFi or an
// external module.
//
// Layout convention: a 14 px title bar on top, a 12 px hint line at the
// bottom, and the playfield in between. All sizes follow tftWidth/tftHeight.

#include "mini_apps.h"

#include "core/display.h"
#include "core/settings.h"
#include "core/utils.h"
#include <esp_system.h>
#include <globals.h>
#include <stdio.h>
#include <string.h>

namespace {

// DeepKit palette (same values as src/core/deepkit_ui.cpp).
constexpr uint16_t DK_DIM = 0x9456;
constexpr uint16_t DK_ACCENT = 0xE4BF;
constexpr uint16_t DK_PINK = 0xFCFC;
constexpr uint16_t DK_WHITE = 0xF7BF;
constexpr uint16_t DK_GREY = 0x8410; // hint text on the white flashlight screen

uint16_t appBg() { return bruceConfig.bgColor; }
uint16_t appPri() { return bruceConfig.priColor; }

int appRand(int n) { return (n > 0) ? (int)(esp_random() % (uint32_t)n) : 0; }

void appClearButtons() {
    SelPress = false;
    EscPress = false;
    NextPress = false;
    PrevPress = false;
    AnyKeyPress = false;
}

// Consume the short tail of a button event before the caller's menu redraws.
void appExit() {
    delay(120);
    appClearButtons();
}

void appTopBar(const char *title, const String &right = "", uint16_t rightColor = DK_ACCENT) {
    tft.fillRect(0, 0, tftWidth, 14, appBg());
    tft.setTextSize(1);
    tft.setTextColor(appPri(), appBg());
    tft.drawString(title, 5, 3, 1);
    if (right.length()) {
        tft.setTextColor(rightColor, appBg());
        tft.drawRightString(right, tftWidth - 5, 3, 1);
    }
}

void appFootHint(const char *text) {
    tft.setTextSize(1);
    tft.setTextColor(DK_DIM, appBg());
    tft.drawCentreString(text, tftWidth / 2, tftHeight - 10, 1);
}

// Centred modal card: size-2 title, one detail line and one hint line.
void appOverlay(const char *title, const String &detail, const char *hint, uint16_t accent = 0) {
    if (accent == 0) accent = appPri();
    const int pw = 196, ph = 66;
    int px = (tftWidth - pw) / 2;
    int py = (tftHeight - ph) / 2;
    tft.fillRoundRect(px, py, pw, ph, 8, appBg());
    tft.drawRoundRect(px, py, pw, ph, 8, accent);
    tft.setTextSize(2);
    tft.setTextColor(accent, appBg());
    tft.drawCentreString(title, tftWidth / 2, py + 8, 1);
    tft.setTextSize(1);
    tft.setTextColor(DK_WHITE, appBg());
    tft.drawCentreString(detail, tftWidth / 2, py + 32, 1);
    tft.setTextColor(DK_DIM, appBg());
    tft.drawCentreString(hint, tftWidth / 2, py + 48, 1);
}

} // namespace

// ---------------------------------------------------------------------------
// Snake: the snake always moves left or right and wraps at the side walls.
// M5 moves it one row up, Side moves it one row down (and turns); hold M5
// pauses, hold Side leaves. Eat the yellow dots to grow and speed up.
// ---------------------------------------------------------------------------
void snake_game() {
    appClearButtons();
    delay(120);

    const int CELL = 8;
    const int COLS = tftWidth / CELL;
    const int ROWS = (tftHeight - 26) / CELL;
    const int X0 = (tftWidth - COLS * CELL) / 2;
    const int Y0 = 14 + (tftHeight - 26 - ROWS * CELL) / 2;

    static uint8_t sx[512], sy[512];
    int len = 0, dir = 1, score = 0;
    int foodX = 0, foodY = 0;
    unsigned long stepMs = 230, lastStep = 0;
    bool over = false;

    auto drawCell = [&](int cx, int cy, uint16_t c) {
        tft.fillRect(X0 + cx * CELL + 1, Y0 + cy * CELL + 1, CELL - 2, CELL - 2, c);
    };
    auto occupied = [&](int cx, int cy, int count) {
        for (int i = 0; i < count && i < len; i++) {
            if (sx[i] == cx && sy[i] == cy) return true;
        }
        return false;
    };
    auto drawFood = [&]() {
        tft.fillCircle(
            X0 + foodX * CELL + CELL / 2, Y0 + foodY * CELL + CELL / 2, CELL / 2 - 1, TFT_YELLOW
        );
    };
    auto placeFood = [&]() {
        do {
            foodX = appRand(COLS);
            foodY = appRand(ROWS);
        } while (occupied(foodX, foodY, len));
        drawFood();
    };
    auto drawHud = [&]() { appTopBar("SNAKE", "SCORE " + String(score), DK_WHITE); };
    auto paintSnake = [&]() {
        for (int i = len - 1; i >= 0; i--) drawCell(sx[i], sy[i], i == 0 ? appPri() : DK_ACCENT);
    };
    auto drawBoard = [&]() {
        tft.fillScreen(appBg());
        drawHud();
        appFootHint("M5 up  Side down  hold Side exit");
        paintSnake();
        drawFood();
    };
    auto startGame = [&]() {
        len = 3;
        dir = 1;
        score = 0;
        stepMs = 230;
        over = false;
        int cy = ROWS / 2;
        int cx = COLS / 2 - 1;
        for (int i = 0; i < len; i++) {
            sx[i] = cx - i;
            sy[i] = cy;
        }
        tft.fillScreen(appBg());
        drawHud();
        appFootHint("M5 up  Side down  hold Side exit");
        paintSnake();
        placeFood();
        lastStep = millis();
    };
    auto advance = [&](int nx, int ny) {
        bool eat = (nx == foodX && ny == foodY);
        int checkCount = eat ? len : len - 1;
        if (occupied(nx, ny, checkCount)) {
            over = true;
            return;
        }
        int tailX = sx[len - 1], tailY = sy[len - 1];
        if (eat && len < 511) {
            for (int i = len; i > 0; i--) {
                sx[i] = sx[i - 1];
                sy[i] = sy[i - 1];
            }
            len++;
        } else {
            for (int i = len - 1; i > 0; i--) {
                sx[i] = sx[i - 1];
                sy[i] = sy[i - 1];
            }
        }
        sx[0] = nx;
        sy[0] = ny;
        if (!eat) drawCell(tailX, tailY, appBg());
        if (len > 1) drawCell(sx[1], sy[1], DK_ACCENT); // old head becomes body
        drawCell(nx, ny, appPri());                    // new head
        if (eat) {
            score++;
            if (stepMs > 110) stepMs -= 8;
            drawHud();
            placeFood();
        }
    };

    startGame();
    while (true) {
        if (over) {
            appOverlay("GAME OVER", "Score " + String(score), "M5 = retry  hold Side = exit");
            while (true) {
                if (check(EscPress)) {
                    appExit();
                    return;
                }
                if (check(NextPress) || check(SelPress)) break;
                delay(15);
            }
            appClearButtons();
            startGame();
            continue;
        }
        if (check(EscPress)) {
            appExit();
            return;
        }
        if (check(SelPress)) {
            appOverlay("PAUSED", "Score " + String(score), "M5 = resume  hold Side = exit", DK_PINK);
            while (true) {
                if (check(EscPress)) {
                    appExit();
                    return;
                }
                if (check(SelPress) || check(NextPress)) break;
                delay(15);
            }
            appClearButtons();
            drawBoard();
            lastStep = millis();
            continue;
        }

        int hx = sx[0], hy = sy[0];
        if (check(NextPress)) {
            if (hy > 0) advance(hx, hy - 1);
        } else if (check(PrevPress)) {
            if (hy < ROWS - 1) advance(hx, hy + 1);
        } else if (millis() - lastStep >= stepMs) {
            int nx = hx + dir;
            if (nx < 0) nx = COLS - 1;
            else if (nx >= COLS) nx = 0;
            advance(nx, hy);
            lastStep = millis();
        }
        delay(5);
    }
}

// ---------------------------------------------------------------------------
// Dino Run: a one-button endless runner. M5 jumps over cacti, hold Side
// leaves. The speed rises slowly and a jump clears every cactus height.
// ---------------------------------------------------------------------------
void dino_game() {
    appClearButtons();
    delay(120);

    const int groundY = tftHeight - 16;
    const int dinoX = 20;
    const int dTopGround = groundY - 22;
    const float gravity = 0.36f;
    const float jumpV = -4.9f;
    static int best = 0;

    int score = 0;
    bool over = false, scored = false;
    float jumpOff = 0.0f, vy = 0.0f, cactusPos = 0.0f;
    int cactusX = 0, cactusW = 8, cactusH = 20;
    int legTick = 0;

    auto drawDino = [&](int off, uint16_t color, int legs) {
        int x = dinoX, y = dTopGround + off;
        tft.fillRect(x + 3, y + 7, 11, 9, color);   // body
        tft.fillRect(x + 10, y, 9, 8, color);       // head
        tft.fillRect(x - 2, y + 8, 5, 4, color);    // tail
        tft.fillRect(x + 15, y + 2, 2, 2, appBg()); // eye
        int l1 = (legs == 0) ? 6 : 4;
        int l2 = (legs == 0) ? 4 : 6;
        tft.fillRect(x + 4, y + 15, 3, 2 + l1, color);
        tft.fillRect(x + 11, y + 15, 3, 2 + l2, color);
        tft.fillRect(x + 6, y + 10, 3, 2, color); // arm
    };
    auto drawCactus = [&](int x, int w, int h, uint16_t color) {
        int top = groundY - h;
        int tw = 3;
        int tx = x + (w - tw) / 2;
        tft.fillRect(tx, top, tw, h, color);
        int ay = top + h / 3;
        tft.fillRect(x, ay, tx - x + 1, 2, color);
        tft.fillRect(x, ay - 5, 2, 7, color);
        int by = top + h / 2;
        tft.fillRect(tx + tw - 1, by, x + w - tx - tw + 1, 2, color);
        tft.fillRect(x + w - 2, by - 4, 2, 6, color);
    };
    auto reset = [&]() {
        tft.fillScreen(appBg());
        tft.drawFastHLine(0, groundY + 1, tftWidth, DK_DIM);
        score = 0;
        over = false;
        scored = false;
        jumpOff = 0.0f;
        vy = 0.0f;
        legTick = 0;
        cactusW = 8;
        cactusH = 20;
        cactusPos = tftWidth + 16.0f;
        cactusX = (int)cactusPos;
        appTopBar("DINO RUN", "SCORE 0", DK_WHITE);
        appFootHint("M5 = jump  hold Side = exit");
        drawCactus(cactusX, cactusW, cactusH, DK_ACCENT);
        drawDino(0, DK_ACCENT, 0);
    };

    reset();
    while (true) {
        if (over) {
            drawDino((int)jumpOff, appPri(), 0);
            appOverlay(
                "GAME OVER",
                "Score " + String(score) + "   Best " + String(best),
                "M5 = retry  hold Side = exit"
            );
            while (true) {
                if (check(EscPress)) {
                    appExit();
                    return;
                }
                if (check(NextPress) || check(SelPress)) break;
                delay(15);
            }
            appClearButtons();
            reset();
            continue;
        }
        if (check(EscPress)) {
            appExit();
            return;
        }
        bool jump = check(NextPress) || check(SelPress);

        // Erase the old sprites, step the world, then draw them again.
        int oldOff = (int)jumpOff;
        tft.fillRect(dinoX - 4, dTopGround - 2 + oldOff, 30, 25, appBg());
        tft.fillRect(cactusX, groundY - 26, cactusW, 26, appBg());

        bool onGround = (jumpOff >= 0.0f);
        if (jump && onGround) {
            vy = jumpV;
            onGround = false;
        }
        if (!onGround) {
            vy += gravity;
            jumpOff += vy;
            if (jumpOff >= 0.0f) {
                jumpOff = 0.0f;
                vy = 0.0f;
            }
        }

        float speed = 2.2f + score * 0.12f;
        if (speed > 4.6f) speed = 4.6f;
        cactusPos -= speed;
        cactusX = (int)cactusPos;
        if (cactusX + cactusW < 0) {
            cactusW = 7 + appRand(4);
            cactusH = 16 + appRand(10);
            cactusPos = tftWidth + 10 + appRand(40);
            cactusX = (int)cactusPos;
            scored = false;
        }

        int dTop = dTopGround + (int)jumpOff;
        bool hit = (dinoX + 17 > cactusX + 1) && (dinoX + 3 < cactusX + cactusW - 1) &&
                   (dTop + 22 > groundY - cactusH + 1);
        if (hit) {
            drawCactus(cactusX, cactusW, cactusH, DK_ACCENT);
            over = true;
            continue;
        }

        if (!scored && cactusX + cactusW < dinoX) {
            scored = true;
            score++;
            if (score > best) best = score;
            appTopBar("DINO RUN", "SCORE " + String(score), DK_WHITE);
        }

        legTick++;
        int legs = (jumpOff < 0.0f) ? 0 : ((legTick / 4) & 1);
        drawCactus(cactusX, cactusW, cactusH, DK_ACCENT);
        drawDino((int)jumpOff, DK_ACCENT, legs);
        delay(22);
    }
}

// ---------------------------------------------------------------------------
// Dice: roll two six-sided dice with a short tumble animation.
// ---------------------------------------------------------------------------
void dice_app() {
    appClearButtons();
    delay(120);

    const int size = 44;
    const int gap = 14;
    const int top = 26;
    const int x1 = tftWidth / 2 - gap / 2 - size;
    const int x2 = tftWidth / 2 + gap / 2;

    auto drawDie = [&](int x, int y, int value) {
        const int s = size;
        tft.fillRoundRect(x, y, s, s, 7, DK_WHITE);
        tft.drawRoundRect(x, y, s, s, 7, DK_DIM);
        int a = s / 4, b = s / 2, c = 3 * s / 4;
        int r = s / 10;
        if (r < 2) r = 2;
        auto pip = [&](int px, int py) { tft.fillCircle(x + px, y + py, r, TFT_BLACK); };
        switch (value) {
            case 1: pip(b, b); break;
            case 2: pip(a, a); pip(c, c); break;
            case 3: pip(a, a); pip(b, b); pip(c, c); break;
            case 4: pip(a, a); pip(a, c); pip(c, a); pip(c, c); break;
            case 5: pip(a, a); pip(a, c); pip(c, a); pip(c, c); pip(b, b); break;
            default: pip(a, a); pip(a, b); pip(a, c); pip(c, a); pip(c, b); pip(c, c); break;
        }
    };
    auto drawTotal = [&](const String &text) {
        tft.fillRect(0, 78, tftWidth, 20, appBg());
        tft.setTextSize(2);
        tft.setTextColor(appPri(), appBg());
        tft.drawCentreString(text, tftWidth / 2, 80, 1);
    };
    auto roll = [&]() {
        drawTotal("...");
        for (int i = 0; i < 8; i++) {
            drawDie(x1, top, 1 + appRand(6));
            drawDie(x2, top, 1 + appRand(6));
            delay(45);
        }
        int v1 = 1 + appRand(6), v2 = 1 + appRand(6);
        drawDie(x1, top, v1);
        drawDie(x2, top, v2);
        drawTotal("TOTAL " + String(v1 + v2));
    };

    tft.fillScreen(appBg());
    appTopBar("DICE", "2d6", DK_PINK);
    appFootHint("M5 / Side = roll   hold Side = exit");
    roll();
    while (true) {
        if (check(EscPress)) {
            appExit();
            return;
        }
        if (check(NextPress) || check(PrevPress) || check(SelPress)) roll();
        delay(15);
    }
}

// ---------------------------------------------------------------------------
// Stopwatch: M5 starts/stops, Side records a lap (or resets when stopped),
// hold Side leaves. The screen stays awake while it runs.
// ---------------------------------------------------------------------------
void stopwatch_app() {
    appClearButtons();
    delay(120);

    bool running = false;
    unsigned long elapsed = 0, startMs = 0, lastLapBase = 0, lastLap = 0;
    int lapCount = 0;
    char shown[16] = "";

    auto fmt = [&](unsigned long ms, char *out, size_t n) {
        unsigned long m = ms / 60000UL;
        unsigned long s = (ms / 1000UL) % 60UL;
        unsigned long c = (ms / 10UL) % 100UL;
        snprintf(out, n, "%02lu:%02lu.%02lu", m, s, c);
    };
    auto drawTime = [&](unsigned long ms) {
        char buf[20];
        fmt(ms, buf, sizeof(buf));
        if (strcmp(buf, shown) == 0) return;
        strncpy(shown, buf, sizeof(shown) - 1);
        shown[sizeof(shown) - 1] = 0;
        tft.setTextSize(3);
        tft.setTextColor(running ? DK_ACCENT : DK_WHITE, appBg());
        tft.drawCentreString(shown, tftWidth / 2, 28, 1);
    };
    auto drawStatus = [&]() {
        tft.fillRect(tftWidth - 80, 0, 80, 14, appBg());
        tft.setTextSize(1);
        tft.setTextColor(running ? DK_ACCENT : DK_DIM, appBg());
        tft.drawRightString(running ? "RUNNING" : "STOPPED", tftWidth - 5, 3, 1);
    };
    auto drawLap = [&]() {
        tft.fillRect(0, 76, tftWidth, 18, appBg());
        if (lapCount > 0) {
            char lb[24];
            fmt(lastLap, lb, sizeof(lb));
            tft.setTextSize(1);
            tft.setTextColor(DK_PINK, appBg());
            tft.drawCentreString("Lap " + String(lapCount) + "   " + String(lb), tftWidth / 2, 80, 1);
        }
    };

    tft.fillScreen(appBg());
    appTopBar("STOPWATCH", "", DK_ACCENT);
    appFootHint("M5 run/stop  Side lap/reset  hold exit");
    tft.drawFastHLine(40, 70, tftWidth - 80, DK_DIM);
    snprintf(shown, sizeof(shown), "00:00.00");
    tft.setTextSize(3);
    tft.setTextColor(DK_WHITE, appBg());
    tft.drawCentreString(shown, tftWidth / 2, 28, 1);
    drawStatus();

    while (true) {
        if (check(EscPress)) {
            appExit();
            return;
        }
        if (check(NextPress) || check(SelPress)) {
            if (!running) {
                startMs = millis() - elapsed;
                running = true;
            } else {
                elapsed = millis() - startMs;
                running = false;
            }
            previousMillis = millis();
            drawStatus();
            drawTime(elapsed);
        }
        if (check(PrevPress)) {
            if (running) {
                unsigned long cur = millis() - startMs;
                lastLap = cur - lastLapBase;
                lastLapBase = cur;
                lapCount++;
                drawLap();
            } else {
                elapsed = 0;
                lastLapBase = 0;
                lastLap = 0;
                lapCount = 0;
                drawLap();
                drawTime(0);
                drawStatus();
            }
            previousMillis = millis();
        }
        if (running) {
            previousMillis = millis(); // keep the panel lit while timing
            drawTime(millis() - startMs);
        }
        delay(10);
    }
}

// ---------------------------------------------------------------------------
// Flashlight: a bright white panel at full backlight. Hold Side (or hold M5)
// leaves and restores the saved brightness.
// ---------------------------------------------------------------------------
void flashlight_app() {
    appClearButtons();
    delay(120);

    int restore = bruceConfig.bright;
    auto paint = [&]() {
        tft.fillScreen(TFT_WHITE);
        tft.setTextSize(1);
        tft.setTextColor(DK_GREY, TFT_WHITE);
        tft.drawCentreString("hold Side = exit", tftWidth / 2, tftHeight - 12, 1);
    };
    setBrightness(100, false);
    paint();
    unsigned long start = millis();
    bool hintShown = true;

    while (true) {
        previousMillis = millis(); // never dim or sleep in flashlight mode
        if (dimmer || isScreenOff) {
            wakeUpScreen();
            setBrightness(100, false);
            paint();
            start = millis();
            hintShown = true;
        }
        if (hintShown && millis() - start > 4000) {
            tft.fillRect(0, tftHeight - 14, tftWidth, 14, TFT_WHITE);
            hintShown = false;
        }
        if (check(EscPress) || check(SelPress) || check(NextPress) || check(PrevPress)) break;
        delay(10);
    }
    setBrightness(restore, false);
    tft.fillScreen(appBg());
    appExit();
}

// ---------------------------------------------------------------------------
// Password Gen: random passwords with at least one upper, lower, digit and
// symbol. Pick a length, M5 makes a new password, Side goes back.
// ---------------------------------------------------------------------------
void password_gen_app() {
    static const int lengths[4] = {8, 12, 16, 24};
    static const char *kUpper = "ABCDEFGHJKLMNPQRSTUVWXYZ";
    static const char *kLower = "abcdefghijkmnopqrstuvwxyz";
    static const char *kDigits = "23456789";
    static const char *kSymbols = "!@#$%^&*-_=+?";

    appClearButtons();
    delay(120);

    auto pickFrom = [](const char *set) {
        int n = (int)strlen(set);
        return set[appRand(n)];
    };

    while (true) {
        std::vector<Option> opts = {
            {"8 characters",  []() {}},
            {"12 characters", []() {}},
            {"16 characters", []() {}},
            {"24 characters", []() {}},
        };
        int choice = loopOptions(opts, MENU_TYPE_SUBMENU, "Password Gen");
        if (choice < 0 || choice >= 4) return;

        int length = lengths[choice];
        bool again = true;
        while (again) {
            String pool = String(kUpper) + kLower + kDigits + kSymbols;
            char pass[32];
            for (int i = 0; i < length; i++) pass[i] = pool[appRand(pool.length())];
            pass[0] = pickFrom(kUpper);
            pass[1] = pickFrom(kLower);
            pass[2] = pickFrom(kDigits);
            pass[3] = pickFrom(kSymbols);
            for (int i = length - 1; i > 0; i--) {
                int j = appRand(i + 1);
                char t = pass[i];
                pass[i] = pass[j];
                pass[j] = t;
            }
            pass[length] = 0;

            tft.fillScreen(appBg());
            appTopBar("PASSWORD", String(length) + " CHARS", DK_PINK);
            appFootHint("M5 = new   Side = back");
            tft.setTextSize(2);
            tft.setTextColor(DK_WHITE, appBg());
            int lines = (length + 7) / 8;
            int y = 24 + (92 - lines * 24) / 2;
            for (int i = 0; i < length; i += 8) {
                char line[9];
                int n = length - i;
                if (n > 8) n = 8;
                memcpy(line, pass + i, n);
                line[n] = 0;
                tft.drawCentreString(line, tftWidth / 2, y, 1);
                y += 24;
            }

            while (true) {
                if (check(EscPress) || check(PrevPress)) {
                    again = false;
                    break;
                }
                if (check(NextPress) || check(SelPress)) {
                    appClearButtons();
                    break;
                }
                delay(15);
            }
        }
        appClearButtons();
    }
}
