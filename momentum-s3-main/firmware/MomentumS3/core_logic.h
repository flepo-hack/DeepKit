// Pure, hardware-free logic shared by the firmware and the host unit tests.
// Keep this header free of Arduino / M5 / ESP-IDF includes.
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>

namespace dk {

constexpr int clampInt(int v, int lo, int hi) {
  return v < lo ? lo : (v > hi ? hi : v);
}

constexpr int wrapIndex(int i, int n) {
  return n <= 0 ? 0 : ((i % n) + n) % n;
}

constexpr uint16_t rgb565(uint8_t r, uint8_t g, uint8_t b) {
  return (uint16_t)(((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3));
}

inline int levelFromXp(uint32_t xp, const uint32_t* thresholds, int count) {
  if (!thresholds || count <= 0) return 1;
  for (int i = 0; i < count; i++)
    if (xp < thresholds[i]) return i + 1;
  return count + 1;
}

inline uint32_t autoSleepMs(int idx, const uint32_t* table, int count) {
  if (!table || count <= 0) return 0;
  return table[clampInt(idx, 0, count - 1)];
}

inline bool shouldAutoSleep(uint32_t idleMs, uint32_t timeoutMs, bool charging) {
  return timeoutMs != 0 && !charging && idleMs > timeoutMs;
}

inline bool petShouldPlay(bool enabled, bool busy, uint32_t idleMs, uint32_t threshold) {
  return enabled && !busy && idleMs > threshold;
}

// Builds a DNS A response that points every name at 192.168.4.1.
// Returns the response length, or 0 when the query is not a standard question
// or does not fit in `cap` bytes.
inline int dnsBuildResponse(const uint8_t* q, int n, uint8_t* resp, int cap) {
  if (!q || !resp || n < 12 || cap < 28) return 0;
  if (q[2] & 0x80) return 0;                       // already a response
  if (((q[4] << 8) | q[5]) == 0) return 0;         // no question
  int i = 12;
  while (i < n && q[i] != 0) i++;                  // skip QNAME
  i++;                                             // NUL
  if (i + 4 > n) return 0;                         // QTYPE + QCLASS
  int qend = i + 4;
  int need = qend + 16;
  if (need > cap) return 0;

  memcpy(resp, q, (size_t)qend);
  resp[2] = 0x81;                                  // QR=1, RD=1
  resp[3] = 0x80;                                  // RA=1, RCODE=0
  resp[4] = 0; resp[5] = 1;                        // QDCOUNT = 1
  resp[6] = 0; resp[7] = 1;                        // ANCOUNT = 1
  resp[8] = 0; resp[9] = 0;                        // NSCOUNT
  resp[10] = 0; resp[11] = 0;                      // ARCOUNT

  int p = qend;
  resp[p++] = 0xC0; resp[p++] = 0x0C;              // name -> question
  resp[p++] = 0x00; resp[p++] = 0x01;              // TYPE A
  resp[p++] = 0x00; resp[p++] = 0x01;              // CLASS IN
  resp[p++] = 0x00; resp[p++] = 0x00;              // TTL
  resp[p++] = 0x00; resp[p++] = 0x3C;              // 60 s
  resp[p++] = 0x00; resp[p++] = 0x04;              // RDLENGTH
  resp[p++] = 192; resp[p++] = 168; resp[p++] = 4; resp[p++] = 1;
  return p;
}

inline uint32_t rlePixelCount(const uint8_t* data, int len) {
  uint32_t n = 0;
  if (!data || len < 2) return 0;
  for (int i = 0; i + 1 < len; i += 2) n += data[i];
  return n;
}

// Decodes 4-bit RLE (count, index) into `out`. Returns true only when exactly
// `outLen` pixels were produced and nothing would overflow.
inline bool rleDecode(const uint8_t* data, int len, uint8_t* out, int outLen) {
  if (!data || !out || outLen < 0) return false;
  int o = 0;
  for (int i = 0; i + 1 < len; i += 2) {
    int cnt = data[i];
    int idx = data[i + 1] & 0x0F;
    if (o + cnt > outLen) return false;
    memset(out + o, idx, (size_t)cnt);
    o += cnt;
  }
  return o == outLen;
}


inline char lowerAscii(char c) { return (c >= 'A' && c <= 'Z') ? (char)(c + 32) : c; }

// Case-insensitive substring search (ASCII). Empty needle matches everything.
inline bool containsCI(const char* hay, const char* needle) {
  if (!hay || !needle) return false;
  if (!*needle) return true;
  for (const char* h = hay; *h; h++) {
    const char* a = h;
    const char* b = needle;
    while (*a && *b && lowerAscii(*a) == lowerAscii(*b)) { a++; b++; }
    if (!*b) return true;
  }
  return false;
}

// True for "Power", "POWER", "Power_on", "power off", "On", "Off".
inline bool irPowerName(const char* n) {
  if (!n) return false;
  if (!strcasecmp(n, "on") || !strcasecmp(n, "off")) return true;
  return containsCI(n, "power");
}

// Eco level 0=off, 1=balanced, 2=max, 3=ultra.
inline uint32_t ecoIdleMs(int level) {
  switch (level) {
    case 1: return 15000;
    case 2: return 8000;
    case 3: return 4000;
    default: return 0xFFFFFFFFu;
  }
}

// Lower is sent first by IR discovery (most common consumer protocols).
inline int protocolRank(int proto) {
  static const uint8_t rank[15] = {0, 1, 2, 8, 8, 3, 4, 5, 6, 7, 7, 7, 9, 10, 11};
  return (proto > 0 && proto < 15) ? rank[proto] : 20;
}

}  // namespace dk
