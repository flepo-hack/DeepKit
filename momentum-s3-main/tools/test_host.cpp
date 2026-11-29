// Host-side unit tests for DeepKit's pure logic (core_logic.h).
// Compiled with ASan + UBSan by tools/test_host.sh.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

#include "../firmware/MomentumS3/core_logic.h"

static int checks = 0;
static int failures = 0;

#define CHECK(cond)                                                        \
  do {                                                                     \
    ++checks;                                                              \
    if (!(cond)) {                                                         \
      ++failures;                                                          \
      std::printf("FAIL %s:%d  %s\n", __FILE__, __LINE__, #cond);          \
    }                                                                      \
  } while (0)

static uint32_t rngState = 0x12345678u;
static uint32_t rnd() {
  rngState ^= rngState << 13;
  rngState ^= rngState >> 17;
  rngState ^= rngState << 5;
  return rngState;
}

// Same table as views.h (test_logic.py verifies they match).
static const uint32_t LEVELS[] = {
  100, 200, 300, 450, 600, 750, 950, 1150, 1350, 1600, 1850, 2100, 2400, 2700, 3000,
  3350, 3700, 4050, 4450, 4850, 5250, 5700, 6150, 6600, 7100, 7600, 8100, 8650, 9999};
static const int LEVEL_COUNT = 29;

static const uint32_t SLEEP_MS[] = {0, 15000, 30000, 60000, 120000};

static int refLevel(uint32_t xp) {
  for (int i = 0; i < LEVEL_COUNT; i++)
    if (xp < LEVELS[i]) return i + 1;
  return LEVEL_COUNT + 1;
}

static void testRgb() {
  CHECK(dk::rgb565(0, 0, 0) == 0x0000);
  CHECK(dk::rgb565(255, 255, 255) == 0xFFFF);
  CHECK(dk::rgb565(255, 0, 0) == 0xF800);
  CHECK(dk::rgb565(0, 255, 0) == 0x07E0);
  CHECK(dk::rgb565(0, 0, 255) == 0x001F);
  CHECK(dk::rgb565(7, 16, 31) == 0x0083);
}

static void testClampWrap() {
  CHECK(dk::clampInt(5, 0, 10) == 5);
  CHECK(dk::clampInt(-1, 0, 10) == 0);
  CHECK(dk::clampInt(11, 0, 10) == 10);
  CHECK(dk::clampInt(0, 0, 0) == 0);
  for (int n = 1; n <= 100; n++)
    for (int i = -500; i <= 500; i++) {
      int r = dk::wrapIndex(i, n);
      CHECK(r >= 0 && r < n);
      CHECK(r == ((i % n) + n) % n);
    }
  CHECK(dk::wrapIndex(5, 0) == 0);
  CHECK(dk::wrapIndex(-1, 6) == 5);
}

static void testLevels() {
  CHECK(dk::levelFromXp(0, LEVELS, LEVEL_COUNT) == 1);
  CHECK(dk::levelFromXp(99, LEVELS, LEVEL_COUNT) == 1);
  CHECK(dk::levelFromXp(100, LEVELS, LEVEL_COUNT) == 2);
  CHECK(dk::levelFromXp(9998, LEVELS, LEVEL_COUNT) == 29);
  CHECK(dk::levelFromXp(9999, LEVELS, LEVEL_COUNT) == 30);
  CHECK(dk::levelFromXp(100000, LEVELS, LEVEL_COUNT) == 30);
  CHECK(dk::levelFromXp(123, nullptr, 0) == 1);
  for (uint32_t xp = 0; xp <= 12000; xp++)
    CHECK(dk::levelFromXp(xp, LEVELS, LEVEL_COUNT) == refLevel(xp));
  for (int i = 0; i < 200000; i++) {
    uint32_t xp = rnd() % 30000;
    CHECK(dk::levelFromXp(xp, LEVELS, LEVEL_COUNT) == refLevel(xp));
  }
}

static void testSleepPet() {
  CHECK(dk::autoSleepMs(-5, SLEEP_MS, 5) == 0);
  CHECK(dk::autoSleepMs(0, SLEEP_MS, 5) == 0);
  CHECK(dk::autoSleepMs(2, SLEEP_MS, 5) == 30000);
  CHECK(dk::autoSleepMs(4, SLEEP_MS, 5) == 120000);
  CHECK(dk::autoSleepMs(99, SLEEP_MS, 5) == 120000);
  CHECK(dk::autoSleepMs(2, nullptr, 0) == 0);

  CHECK(!dk::shouldAutoSleep(999999, 0, false));
  CHECK(!dk::shouldAutoSleep(30000, 30000, false));
  CHECK(dk::shouldAutoSleep(30001, 30000, false));
  CHECK(!dk::shouldAutoSleep(30001, 30000, true));
  CHECK(!dk::shouldAutoSleep(100000, 120000, false));
  CHECK(dk::shouldAutoSleep(120001, 120000, false));

  CHECK(!dk::petShouldPlay(false, false, 999999, 7000));
  CHECK(!dk::petShouldPlay(true, true, 999999, 7000));
  CHECK(!dk::petShouldPlay(true, false, 7000, 7000));
  CHECK(dk::petShouldPlay(true, false, 7001, 7000));
}

static void testDns() {
  // example.com A query
  std::vector<uint8_t> q(12, 0);
  q[0] = 0x12; q[1] = 0x34;          // ID
  q[2] = 0x01; q[3] = 0x00;          // RD
  q[4] = 0x00; q[5] = 0x01;          // QDCOUNT 1
  const char* name = "\x07""example\x03""com";
  for (const char* p = name; *p; p++) q.push_back((uint8_t)*p);
  q.push_back(0);
  q.push_back(0x00); q.push_back(0x01);  // A
  q.push_back(0x00); q.push_back(0x01);  // IN

  uint8_t resp[512];
  int n = dk::dnsBuildResponse(q.data(), (int)q.size(), resp, sizeof resp);
  CHECK(n == (int)q.size() + 16);
  CHECK(resp[0] == 0x12 && resp[1] == 0x34);
  CHECK(resp[2] == 0x81 && resp[3] == 0x80);
  CHECK(resp[4] == 0 && resp[5] == 1);
  CHECK(resp[6] == 0 && resp[7] == 1);
  CHECK(resp[n - 4] == 192 && resp[n - 3] == 168 && resp[n - 2] == 4 && resp[n - 1] == 1);
  CHECK(resp[n - 6] == 0x00 && resp[n - 5] == 0x04);   // RDLENGTH

  // a response packet is ignored
  q[2] = 0x80;
  CHECK(dk::dnsBuildResponse(q.data(), (int)q.size(), resp, sizeof resp) == 0);
  q[2] = 0x00;
  // QDCOUNT 0 ignored
  q[5] = 0;
  CHECK(dk::dnsBuildResponse(q.data(), (int)q.size(), resp, sizeof resp) == 0);
  q[5] = 1;
  // tiny buffer
  CHECK(dk::dnsBuildResponse(q.data(), (int)q.size(), resp, 27) == 0);
  CHECK(dk::dnsBuildResponse(q.data(), (int)q.size(), resp, 28) == 0);  // needs q.size()+16

  // fuzz: never write out of bounds, never emit a malformed answer
  for (int t = 0; t < 200000; t++) {
    int len = (int)(rnd() % 601);
    std::vector<uint8_t> buf(len);
    for (auto& b : buf) b = (uint8_t)rnd();
    if (len >= 6 && (rnd() & 1)) { buf[2] &= 0x7F; buf[4] = 0; buf[5] = 1; }
    uint8_t out[512];
    std::memset(out, 0xAA, sizeof out);
    int r = dk::dnsBuildResponse(buf.data(), len, out, sizeof out);
    CHECK(r >= 0 && r <= (int)sizeof out);
    if (r > 0) {
      CHECK(r >= 28);
      CHECK(out[2] == 0x81 && out[3] == 0x80);
      CHECK(out[4] == 0 && out[5] == 1);
      CHECK(out[6] == 0 && out[7] == 1);
      CHECK(out[r - 4] == 192 && out[r - 1] == 1);
    }
  }
}

static void testRle() {
  // 232*118 = 27376 pixels. Alternate runs of 0/1.
  const int W = 232, H = 118, N = W * H;
  std::vector<uint8_t> rle;
  int left = N, idx = 0;
  while (left > 0) {
    int run = left > 255 ? 255 : left;
    rle.push_back((uint8_t)run);
    rle.push_back((uint8_t)(idx & 0xF));
    left -= run;
    idx ^= 1;
  }
  CHECK(dk::rlePixelCount(rle.data(), (int)rle.size()) == (uint32_t)N);
  std::vector<uint8_t> out(N);
  CHECK(dk::rleDecode(rle.data(), (int)rle.size(), out.data(), N));
  CHECK(out[0] == 0 && out[254] == 0 && out[255] == 1);

  // overflow must be rejected
  uint8_t over[] = {10, 1};
  uint8_t small[5];
  CHECK(!dk::rleDecode(over, sizeof over, small, 5));
  // exact
  uint8_t exact[10];
  CHECK(dk::rleDecode(over, sizeof over, exact, 10));
  // odd tail is ignored
  uint8_t odd[] = {4, 2, 9};
  uint8_t four[4];
  CHECK(dk::rleDecode(odd, sizeof odd, four, 4));
  CHECK(four[0] == 2 && four[3] == 2);
  CHECK(dk::rlePixelCount(nullptr, 10) == 0);
  CHECK(dk::rleDecode(nullptr, 10, four, 4) == false);

  // fuzz
  for (int t = 0; t < 200000; t++) {
    int len = (int)(rnd() % 400);
    std::vector<uint8_t> buf(len);
    for (auto& b : buf) b = (uint8_t)rnd();
    int outLen = (int)(rnd() % 400);
    std::vector<uint8_t> out(outLen + 1);
    bool ok = dk::rleDecode(buf.data(), len, out.data(), outLen);
    if (ok) {
      uint32_t want = dk::rlePixelCount(buf.data(), len);
      CHECK(want == (uint32_t)outLen);
    }
  }
}


static uint16_t ref565(uint8_t r, uint8_t g, uint8_t b) {
  return (uint16_t)(((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3));
}

static void testMoreFuzz() {
  for (int i = 0; i < 300000; i++) {
    uint8_t r = (uint8_t)rnd(), g = (uint8_t)rnd(), b = (uint8_t)rnd();
    CHECK(dk::rgb565(r, g, b) == ref565(r, g, b));
  }
  for (int i = 0; i < 300000; i++) {
    int v = (int)(rnd() % 2000) - 1000;
    int lo = (int)(rnd() % 100) - 50;
    int hi = lo + (int)(rnd() % 100);
    int r = dk::clampInt(v, lo, hi);
    CHECK(r >= lo && r <= hi);
    CHECK(r == (v < lo ? lo : (v > hi ? hi : v)));
  }
  for (int i = 0; i < 200000; i++) {
    int idx = (int)(rnd() % 20) - 5;
    uint32_t v = dk::autoSleepMs(idx, SLEEP_MS, 5);
    CHECK(v == SLEEP_MS[idx < 0 ? 0 : (idx > 4 ? 4 : idx)]);
  }
  // DNS: a 200-byte name still fits / is rejected cleanly at the cap.
  std::vector<uint8_t> q(12, 0);
  q[5] = 1;
  q.push_back(199);
  for (int i = 0; i < 199; i++) q.push_back('a');
  q.push_back(0);
  q.push_back(0); q.push_back(1);
  q.push_back(0); q.push_back(1);
  uint8_t resp[512];
  int n = dk::dnsBuildResponse(q.data(), (int)q.size(), resp, sizeof resp);
  CHECK(n == (int)q.size() + 16);
  CHECK(dk::dnsBuildResponse(q.data(), (int)q.size(), resp, (int)q.size() + 15) == 0);
  CHECK(dk::dnsBuildResponse(q.data(), (int)q.size(), resp, (int)q.size() + 16) == n);
}


static bool refContainsCI(const char* hay, const char* needle) {
  if (!hay || !needle) return false;
  if (!*needle) return true;
  size_t hn = strlen(hay), nn = strlen(needle);
  if (nn > hn) return false;
  for (size_t i = 0; i + nn <= hn; i++) {
    size_t j = 0;
    while (j < nn && dk::lowerAscii(hay[i + j]) == dk::lowerAscii(needle[j])) j++;
    if (j == nn) return true;
  }
  return false;
}

static void testSearchEcoIr() {
  CHECK(dk::containsCI("IR: search nearby", "search"));
  CHECK(dk::containsCI("IR: SEARCH nearby", "seArCh"));
  CHECK(!dk::containsCI("abc", "d"));
  CHECK(dk::containsCI("abc", ""));
  CHECK(!dk::containsCI(nullptr, "a"));
  CHECK(!dk::containsCI("a", nullptr));

  CHECK(dk::irPowerName("Power"));
  CHECK(dk::irPowerName("POWER"));
  CHECK(dk::irPowerName("Power_on"));
  CHECK(dk::irPowerName("power off"));
  CHECK(dk::irPowerName("On"));
  CHECK(dk::irPowerName("Off"));
  CHECK(!dk::irPowerName("Volume"));
  CHECK(!dk::irPowerName(nullptr));

  CHECK(dk::ecoIdleMs(0) == 0xFFFFFFFFu);
  CHECK(dk::ecoIdleMs(1) == 15000);
  CHECK(dk::ecoIdleMs(2) == 8000);
  CHECK(dk::ecoIdleMs(3) == 4000);
  CHECK(dk::ecoIdleMs(-1) == 0xFFFFFFFFu);
  CHECK(dk::ecoIdleMs(4) == 0xFFFFFFFFu);
  for (int lv = 0; lv <= 3; lv++) {
    uint32_t a = dk::ecoIdleMs(lv);
    CHECK(a == 0xFFFFFFFFu || (a >= 4000 && a <= 15000));
  }

  CHECK(dk::protocolRank(1) < dk::protocolRank(5));
  CHECK(dk::protocolRank(5) < dk::protocolRank(9));
  CHECK(dk::protocolRank(0) == 20);
  CHECK(dk::protocolRank(15) == 20);
  CHECK(dk::protocolRank(-3) == 20);
  for (int p = 0; p < 15; p++) CHECK(dk::protocolRank(p) <= 20);

  // fuzz containsCI against a straightforward reference
  char hay[24], needle[8];
  const char alphabet[] = "abcABC 012";
  for (int i = 0; i < 120000; i++) {
    int hl = (int)(rnd() % 20), nl = (int)(rnd() % 6);
    for (int j = 0; j < hl; j++) hay[j] = alphabet[rnd() % (sizeof(alphabet) - 1)];
    hay[hl] = 0;
    for (int j = 0; j < nl; j++) needle[j] = alphabet[rnd() % (sizeof(alphabet) - 1)];
    needle[nl] = 0;
    CHECK(dk::containsCI(hay, needle) == refContainsCI(hay, needle));
  }
}

int main() {
  testRgb();
  testClampWrap();
  testLevels();
  testSleepPet();
  testDns();
  testRle();
  testMoreFuzz();
  testSearchEcoIr();
  std::printf("%d checks, %d failure(s)\n", checks, failures);
  return failures ? 1 : 0;
}
