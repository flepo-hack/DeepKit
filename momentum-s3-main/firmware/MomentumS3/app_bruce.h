// Bruce-style menu parity for the hardware the M5StickS3 actually has.
// Names follow pr3y/Bruce.  Tools that need missing radios (Sub-GHz, NFC,
// RFID, FM, GPS, Ethernet) or that are active network attacks are listed but
// explicitly unavailable; nothing here pretends to work.
#pragma once
#include <WiFi.h>
#include <esp_wifi.h>
#include <time.h>
#include <string.h>
#include <LittleFS.h>
#include "app_wireless.h"
#include "app_infrared.h"
#include "app_badkb.h"
#include "app_tools.h"
#include "app_extras.h"

static void appSettings();

static void bruceUnavailable(const char* name, const char* why) {
  popup(name, why, nullptr, 0, 0, 2600);
}

// ---------------------------------------------------------------- WiFi
static void appWifiConnect() {
  char ssid[33] = "", pass[65] = "";
  if (!textInput(T("WiFi SSID", "WLAN-SSID"), ssid, 32)) return;
  if (!textInput(T("WiFi password", "WLAN-Passwort"), pass, 64)) return;
  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, pass);
  uint32_t t0 = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - t0 < 12000) {
    keepAwake();
    Key k = readKey();
    if (k == KeyBack) { WiFi.disconnect(true); WiFi.mode(WIFI_OFF); return; }
    M5.Display.fillScreen(DK_BG);
    M5.Display.setTextFont(1); M5.Display.setTextSize(1);
    M5.Display.setTextDatum(top_left); M5.Display.setTextColor(DK_WHITE, DK_BG);
    M5.Display.drawString(T("Connecting...", "Verbinde..."), 4, 8);
    M5.Display.drawString(ssid, 4, 26);
    char b[32]; snprintf(b, sizeof b, "%lus", (unsigned long)((millis() - t0) / 1000));
    M5.Display.drawString(b, 4, 44);
    delay(150);
  }
  if (WiFi.status() == WL_CONNECTED) {
    WiFi.setSleep(true);
    popup(T("Connected", "Verbunden"), WiFi.localIP().toString().c_str());
  } else {
    WiFi.disconnect(true); WiFi.mode(WIFI_OFF);
    popup(T("Failed", "Fehlgeschlagen"), T("No connection.", "Keine Verbindung."));
  }
}

static bool wifiLink() {
  if (WiFi.status() == WL_CONNECTED) return true;
  popup(T("WiFi", "WLAN"), T("Connect to an AP first.", "Zuerst mit AP verbinden."));
  return false;
}

static void appTcpClient(const char* title, int defaultPort) {
  if (!wifiLink()) return;
  char host[64] = "192.168.4.1";
  char port[8];
  snprintf(port, sizeof port, "%d", defaultPort);
  if (!textInput(T("Host / IP", "Host / IP"), host, 63)) return;
  if (!textInput(T("Port", "Port"), port, 5)) return;
  WiFiClient c;
  if (!c.connect(host, (uint16_t)atoi(port))) {
    popup(title, T("Connect failed.", "Verbindung fehlgeschlagen."));
    return;
  }
  waitRelease();
  while (true) {
    char msg[96] = "";
    if (!textInput(T("Message (cancel = close)", "Nachricht (Abbruch = zu)"), msg, 95)) break;
    if (!strlen(msg)) break;
    c.print(msg);
    c.print("\r\n");
    String rx;
    uint32_t t0 = millis();
    while (millis() - t0 < 1200) {
      while (c.available() && rx.length() < 380) rx += (char)c.read();
      keepAwake();
      delay(10);
    }
    M5.Display.fillScreen(DK_BG);
    M5.Display.setTextFont(1);
    M5.Display.setTextSize(1);
    M5.Display.setTextDatum(top_left);
    M5.Display.setTextColor(DK_WHITE, DK_BG);
    M5.Display.drawString(title, 4, 4);
    M5.Display.drawString(host, 4, 18);
    M5.Display.drawString(T("reply:", "Antwort:"), 4, 34);
    int y = 48;
    for (int i = 0; i < (int)rx.length() && y < 126; i += 42) {
      M5.Display.drawString(rx.substring(i, i + 42), 4, y);
      y += 11;
    }
    if (!rx.length()) M5.Display.drawString(T("(no data)", "(keine Daten)"), 4, 48);
    M5.Display.drawString(T("M5: next  Back: close", "M5: weiter  Back: zu"), 4, 122);
    waitRelease();
  }
  c.stop();
}

static void appListenTcp() {
  if (!wifiLink()) return;
  char port[8] = "8080";
  if (!textInput(T("Listen port", "Listen-Port"), port, 5)) return;
  WiFiServer server((uint16_t)atoi(port));
  server.begin();
  waitRelease();
  while (true) {
    WiFiClient c = server.accept();
    if (c) {
      while (c.connected()) {
        if (c.available()) {
          char b[80];
          int n = c.read((uint8_t*)b, sizeof(b) - 1);
          if (n > 0) {
            b[n] = 0;
            M5.Display.fillScreen(DK_BG);
            M5.Display.setTextFont(1);
            M5.Display.setTextSize(1);
            M5.Display.setTextDatum(top_left);
            M5.Display.setTextColor(DK_WHITE, DK_BG);
            M5.Display.drawString(T("TCP data", "TCP-Daten"), 4, 4);
            M5.Display.drawString(WiFi.localIP().toString() + ":" + port, 4, 18);
            M5.Display.drawString(b, 4, 36);
            M5.Display.drawString(T("Back: stop", "Back: stopp"), 4, 122);
          }
        }
        Key k = readKey();
        if (k == KeyBack || k == KeyOk) break;
        keepAwake();
        delay(15);
      }
      c.stop();
    }
    Key k = readKey();
    if (k == KeyBack || k == KeyOk) break;
    M5.Display.fillScreen(DK_BG);
    M5.Display.setTextFont(1);
    M5.Display.setTextSize(1);
    M5.Display.setTextDatum(top_left);
    M5.Display.setTextColor(DK_WHITE, DK_BG);
    M5.Display.drawString(T("TCP listen", "TCP-Listen"), 4, 4);
    M5.Display.drawString(WiFi.localIP().toString() + ":" + port, 4, 18);
    M5.Display.drawString(T("waiting for client...", "warte auf Client..."), 4, 34);
    M5.Display.drawString(T("Back: stop", "Back: stopp"), 4, 122);
    keepAwake();
    delay(80);
  }
  server.end();
}

static void appWifiAp() {
  String ssid = String(S.name) + "-DK";
  WiFi.mode(WIFI_AP);
  WiFi.softAP(ssid.c_str(), "deepkit123");
  waitRelease();
  while (true) {
    keepAwake();
    Key k = readKey();
    if (k == KeyBack || k == KeyOk) break;
    M5.Display.fillScreen(DK_BG);
    M5.Display.setTextFont(1); M5.Display.setTextSize(1);
    M5.Display.setTextDatum(top_left); M5.Display.setTextColor(DK_WHITE, DK_BG);
    M5.Display.drawString(T("WiFi AP", "WLAN-AP"), 4, 8);
    M5.Display.drawString(ssid.c_str(), 4, 26);
    M5.Display.drawString("pass: deepkit123", 4, 42);
    M5.Display.drawString(WiFi.softAPIP().toString().c_str(), 4, 58);
    M5.Display.drawString(T("M5: stop", "M5: stoppen"), 4, 76);
    delay(120);
  }
  WiFi.softAPdisconnect(true);
  WiFi.mode(WIFI_OFF);
}

static void appWifiOff() {
  WiFi.disconnect(true);
  WiFi.softAPdisconnect(true);
  WiFi.mode(WIFI_OFF);
  popup(T("WiFi", "WLAN"), T("Radio off.", "Funk aus."));
}

static void appApInfo() {
  waitRelease();
  while (true) {
    keepAwake();
    Key k = readKey();
    if (k == KeyBack) return;
    M5.Display.fillScreen(DK_BG);
    M5.Display.setTextFont(1); M5.Display.setTextSize(1);
    M5.Display.setTextDatum(top_left); M5.Display.setTextColor(DK_WHITE, DK_BG);
    char b[64];
    M5.Display.drawString(T("AP info", "AP-Info"), 4, 4);
    int st = WiFi.status();
    snprintf(b, sizeof b, "status: %d  ch: %d", st, (int)WiFi.channel());
    M5.Display.drawString(b, 4, 20);
    M5.Display.drawString(String("SSID: ") + (st == WL_CONNECTED ? WiFi.SSID() : String("-")), 4, 34);
    M5.Display.drawString(String("IP: ") + (st == WL_CONNECTED ? WiFi.localIP().toString() : WiFi.softAPIP().toString()), 4, 48);
    M5.Display.drawString(String("MAC: ") + WiFi.macAddress(), 4, 62);
    snprintf(b, sizeof b, "RSSI: %d dBm", (int)WiFi.RSSI());
    M5.Display.drawString(b, 4, 76);
    delay(200);
  }
}

static void appChannelAnalyzer() {
  WiFi.mode(WIFI_STA);
  while (true) {
    int n = WiFi.scanNetworks(false, true);
    int cnt[14] = {0};
    for (int i = 0; i < n; i++) {
      int ch = WiFi.channel(i);
      if (ch >= 1 && ch <= 13) cnt[ch]++;
    }
    int maxc = 1;
    for (int c = 1; c <= 13; c++) if (cnt[c] > maxc) maxc = cnt[c];
    M5.Display.fillScreen(DK_BG);
    M5.Display.setTextFont(1); M5.Display.setTextSize(1);
    M5.Display.setTextDatum(top_left); M5.Display.setTextColor(DK_WHITE, DK_BG);
    M5.Display.drawString(T("Channel Analyzer", "Kanal-Analyse"), 4, 2);
    for (int c = 1; c <= 13; c++) {
      int x = 6 + (c - 1) * 17;
      int h = (cnt[c] * 70) / maxc;
      if (h < 1) h = 1;
      M5.Display.fillRect(x, 96 - h, 13, h, cnt[c] ? DK_FG : DK_PANEL);
      char b[4]; snprintf(b, sizeof b, "%d", c);
      M5.Display.drawString(b, x + 4, 100);
      snprintf(b, sizeof b, "%d", cnt[c]);
      M5.Display.drawString(b, x + 4, 112);
    }
    M5.Display.drawString(T("M5: rescan  hold: back", "M5: neu  halten: zurueck"), 4, 126);
    WiFi.scanDelete();
    waitRelease();
    Key k = KeyNone;
    while (k == KeyNone) { keepAwake(); k = readKey(); delay(80); }
    if (k == KeyBack) break;
  }
  WiFi.mode(WIFI_OFF);
}

static volatile uint32_t brucePktAll = 0, brucePktMgmt = 0, brucePktData = 0;
static void brucePktCb(void*, wifi_promiscuous_pkt_type_t type) {
  brucePktAll = brucePktAll + 1;
  if (type == WIFI_PKT_MGMT) brucePktMgmt = brucePktMgmt + 1;
  else if (type == WIFI_PKT_DATA) brucePktData = brucePktData + 1;
}

static void appPacketMonitor() {
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  delay(80);
  esp_wifi_set_promiscuous(true);
  esp_wifi_set_promiscuous_rx_cb(brucePktCb);
  uint8_t ch = 1;
  esp_wifi_set_channel(ch, WIFI_SECOND_CHAN_NONE);
  uint32_t lastHop = millis();
  waitRelease();
  while (true) {
    keepAwake();
    Key k = readKey();
    if (k == KeyBack || k == KeyOk) break;
    if (millis() - lastHop > 1200) {
      lastHop = millis();
      ch = (ch % 13) + 1;
      esp_wifi_set_channel(ch, WIFI_SECOND_CHAN_NONE);
    }
    M5.Display.fillScreen(DK_BG);
    M5.Display.setTextFont(1); M5.Display.setTextSize(1);
    M5.Display.setTextDatum(top_left); M5.Display.setTextColor(DK_WHITE, DK_BG);
    M5.Display.drawString(T("Packet Monitor", "Paket-Monitor"), 4, 4);
    char b[48];
    snprintf(b, sizeof b, "ch %u  total %lu", (unsigned)ch, (unsigned long)brucePktAll);
    M5.Display.drawString(b, 4, 24);
    snprintf(b, sizeof b, "mgmt %lu", (unsigned long)brucePktMgmt);
    M5.Display.drawString(b, 4, 40);
    snprintf(b, sizeof b, "data %lu", (unsigned long)brucePktData);
    M5.Display.drawString(b, 4, 56);
    M5.Display.drawString(T("passive, no injection", "passiv, keine Injection"), 4, 78);
    M5.Display.drawString(T("hold M5: stop", "M5 halten: stopp"), 4, 96);
    delay(120);
  }
  esp_wifi_set_promiscuous(false);
  esp_wifi_set_promiscuous_rx_cb(nullptr);
  WiFi.mode(WIFI_OFF);
}

// ---------------------------------------------------------------- passive defense
// These are real passive monitors: no deauth injection, no ARP poisoning,
// no credential capture and no jamming.  The ESP32-S3 can see these frames;
// the UI reports them instead of pretending to attack.

static volatile uint32_t dkDeauthCnt = 0, dkDisassocCnt = 0;
static uint8_t dkDeauthMac[6] = {0};

static void dkDeauthCb(void* buf, wifi_promiscuous_pkt_type_t type) {
  if (type != WIFI_PKT_MGMT) return;
  const wifi_promiscuous_pkt_t* pkt = (const wifi_promiscuous_pkt_t*)buf;
  if (pkt->rx_ctrl.sig_len < 24) return;
  const uint8_t* p = pkt->payload;
  uint8_t subtype = (p[0] >> 4) & 0x0F;
  if (subtype == 12) dkDeauthCnt = dkDeauthCnt + 1;
  else if (subtype == 10) dkDisassocCnt = dkDisassocCnt + 1;
  else return;
  for (int i = 0; i < 6; i++) dkDeauthMac[i] = p[10 + i];
}

static void appDeauthDetect() {
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  delay(80);
  dkDeauthCnt = 0; dkDisassocCnt = 0;
  for (int i = 0; i < 6; i++) dkDeauthMac[i] = 0;
  esp_wifi_set_promiscuous(true);
  esp_wifi_set_promiscuous_rx_cb(dkDeauthCb);
  uint8_t ch = 1;
  esp_wifi_set_channel(ch, WIFI_SECOND_CHAN_NONE);
  uint32_t lastHop = millis();
  waitRelease();
  while (true) {
    keepAwake();
    Key k = readKey();
    if (k == KeyBack || k == KeyOk) break;
    if (millis() - lastHop > 1000) {
      lastHop = millis();
      ch = (ch % 13) + 1;
      esp_wifi_set_channel(ch, WIFI_SECOND_CHAN_NONE);
    }
    M5.Display.fillScreen(DK_BG);
    M5.Display.setTextFont(1); M5.Display.setTextSize(1);
    M5.Display.setTextDatum(top_left); M5.Display.setTextColor(DK_WHITE, DK_BG);
    M5.Display.drawString(T("Deauth Detector", "Deauth-Detektor"), 4, 4);
    char b[64];
    snprintf(b, sizeof b, "ch %u  deauth %lu", (unsigned)ch, (unsigned long)dkDeauthCnt);
    M5.Display.drawString(b, 4, 24);
    snprintf(b, sizeof b, "disassoc %lu", (unsigned long)dkDisassocCnt);
    M5.Display.drawString(b, 4, 40);
    snprintf(b, sizeof b, "last %02X:%02X:%02X:%02X:%02X:%02X",
             dkDeauthMac[0], dkDeauthMac[1], dkDeauthMac[2],
             dkDeauthMac[3], dkDeauthMac[4], dkDeauthMac[5]);
    M5.Display.drawString(b, 4, 56);
    M5.Display.drawString(T("passive, no injection", "passiv, keine Injection"), 4, 78);
    M5.Display.drawString(T("hold M5: stop", "M5 halten: stopp"), 4, 96);
    delay(120);
  }
  esp_wifi_set_promiscuous(false);
  esp_wifi_set_promiscuous_rx_cb(nullptr);
  WiFi.mode(WIFI_OFF);
}

static volatile uint32_t dkArpReplies = 0, dkArpAlerts = 0;
static uint8_t dkArpIp[4] = {0}, dkArpMac[6] = {0};
static bool dkArpHave = false;

struct DkHost { uint8_t ip[4]; uint8_t mac[6]; };
static DkHost dkHosts[16];
static volatile int dkHostCount = 0;

static void dkHostAdd(const uint8_t* ip, const uint8_t* mac) {
  for (int i = 0; i < dkHostCount; i++) {
    if (memcmp(dkHosts[i].ip, ip, 4) == 0) {
      memcpy(dkHosts[i].mac, mac, 6);
      return;
    }
  }
  if (dkHostCount < 16) {
    memcpy(dkHosts[dkHostCount].ip, ip, 4);
    memcpy(dkHosts[dkHostCount].mac, mac, 6);
    dkHostCount = dkHostCount + 1;
  }
}

static void dkArpCb(void* buf, wifi_promiscuous_pkt_type_t type) {
  if (type != WIFI_PKT_DATA) return;
  const wifi_promiscuous_pkt_t* pkt = (const wifi_promiscuous_pkt_t*)buf;
  const uint8_t* p = pkt->payload;
  int len = pkt->rx_ctrl.sig_len;
  for (int i = 0; i + 8 + 28 <= len && i < 96; i++) {
    if (p[i] == 0xAA && p[i+1] == 0xAA && p[i+2] == 0x03 &&
        p[i+3] == 0x00 && p[i+4] == 0x00 && p[i+5] == 0x00 &&
        p[i+6] == 0x08 && p[i+7] == 0x06) {
      const uint8_t* a = p + i + 8;
      uint16_t op = (uint16_t)((a[6] << 8) | a[7]);
      if (op == 2) {
        dkArpReplies = dkArpReplies + 1;
        dkHostAdd(a + 14, a + 8);
        bool same = dkArpHave && memcmp(a + 14, dkArpIp, 4) == 0;
        if (same && memcmp(a + 8, dkArpMac, 6) != 0) {
          dkArpAlerts = dkArpAlerts + 1;
          memcpy(dkArpMac, a + 8, 6);
        } else if (!same) {
          memcpy(dkArpIp, a + 14, 4);
          memcpy(dkArpMac, a + 8, 6);
          dkArpHave = true;
        }
      }
      break;
    }
  }
}

static void appArpWatch() {
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  delay(80);
  dkArpReplies = 0; dkArpAlerts = 0; dkArpHave = false;
  esp_wifi_set_promiscuous(true);
  esp_wifi_set_promiscuous_rx_cb(dkArpCb);
  uint8_t ch = 1;
  esp_wifi_set_channel(ch, WIFI_SECOND_CHAN_NONE);
  uint32_t lastHop = millis();
  waitRelease();
  while (true) {
    keepAwake();
    Key k = readKey();
    if (k == KeyBack || k == KeyOk) break;
    if (millis() - lastHop > 1000) {
      lastHop = millis();
      ch = (ch % 13) + 1;
      esp_wifi_set_channel(ch, WIFI_SECOND_CHAN_NONE);
    }
    M5.Display.fillScreen(DK_BG);
    M5.Display.setTextFont(1); M5.Display.setTextSize(1);
    M5.Display.setTextDatum(top_left); M5.Display.setTextColor(DK_WHITE, DK_BG);
    M5.Display.drawString(T("NetCut / ARP Watch", "NetCut / ARP-Wache"), 4, 4);
    char b[64];
    snprintf(b, sizeof b, "ch %u  arp %lu", (unsigned)ch, (unsigned long)dkArpReplies);
    M5.Display.drawString(b, 4, 24);
    snprintf(b, sizeof b, "MAC changes %lu", (unsigned long)dkArpAlerts);
    M5.Display.drawString(b, 4, 40);
    snprintf(b, sizeof b, "ip %u.%u.%u.%u", dkArpIp[0], dkArpIp[1], dkArpIp[2], dkArpIp[3]);
    M5.Display.drawString(b, 4, 56);
    snprintf(b, sizeof b, "mac %02X:%02X:%02X:%02X:%02X:%02X",
             dkArpMac[0], dkArpMac[1], dkArpMac[2], dkArpMac[3], dkArpMac[4], dkArpMac[5]);
    M5.Display.drawString(b, 4, 72);
    M5.Display.drawString(dkArpAlerts ? T("possible spoof!", "moeglicher Spoof!") : T("passive watch", "passive Wache"), 4, 90);
    M5.Display.drawString(T("hold M5: stop", "M5 halten: stopp"), 4, 108);
    delay(140);
  }
  esp_wifi_set_promiscuous(false);
  esp_wifi_set_promiscuous_rx_cb(nullptr);
  WiFi.mode(WIFI_OFF);
}

static void appArpHosts() {
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  delay(80);
  dkHostCount = 0;
  esp_wifi_set_promiscuous(true);
  esp_wifi_set_promiscuous_rx_cb(dkArpCb);
  uint8_t ch = 1;
  esp_wifi_set_channel(ch, WIFI_SECOND_CHAN_NONE);
  uint32_t lastHop = millis(), t0 = millis();
  waitRelease();
  while (millis() - t0 < 10000) {
    keepAwake();
    Key k = readKey();
    if (k == KeyBack || k == KeyOk) break;
    if (millis() - lastHop > 1000) {
      lastHop = millis();
      ch = (ch % 13) + 1;
      esp_wifi_set_channel(ch, WIFI_SECOND_CHAN_NONE);
    }
    M5.Display.fillScreen(DK_BG);
    M5.Display.setTextFont(1); M5.Display.setTextSize(1);
    M5.Display.setTextDatum(top_left); M5.Display.setTextColor(DK_WHITE, DK_BG);
    M5.Display.drawString(T("ARP Hosts (passive)", "ARP-Hosts (passiv)"), 4, 4);
    char b[64];
    snprintf(b, sizeof b, "ch %u  hosts %d", (unsigned)ch, (int)dkHostCount);
    M5.Display.drawString(b, 4, 24);
    for (int i = 0; i < dkHostCount && i < 6; i++) {
      snprintf(b, sizeof b, "%u.%u.%u.%u", dkHosts[i].ip[0], dkHosts[i].ip[1],
               dkHosts[i].ip[2], dkHosts[i].ip[3]);
      M5.Display.drawString(b, 4, 40 + i * 12);
    }
    M5.Display.drawString(T("listening 10 s, no injection", "10 s passiv, keine Injection"), 4, 116);
    delay(200);
  }
  esp_wifi_set_promiscuous(false);
  esp_wifi_set_promiscuous_rx_cb(nullptr);
  WiFi.mode(WIFI_OFF);
  if (!dkHostCount) {
    popup(T("ARP Hosts", "ARP-Hosts"), T("No ARP replies seen.", "Keine ARP-Antworten."));
    return;
  }
  std::vector<String> items;
  for (int i = 0; i < dkHostCount; i++) {
    char b[64];
    snprintf(b, sizeof b, "%u.%u.%u.%u  %02X:%02X:%02X:%02X:%02X:%02X",
             dkHosts[i].ip[0], dkHosts[i].ip[1], dkHosts[i].ip[2], dkHosts[i].ip[3],
             dkHosts[i].mac[0], dkHosts[i].mac[1], dkHosts[i].mac[2],
             dkHosts[i].mac[3], dkHosts[i].mac[4], dkHosts[i].mac[5]);
    items.push_back(String(b));
  }
  items.push_back(T("Back", "Zurueck"));
  int sel = 0;
  while (true) {
    sel = submenu(T("ARP Hosts", "ARP-Hosts"), items, sel);
    if (sel < 0 || sel == (int)items.size() - 1) break;
  }
}

static const char* dkEncName(int enc) {
  switch (enc) {
    case WIFI_AUTH_OPEN: return "OPEN";
    case WIFI_AUTH_WEP: return "WEP";
    case WIFI_AUTH_WPA_PSK: return "WPA";
    case WIFI_AUTH_WPA2_PSK: return "WPA2";
    case WIFI_AUTH_WPA_WPA2_PSK: return "WPA/2";
    case WIFI_AUTH_WPA3_PSK: return "WPA3";
    default: return "?";
  }
}

struct DkAp { String ssid, bssid; int rssi, ch, enc; bool dup; };

static void appRogueApDetect() {
  WiFi.mode(WIFI_STA);
  int n = WiFi.scanNetworks(false, true);
  std::vector<DkAp> aps;
  for (int i = 0; i < n; i++) {
    DkAp a;
    a.ssid = WiFi.SSID(i);
    a.bssid = WiFi.BSSIDstr(i);
    a.rssi = WiFi.RSSI(i);
    a.ch = WiFi.channel(i);
    a.enc = WiFi.encryptionType(i);
    a.dup = false;
    for (auto& b : aps) {
      if (b.ssid == a.ssid && b.bssid != a.bssid) { a.dup = true; b.dup = true; }
    }
    aps.push_back(a);
  }
  std::vector<String> items;
  for (auto& a : aps) {
    String s = a.ssid.length() ? a.ssid : String("<hidden>");
    if (a.dup) s += " !DUP";
    if (a.enc == WIFI_AUTH_OPEN) s += " !OPEN";
    items.push_back(s);
  }
  if (items.empty()) items.push_back(T("no APs", "keine APs"));
  items.push_back(T("Back", "Zurueck"));
  int sel = 0;
  while (true) {
    sel = submenu(T("Rogue AP", "Rogue-AP"), items, sel);
    if (sel < 0 || sel == (int)items.size() - 1) break;
    if (sel < (int)aps.size()) {
      char b[96];
      snprintf(b, sizeof b, "%s\n%s\nch %d  %d dBm\n%s%s",
               aps[sel].ssid.length() ? aps[sel].ssid.c_str() : "<hidden>",
               aps[sel].bssid.c_str(), aps[sel].ch, aps[sel].rssi,
               dkEncName(aps[sel].enc), aps[sel].dup ? "\nDUPLICATE SSID" : "");
      popup(T("Access point", "Access Point"), b, nullptr, 0, 0, 5000);
    }
  }
  WiFi.scanDelete();
  WiFi.mode(WIFI_OFF);
}

static void appJamNoise() {
  WiFi.mode(WIFI_STA);
  int n = WiFi.scanNetworks(false, true);
  int cnt[14] = {0}, best[14];
  for (int c = 1; c <= 13; c++) best[c] = -127;
  for (int i = 0; i < n; i++) {
    int ch = WiFi.channel(i);
    if (ch >= 1 && ch <= 13) {
      cnt[ch]++;
      if (WiFi.RSSI(i) > best[ch]) best[ch] = WiFi.RSSI(i);
    }
  }
  M5.Display.fillScreen(DK_BG);
  M5.Display.setTextFont(1); M5.Display.setTextSize(1);
  M5.Display.setTextDatum(top_left); M5.Display.setTextColor(DK_WHITE, DK_BG);
  M5.Display.drawString(T("Jam / Noise (passive)", "Jam / Noise (passiv)"), 4, 2);
  for (int c = 1; c <= 13; c++) {
    int x = 6 + (c - 1) * 17;
    int score = cnt[c] * 12 + max(0, best[c] + 100);
    if (score > 100) score = 100;
    int h = (score * 70) / 100;
    if (h < 1) h = 1;
    M5.Display.fillRect(x, 96 - h, 13, h, score > 60 ? DK_BOX_L : DK_FG);
    char b[8];
    snprintf(b, sizeof b, "%d", c);
    M5.Display.drawString(b, x + 4, 100);
  }
  char b[64];
  snprintf(b, sizeof b, "%d APs  congestion %s", n, n > 12 ? "HIGH" : (n > 5 ? "MID" : "LOW"));
  M5.Display.drawString(b, 4, 114);
  M5.Display.drawString(T("hold M5: back", "M5 halten: zurueck"), 4, 126);
  WiFi.scanDelete();
  WiFi.mode(WIFI_OFF);
  waitRelease();
  while (readKey() != KeyBack) { keepAwake(); delay(80); }
}

static void appWifiAudit() {
  WiFi.mode(WIFI_STA);
  int n = WiFi.scanNetworks(false, true);
  int open = 0, wep = 0, wpa2 = 0, wpa3 = 0, hidden = 0, dup = 0;
  std::vector<String> lines;
  for (int i = 0; i < n; i++) {
    String ssid = WiFi.SSID(i);
    if (!ssid.length()) { hidden++; ssid = "<hidden>"; }
    int enc = WiFi.encryptionType(i);
    if (enc == WIFI_AUTH_OPEN) open++;
    else if (enc == WIFI_AUTH_WEP) wep++;
    else if (enc == WIFI_AUTH_WPA3_PSK) wpa3++;
    else wpa2++;
    for (int j = 0; j < i; j++) {
      if (WiFi.SSID(j) == WiFi.SSID(i) && WiFi.BSSIDstr(j) != WiFi.BSSIDstr(i)) dup++;
    }
    char b[160];
    snprintf(b, sizeof b, "%s|%s|ch%d|%ddBm|%s",
             ssid.c_str(), WiFi.BSSIDstr(i).c_str(), (int)WiFi.channel(i),
             (int)WiFi.RSSI(i), dkEncName(enc));
    lines.push_back(String(b));
  }
  LittleFS.mkdir("/wifi");
  bool wrote = false;
  File f = LittleFS.open("/wifi/audit.txt", "w");
  if (f) {
    f.println("# Nyx WiFi audit (passive)");
    for (auto& l : lines) f.println(l);
    f.close();
    wrote = true;
  }
  char b[192];
  snprintf(b, sizeof b, "%d APs\nopen %d  WEP %d\nWPA2+ %d  WPA3 %d\nhidden %d  dup %d\n%s",
           n, open, wep, wpa2, wpa3, hidden, dup,
           wrote ? "saved /wifi/audit.txt" : "file write failed");
  popup(T("WiFi Audit", "WLAN-Audit"), b, nullptr, 0, 0, 7000);
  WiFi.scanDelete();
  WiFi.mode(WIFI_OFF);
}

static void appWifiTargets() {
  appWifiScan();
}

static void appWifiAtks() {
  int sel = 0;
  while (true) {
    sel = submenu(T("Wifi Atks", "WLAN-Angriffe"), {
      T("Target Atks (scan only)", "Ziel-Scan (nur lesen)"),
      "Karma Attack", "Beacon SPAM", "Deauth Flood", "Enhanced Deauth",
    }, sel);
    if (sel < 0) return;
    if (sel == 0) appWifiTargets();
    else if (sel == 1) bruceUnavailable("Karma Attack", T("Active attack; not included.", "Aktiver Angriff; nicht enthalten."));
    else if (sel == 2) appWifiSpam();
    else bruceUnavailable("Deauth", T("Deauth/DoS is intentionally not included.", "Deauth/DoS ist absichtlich nicht enthalten."));
  }
}

static void appBruceWifi() {
  std::vector<String> items = {
    T("Connect to WiFi", "Mit WLAN verbinden"), T("Start WiFi AP", "WLAN-AP starten"),
    T("Turn Off WiFi", "WLAN aus"), T("AP info", "AP-Info"),
    T("Wifi Atks", "WLAN-Angriffe"), T("Evil Portal", "Evil Portal"),
    T("Sniffer", "Sniffer"), T("Channel Analyzer", "Kanal-Analyse"),
    T("Deauth Detect", "Deauth-Erkennung"), T("NetCut Detect", "NetCut-Erkennung"),
    T("ARP Hosts", "ARP-Hosts"), T("Rogue AP Detect", "Rogue-AP-Erkennung"),
    T("Jam/Noise Monitor", "Jam/Noise-Monitor"), T("WiFi Audit", "WLAN-Audit"),
    "NetCut", "Listen TCP", "Client TCP", "SOCKS4 Proxy", "TelNET", "SSH",
    "Dual Band Analyzer", "SDR", "Scan Hosts", "Wireguard",
    "Responder", "Brucegotchi", "WiFite", "WiFi Pass Recovery", "Config",
    T("Web Files", "Web-Dateien"), T("Back", "Zurueck"),
  };
  int sel = 0;
  while (true) {
    sel = submenu("WiFi", items, sel);
    if (sel < 0 || sel == (int)items.size() - 1) return;
    switch (sel) {
      case 0: appWifiConnect(); break;
      case 1: appWifiAp(); break;
      case 2: appWifiOff(); break;
      case 3: appApInfo(); break;
      case 4: appWifiAtks(); break;
      case 5: appBadPortal(); break;
      case 6: appPacketMonitor(); break;
      case 7: appChannelAnalyzer(); break;
      case 8: appDeauthDetect(); break;
      case 9: appArpWatch(); break;
      case 10: appArpHosts(); break;
      case 11: appRogueApDetect(); break;
      case 12: appJamNoise(); break;
      case 13: appWifiAudit(); break;
      case 14: bruceUnavailable("NetCut", T("Active ARP attack not included. Use NetCut Detect.", "Aktiver ARP-Angriff nicht enthalten. Nutze NetCut-Erkennung.")); break;
      case 15: appListenTcp(); break;
      case 16: appTcpClient("TCP Client", 80); break;
      case 17: bruceUnavailable("SOCKS4 Proxy", T("Proxy not ported.", "Proxy nicht portiert.")); break;
      case 18: appTcpClient("TelNET", 23); break;
      case 19: bruceUnavailable("SSH", T("SSH not ported.", "SSH nicht portiert.")); break;
      case 20: bruceUnavailable("Dual Band", T("ESP32-S3 is 2.4 GHz only.", "ESP32-S3 kann nur 2,4 GHz.")); break;
      case 21: bruceUnavailable("SDR", T("Needs RF hardware.", "Braucht RF-Hardware.")); break;
      case 22: bruceUnavailable("Scan Hosts", T("Host scan not ported.", "Host-Scan nicht portiert.")); break;
      case 23: bruceUnavailable("Wireguard", T("VPN not ported.", "VPN nicht portiert.")); break;
      case 24: bruceUnavailable("Responder", T("Credential capture not included. Use Rogue AP Detect.", "Credential-Capture nicht enthalten. Nutze Rogue-AP-Erkennung.")); break;
      case 25: bruceUnavailable("Brucegotchi", T("Pwnagotchi port not included.", "Pwnagotchi-Port nicht enthalten.")); break;
      case 26: bruceUnavailable("WiFite", T("Active attack not included. Use WiFi Audit.", "Aktiver Angriff nicht enthalten. Nutze WLAN-Audit.")); break;
      case 27: bruceUnavailable("Pass Recovery", T("Not ported.", "Nicht portiert.")); break;
      case 28: appSettings(); break;
      case 29: appWebFiles(); break;
    }
  }
}

// ---------------------------------------------------------------- BLE
static void appBruceBle() {
  int sel = 0;
  while (true) {
    sel = submenu("Bluetooth", {
      "BLE Scan", "BLE Sniffer", "BLE Spam", "Bad BLE", "BLE Keyboard",
      "Media Cmds", "iBeacon", "BLE Suite", "Ninebot", "Presenter mode",
      "Disconnect", T("Back", "Zurueck"),
    }, sel);
    if (sel < 0 || sel == 11) return;
    switch (sel) {
      case 0: appBleScan(); break;
      case 1: appBleScan(); break;
      case 2: appBleSpam(); break;
      case 3: appBadKb(); break;
      case 4: appBadKb(); break;
      case 5: bruceUnavailable("Media Cmds", T("HID media keys not ported.", "HID-Medientasten nicht portiert.")); break;
      case 6: appBleBeacon(); break;
      case 7: bruceUnavailable("BLE Suite", T("Bruce BLE suite is not ported.", "Bruce-BLE-Suite nicht portiert.")); break;
      case 8: bruceUnavailable("Ninebot", T("Scooter control not included.", "Scooter-Steuerung nicht enthalten.")); break;
      case 9: bruceUnavailable("Presenter", T("Presenter HID not ported.", "Presenter-HID nicht portiert.")); break;
      case 10: if (BLEDevice::getInitialized()) BLEDevice::deinit(true); popup("BLE", T("Stopped.", "Gestoppt.")); break;
    }
  }
}

// ---------------------------------------------------------------- IR
static void appBruceIr() {
  int sel = 0;
  while (true) {
    sel = submenu("Infrared", {
      "TV-B-Gone", "Custom IR", "IR Read", "IR Found", "IR Jammer", "Config",
      T("Back", "Zurueck"),
    }, sel);
    if (sel < 0 || sel == 6) return;
    switch (sel) {
      case 0: irBlast(); break;
      case 1: appInfrared(); break;
      case 2: irSniffer(); break;
      case 3: irFoundMenu(); break;
      case 4: bruceUnavailable("IR Jammer", T("Jamming is intentionally not included.", "Jamming ist absichtlich nicht enthalten.")); break;
      case 5: appSettings(); break;
    }
  }
}

// ---------------------------------------------------------------- Wire
static void appUartTerminal() {
  int rx = M5.Ex_I2C.getSDA();
  int tx = M5.Ex_I2C.getSCL();
  if (rx < 0) rx = 9;
  if (tx < 0) tx = 10;
  M5.Power.setExtOutput(true);
  Serial1.begin(115200, SERIAL_8N1, rx, tx);
  String log;
  waitRelease();
  while (true) {
    keepAwake();
    Key k = readKey();
    if (k == KeyBack) break;
    if (k == KeyOk) Serial1.print("\r\n");
    if (k == KeyDown) Serial1.print("?");
    while (Serial1.available()) {
      char c = (char)Serial1.read();
      log += (c >= 32 && c < 127) ? c : '.';
      if (log.length() > 240) log.remove(0, log.length() - 240);
    }
    M5.Display.fillScreen(DK_BG);
    M5.Display.setTextFont(1); M5.Display.setTextSize(1);
    M5.Display.setTextDatum(top_left); M5.Display.setTextColor(DK_WHITE, DK_BG);
    M5.Display.drawString(T("UART 115200  G9/G10", "UART 115200  G9/G10"), 4, 2);
    int y = 16;
    int start = log.length() > 120 ? log.length() - 120 : 0;
    for (int i = start; i < (int)log.length() && y < 124; i += 30) {
      M5.Display.drawString(log.substring(i, min((int)log.length(), i + 30)).c_str(), 4, y);
      y += 9;
    }
    delay(80);
  }
  Serial1.end();
  M5.Power.setExtOutput(false);
}

static void appMultimeter() {
  int pin = M5.Ex_I2C.getSDA();
  if (pin < 0) pin = 9;
  pinMode(pin, INPUT);
  M5.Power.setExtOutput(true);
  waitRelease();
  while (true) {
    keepAwake();
    Key k = readKey();
    if (k == KeyBack) break;
    int mv = analogReadMilliVolts(pin);
    int raw = analogRead(pin);
    M5.Display.fillScreen(DK_BG);
    M5.Display.setTextFont(1); M5.Display.setTextSize(1);
    M5.Display.setTextDatum(top_left); M5.Display.setTextColor(DK_WHITE, DK_BG);
    M5.Display.drawString(T("Multimeter (Grove SDA)", "Multimeter (Grove SDA)"), 4, 4);
    char b[48];
    snprintf(b, sizeof b, "%d mV", mv);
    M5.Display.setTextFont(2); M5.Display.drawString(b, 4, 30);
    M5.Display.setTextFont(1);
    snprintf(b, sizeof b, "raw %d  pin %d", raw, pin);
    M5.Display.drawString(b, 4, 58);
    M5.Display.drawString(T("measure against GND", "gegen GND messen"), 4, 78);
    M5.Display.drawString(T("hold M5: stop", "M5 halten: stopp"), 4, 96);
    delay(120);
  }
  M5.Power.setExtOutput(false);
}

static void appBruceWire() {
  int sel = 0;
  while (true) {
    sel = submenu("Wire Tools", {
      "UART Terminal", "I2C Bus", "Multimeter", "SPI Bus", "JTAG Scanner",
      "Logic Analyzer", "SUMP Mode", T("Back", "Zurueck"),
    }, sel);
    if (sel < 0 || sel == 7) return;
    switch (sel) {
      case 0: appUartTerminal(); break;
      case 1: appI2C(); break;
      case 2: appMultimeter(); break;
      case 3: bruceUnavailable("SPI Bus", T("SPI scan not ported.", "SPI-Scan nicht portiert.")); break;
      case 4: bruceUnavailable("JTAG Scanner", T("JTAG scan not ported.", "JTAG-Scan nicht portiert.")); break;
      case 5: bruceUnavailable("Logic Analyzer", T("Logic analyzer not ported.", "Logikanalysator nicht portiert.")); break;
      case 6: bruceUnavailable("SUMP Mode", T("SUMP logic capture not ported.", "SUMP-Logikaufnahme nicht portiert.")); break;
    }
  }
}

// ---------------------------------------------------------------- Clock / file / others
static void appFileBrowser() {
  while (true) {
    std::vector<String> items;
    File dir = LittleFS.open("/");
    File f = dir.openNextFile();
    while (f) {
      String n = f.name();
      if (n.startsWith("/")) n = n.substring(1);
      if (f.isDirectory()) items.push_back("[D] " + n);
      else items.push_back("    " + n + "  " + String((unsigned long)f.size()));
      f = dir.openNextFile();
    }
    if (items.empty()) items.push_back(T("(empty)", "(leer)"));
    items.push_back(T("Back", "Zurueck"));
    int sel = submenu(T("LittleFS", "LittleFS"), items, 0);
    if (sel < 0 || sel == (int)items.size() - 1) return;
    String entry = items[sel];
    if (entry.startsWith("[D]") || entry.startsWith("(empty)")) continue;
    String name = entry.substring(4);
    int sp = name.lastIndexOf("  ");
    if (sp > 0) name = name.substring(0, sp);
    String path = "/" + name;
    if (dialogYesNo(T("Delete file?", "Datei loeschen?"), path.c_str(), T("Cancel", "Abbrechen"), T("Delete", "Loeschen"))) {
      LittleFS.remove(path);
      popup(T("Deleted", "Geloescht"), path.c_str());
    }
  }
}

static void appBruceOthers() {
  int sel = 0;
  while (true) {
    sel = submenu("Others", {
      "BadUSB & HID", "Microphone", "QRCodes", "iButton", "Megalodon",
      T("Back", "Zurueck"),
    }, sel);
    if (sel < 0 || sel == 5) return;
    switch (sel) {
      case 0: appBadKb(); break;
      case 1: bruceUnavailable("Microphone", T("Mic capture not enabled on this board.", "Mikrofonaufnahme auf diesem Board nicht aktiv.")); break;
      case 2: bruceUnavailable("QRCodes", T("QR encoder not ported.", "QR-Encoder nicht portiert.")); break;
      case 3: bruceUnavailable("iButton", T("Needs 1-Wire hardware.", "Braucht 1-Wire-Hardware.")); break;
      case 4: bruceUnavailable("Megalodon", T("WiFi attack suite not included.", "WLAN-Angriffs-Suite nicht enthalten.")); break;
    }
  }
}

static void appBruceClock() {
  int sel = 0;
  while (true) {
    sel = submenu("Clock", {
      T("Clock", "Uhr"), T("Timer", "Timer"), T("Stopwatch", "Stoppuhr"),
      T("Back", "Zurueck"),
    }, sel);
    if (sel < 0 || sel == 3) return;
    if (sel == 0) appClock();
    else if (sel == 1) appTimer();
    else appStopwatch();
  }
}

static void appBruceFile() {
  int sel = 0;
  while (true) {
    sel = submenu("File", {
      "LittleFS", "WebUI", "Mass Storage", "Connect",
      T("Back", "Zurueck"),
    }, sel);
    if (sel < 0 || sel == 4) return;
    if (sel == 0) appFileBrowser();
    else if (sel == 1) appWebFiles();
    else if (sel == 2) bruceUnavailable("Mass Storage", T("USB MSC not ported.", "USB-MSC nicht portiert."));
    else bruceUnavailable("Connect", T("Serial file transfer not ported.", "Serielle Dateiuebertragung nicht portiert."));
  }
}

static void appBruceConfig() {
  int sel = 0;
  while (true) {
    sel = submenu("Config", {
      T("Display & UI", "Anzeige & UI"), "LED Config", "Audio Config",
      "System Config", "Power", "About", T("Back", "Zurueck"),
    }, sel);
    if (sel < 0 || sel == 6) return;
    switch (sel) {
      case 0: appSettings(); break;
      case 1: bruceUnavailable("LED Config", T("No addressable LED on this board.", "Keine adressierbare LED auf diesem Board.")); break;
      case 2: case 3: case 4: appSettings(); break;
      case 5: {
        char b[80];
        snprintf(b, sizeof b, "%s\nHeap %lu KB\nPSRAM %lu KB", "DeepKit BIOS 5.2",
                 (unsigned long)(ESP.getFreeHeap() / 1024), (unsigned long)(ESP.getFreePsram() / 1024));
        popup("Nyx", b, nullptr, 0, 0, 4000);
      } break;
    }
  }
}

static void appBruce() {
  int sel = 0;
  while (true) {
    sel = submenu("Bruce", {
      "WiFi", "Bluetooth", "RF", "NRF24", "LoRa", "FM", "Infrared", "Ethernet",
      "GPS", "RFID/NFC", "File", "Scripts", "Clock", "Others", "Wire Tools",
      "Config", T("Back", "Zurueck"),
    }, sel);
    if (sel < 0 || sel == 16) return;
    switch (sel) {
      case 0: appBruceWifi(); break;
      case 1: appBruceBle(); break;
      case 2: bruceUnavailable("RF", T("No CC1101 / Sub-GHz radio.", "Kein CC1101 / Sub-GHz-Funk.")); break;
      case 3: bruceUnavailable("NRF24", T("No NRF24 radio.", "Kein NRF24-Funk.")); break;
      case 4: bruceUnavailable("LoRa", T("No LoRa radio.", "Kein LoRa-Funk.")); break;
      case 5: bruceUnavailable("FM", T("No FM transceiver.", "Kein FM-Transceiver.")); break;
      case 6: appBruceIr(); break;
      case 7: bruceUnavailable("Ethernet", T("No W5500 / Ethernet.", "Kein W5500 / Ethernet.")); break;
      case 8: bruceUnavailable("GPS", T("No GPS module.", "Kein GPS-Modul.")); break;
      case 9: bruceUnavailable("RFID/NFC", T("No PN532 / RFID reader.", "Kein PN532 / RFID-Leser.")); break;
      case 10: appBruceFile(); break;
      case 11: bruceUnavailable("Scripts", T("JS interpreter not ported.", "JS-Interpreter nicht portiert.")); break;
      case 12: appBruceClock(); break;
      case 13: appBruceOthers(); break;
      case 14: appBruceWire(); break;
      case 15: appBruceConfig(); break;
    }
  }
}
