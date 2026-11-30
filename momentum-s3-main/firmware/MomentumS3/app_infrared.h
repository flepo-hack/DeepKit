// Infrared-App: Universal Remotes (Momentum-Layouts + Datenbanken), Lernen, gespeicherte Fernbedienungen
#pragma once
#include "views.h"
#include "ir.h"
#include "world_ir_codes.h"
#include <algorithm>

// Momentum infrared_brute_force: alle Signale mit passendem Namen senden
static bool bruteForce(const UniRemote& u, const char* btn) {
  int idx = -1;
  for (int i = 0; u.names[i]; i++) {
    if (!strcmp(u.names[i], btn)) { idx = i; break; }
  }
  int total = 0;
  for (int i = 0; i < u.sigCount; i++) if (u.sigs[i].name == idx) total++;
  if (idx < 0 || total == 0) { return false; }
  int done = 0;
  irBegin();
  waitRelease();
  for (int i = 0; i < u.sigCount; i++) {
    if (u.sigs[i].name != idx) continue;
    Key k = readKey();
    if (k == KeyBack || k == KeyOk) break;
    keepAwake();
    // Fortschritt (Hochformat 64x128)
    cv.clear();
    cv.setFont(FontPrimary);
    cv.drawStrAligned(32, 40, AlignCenter, AlignCenter, T("Sending","Sende"));
    cv.setFont(FontSecondary);
    cv.drawStrAligned(32, 54, AlignCenter, AlignCenter, btn);
    el_progress(4, 64, 56, (float)done / total);
    char b[24]; snprintf(b, sizeof b, "%d/%d", done, total);
    cv.drawStrAligned(32, 84, AlignCenter, AlignCenter, b);
    cv.drawStrAligned(32, 104, AlignCenter, AlignCenter, T("Hold M5","M5 halten"));
    cv.drawStrAligned(32, 114, AlignCenter, AlignCenter, T("to stop","zum Stop"));
    cv.flush();
    irSendDb(u.sigs[i]);
    done++;
    delay(30);
  }
  addXp(1);
  return true;
}

static void universalPanel(const UniRemote& u) {
  cv.setPortrait(true);
  int sel = 0;
  waitRelease();
  while (true) {
    Key k = readKey();
    if (k == KeyDown) { sel = (sel + 1) % u.itemCount; beep(3000, 5); }
    if (k == KeyUp) { sel = (sel + u.itemCount - 1) % u.itemCount; beep(3000, 5); }
    if (k == KeyBack) break;
    if (k == KeyOk) { beep(); if (!bruteForce(u, u.items[sel].name)) {} }
    cv.clear();
    cv.setFont(FontPrimary);
    cv.drawStr(u.tx, u.ty, u.title);
    for (int i = 0; i < u.iconCount; i++) if (u.icons[i].icon) cv.drawIcon(u.icons[i].x, u.icons[i].y, u.icons[i].icon);
    for (int i = 0; i < u.itemCount; i++) {
      const PanelItem& it = u.items[i];
      cv.drawIcon(it.x, it.y, i == sel ? it.hover : it.icon);
    }
    cv.flush();
    delay(20);
  }
  cv.setPortrait(false);
}

static void universalRemotes() {
  std::vector<String> items;
  for (int i = 0; i < UNI_REMOTE_COUNT; i++) items.push_back(UNI_REMOTES[i].title);
  int sel = 0;
  while (true) {
    sel = submenu(nullptr, items, sel);
    if (sel < 0) return;
    universalPanel(UNI_REMOTES[sel]);
  }
}

static String irDir() { if (!LittleFS.exists("/infrared")) LittleFS.mkdir("/infrared"); return "/infrared"; }
static std::vector<String> listFiles(const char* dir, const char* ext) {
  std::vector<String> out;
  File d = LittleFS.open(dir);
  if (!d) return out;
  File f = d.openNextFile();
  while (f) {
    String n = f.name();
    if (!f.isDirectory() && n.endsWith(ext)) out.push_back(n.substring(0, n.length() - strlen(ext)));
    f = d.openNextFile();
  }
  std::sort(out.begin(), out.end());
  return out;
}

// Signal senden mit kurzer "Sending"-Anzeige
static void sendWithUi(const IrFileSig& s) {
  irBegin();
  cv.clear();
  cv.drawIcon(0, 0, &I_InfraredLearnShort_128x31);
  cv.setFont(FontPrimary);
  cv.drawStrAligned(64, 44, AlignCenter, AlignCenter, T("Sending...","Sende..."));
  cv.setFont(FontSecondary);
  cv.drawStrAligned(64, 56, AlignCenter, AlignCenter, s.name.c_str());
  cv.flush();
  irSendFileSig(s);
  addXp(1);
}

// Lernen: wartet auf ein Signal; true wenn erhalten
static bool learnSignal(IrFileSig& out) {
  irRecvStart();
  waitRelease();
  bool got = false;
  while (true) {
    Key k = readKey();
    if (k == KeyBack) break;
    if (irRecvPoll(out)) { got = true; beep(2600, 40); break; }
    keepAwake();
    cv.clear();
    cv.drawIcon(0, 0, &I_InfraredLearnShort_128x31);
    cv.setFont(FontPrimary);
    cv.drawStrAligned(64, 38, AlignCenter, AlignCenter, T("Learning...","Lerne..."));
    cv.setFont(FontSecondary);
    cv.drawStrAligned(64, 50, AlignCenter, AlignCenter, T("Point the remote at IR port","Fernbedienung auf IR-Port"));
    cv.drawStrAligned(64, 60, AlignCenter, AlignCenter, T("and push the button","und Taste druecken"));
    if ((millis() / 500) % 2) cv.drawDisc(120, 40, 2);
    cv.flush();
    delay(20);
  }
  irRecvStop();
  return got;
}

static void saveLearned(IrFileSig sig, const char* remoteName = nullptr) {
  char rname[24] = "";
  if (remoteName) strlcpy(rname, remoteName, sizeof rname);
  else {
    auto files = listFiles(irDir().c_str(), ".ir");
    std::vector<String> opts = {T("+ New remote","+ Neue Fernbed.")};
    for (auto& f : files) opts.push_back(f);
    int c = submenu(T("Save to","Speichern unter"), opts);
    if (c < 0) return;
    if (c == 0) { snprintf(rname, sizeof rname, "Remote%d", (int)files.size() + 1); if (!textInput(T("Name the remote","Name der Fernbed."), rname, 20)) return; }
    else strlcpy(rname, opts[c].c_str(), sizeof rname);
  }
  char bname[24] = "";
  std::vector<IrFileSig> sigs;
  String path = irDir() + "/" + rname + ".ir";
  irLoadFile(path.c_str(), sigs);
  snprintf(bname, sizeof bname, "Button%d", (int)sigs.size() + 1);
  if (!textInput(T("Name the signal","Name des Signals"), bname, 20)) return;
  sig.name = bname;
  sigs.push_back(sig);
  if (irSaveFile(path.c_str(), sigs)) { addXp(3); popup(T("Saved!","Gespeichert!"), rname, &I_DolphinSaved_92x58, 0, 6, 1200); }
  else popup(T("Error","Fehler"), T("Could not save","Speichern fehlgeschlagen"));
}

static void learnNew(const char* remoteName = nullptr) {
  while (true) {
    IrFileSig sig;
    if (!learnSignal(sig)) return;
    while (true) {
      char info[40]; snprintf(info, sizeof info, T("RAW, %d samples","RAW, %d Werte"), (int)sig.raw.size());
      int c = submenu(info, {T("Send","Senden"), T("Save","Speichern"), T("Retry","Nochmal")});
      if (c < 0) return;
      if (c == 0) { sig.name = "Learned"; sendWithUi(sig); continue; }
      if (c == 1) { saveLearned(sig, remoteName); return; }
      if (c == 2) break;
    }
  }
}

static void openRemote(const String& name) {
  String path = irDir() + "/" + name + ".ir";
  int sel = 0;
  while (true) {
    std::vector<IrFileSig> sigs;
    irLoadFile(path.c_str(), sigs);
    std::vector<String> items;
    for (auto& s : sigs) items.push_back(s.name);
    items.push_back(T("+ Learn new button","+ Taste lernen"));
    items.push_back(T("Delete remote","Fernbed. loeschen"));
    sel = submenu(name.c_str(), items, sel);
    if (sel < 0) return;
    if (sel < (int)sigs.size()) { sendWithUi(sigs[sel]); continue; }
    if (sel == (int)sigs.size()) { learnNew(name.c_str()); continue; }
    if (dialogYesNo(T("Delete remote?","Loeschen?"), name.c_str(), T("Cancel","Abbrechen"), T("Delete","Loeschen"))) { LittleFS.remove(path); return; }
  }
}

static void savedRemotes() {
  while (true) {
    auto files = listFiles(irDir().c_str(), ".ir");
    if (files.empty()) { popup(T("No saved remotes","Keine gespeichert"), T("Learn one first or\nupload .ir via Web Files", "Erst lernen oder\n.ir per Web Files laden"), nullptr, 0, 0, 2500); return; }
    int c = submenu(T("Saved Remotes","Gespeicherte"), files);
    if (c < 0) return;
    openRemote(files[c]);
  }
}


// ---------------- IR discovery, blast, sniffer, found devices ----------------
// IR is one-way: "search nearby" blasts the known power codes and lets the
// user confirm the hit.  That is the only honest way to discover a device.

struct IrFound {
  String type;
  uint8_t proto;
  uint32_t a, b;
  uint32_t off;
  uint16_t len;
};

static const char* irFoundPath() { return "/ir/found.txt"; }
static void irFoundEnsureDir() { if (!LittleFS.exists("/ir")) LittleFS.mkdir("/ir"); }

static void irFoundAppend(const char* type, uint8_t proto, uint32_t a, uint32_t b,
                          uint32_t off = 0, uint16_t len = 0) {
  irFoundEnsureDir();
  File f = LittleFS.open(irFoundPath(), "a");
  if (!f) return;
  f.printf("%s|%u|%08lX|%08lX|%lu|%u\n", type, (unsigned)proto, (unsigned long)a,
           (unsigned long)b, (unsigned long)off, (unsigned)len);
  f.close();
}

static std::vector<IrFound> irFoundLoad() {
  std::vector<IrFound> out;
  File f = LittleFS.open(irFoundPath(), "r");
  if (!f) return out;
  while (f.available()) {
    String line = f.readStringUntil('\n');
    line.trim();
    int p1 = line.indexOf('|'), p2 = line.indexOf('|', p1 + 1), p3 = line.indexOf('|', p2 + 1);
    if (p1 < 0 || p2 < 0 || p3 < 0) continue;
    int p4 = line.indexOf('|', p3 + 1), p5 = line.indexOf('|', p4 + 1);
    IrFound r;
    r.type = line.substring(0, p1);
    r.proto = (uint8_t)line.substring(p1 + 1, p2).toInt();
    r.a = strtoul(line.substring(p2 + 1, p3).c_str(), nullptr, 16);
    r.b = strtoul((p4 < 0 ? line.substring(p3 + 1) : line.substring(p3 + 1, p4)).c_str(), nullptr, 16);
    r.off = p4 < 0 ? 0 : strtoul(line.substring(p4 + 1, p5 < 0 ? line.length() : p5).c_str(), nullptr, 10);
    r.len = (p5 < 0 || p4 < 0) ? 0 : (uint16_t)line.substring(p5 + 1).toInt();
    out.push_back(r);
  }
  f.close();
  return out;
}

static void irFoundClear() { LittleFS.remove(irFoundPath()); }

static String irFoundLabel(const IrFound& r) {
  char b[52];
  if (r.proto == 0) {
    snprintf(b, sizeof b, "%s  RAW %luk", r.type.c_str(), (unsigned long)(r.a / 1000));
  } else {
    const char* p = (r.proto < 15) ? PROTO_NAMES[r.proto] : "?";
    snprintf(b, sizeof b, "%s  %s  %04lX:%04lX", r.type.c_str(), p,
             (unsigned long)(r.a & 0xFFFF), (unsigned long)(r.b & 0xFFFF));
  }
  return String(b);
}

static void irFoundSend(const IrFound& r) {
  irBegin();
  if (r.proto == 0) {
    if (r.len == 0) {
      popup(T("Raw record", "Roh-Signal"), T("Re-learn this one.", "Neu lernen."));
      M5.Power.setExtOutput(false);
      return;
    }
    static uint16_t tmp[1024];
    int len = min((int)r.len, 1024);
    for (int i = 0; i < len; i++) tmp[i] = pgm_read_word(&IR_RAW[r.off + i]);
    irSendRaw(tmp, len, r.a);
  } else if (r.proto < 15) {
    irSendParsed(r.proto, r.a, r.b);
  }
  delay(80);
  M5.Power.setExtOutput(false);
}

static void irFoundMenu() {
  auto list = irFoundLoad();
  std::vector<String> items;
  for (auto& r : list) items.push_back(irFoundLabel(r));
  items.push_back(T("Clear all", "Alle loeschen"));
  int sel = submenu(T("Found devices", "Gefundene Geraete"), items);
  if (sel < 0) return;
  if (sel == (int)list.size()) {
    if (dialogYesNo(T("Clear found?", "Gefundene loeschen?"), T("Remove all saved IR hits.", "Alle IR-Treffer entfernen.")))
      irFoundClear();
    return;
  }
  irFoundSend(list[sel]);
  popup(T("Sent", "Gesendet"), irFoundLabel(list[sel]).c_str());
}

static int irPowerIndex(const UniRemote& u) {
  for (int i = 0; u.names[i]; i++)
    if (dk::irPowerName(u.names[i])) return i;
  return -1;
}

static std::vector<int> irCollectPower(const UniRemote& u, int pi) {
  std::vector<int> out;
  std::vector<String> seen;
  for (int i = 0; i < u.sigCount; i++) {
    const IrSig& s = u.sigs[i];
    if (s.name != pi) continue;
    char key[40];
    if (s.proto == 0) snprintf(key, sizeof key, "0:%lu:%lu:%u", (unsigned long)s.a, (unsigned long)s.off, (unsigned)s.len);
    else snprintf(key, sizeof key, "%u:%08lX:%08lX", (unsigned)s.proto, (unsigned long)s.a, (unsigned long)s.b);
    bool dup = false;
    for (auto& k : seen) if (k == key) { dup = true; break; }
    if (!dup) { seen.push_back(key); out.push_back(i); }
  }
  // most common consumer protocols first
  std::sort(out.begin(), out.end(), [&](int x, int y) {
    return dk::protocolRank(u.sigs[x].proto) < dk::protocolRank(u.sigs[y].proto);
  });
  return out;
}

static int irChooseRemote(const char* header) {
  std::vector<String> types;
  for (int i = 0; i < UNI_REMOTE_COUNT; i++) types.push_back(UNI_REMOTES[i].title);
  return submenu(header, types);
}

static void irDiscover(bool step) {
  int t = irChooseRemote(T("Search nearby IR", "IR in der Naehe"));
  if (t < 0) return;
  const UniRemote& u = UNI_REMOTES[t];
  int pi = irPowerIndex(u);
  if (pi < 0) { popup(T("No power code", "Kein Power-Code"), T("This database has no power button.", "Diese DB hat keinen Power-Knopf.")); return; }
  auto idx = irCollectPower(u, pi);
  if (idx.empty()) { popup(T("No signals", "Keine Signale"), u.title); return; }
  char msg[96];
  snprintf(msg, sizeof msg, T("%d power codes.\nPoint at the device.\nOK when it reacts.", "%d Power-Codes.\nAuf Geraet richten.\nOK wenn es reagiert."), (int)idx.size());
  if (!dialogYesNo(T("Start IR search", "IR-Suche starten"), msg, T("Cancel", "Abbrechen"), T("Start", "Start"))) return;
  uint8_t rep = S.irRepeat;
  S.irRepeat = 1;
  irBegin();
  waitRelease();
  int found = -1;
  for (int k = 0; k < (int)idx.size(); k++) {
    const IrSig& s = u.sigs[idx[k]];
    cv.clear();
    cv.setFont(FontPrimary);
    cv.drawStr(2, 9, T("IR search", "IR-Suche"));
    cv.setFont(FontSecondary);
    cv.drawStr(2, 22, u.title);
    char b[40];
    snprintf(b, sizeof b, "%d/%d  %s", k + 1, (int)idx.size(), s.proto ? PROTO_NAMES[s.proto] : "RAW");
    cv.drawStr(2, 34, b);
    cv.drawStr(2, 46, T("OK = it reacted", "OK = reagiert"));
    cv.drawStr(2, 56, T("Back = stop", "Back = Stop"));
    el_progress(2, 64, 124, (float)k / idx.size());
    cv.flush();
    irSendDb(s);
    keepAwake();
    uint32_t t0 = millis();
    uint32_t waitMs = step ? 4200 : 1300;
    Key kk = KeyNone;
    while (millis() - t0 < waitMs) {
      kk = readKey();
      if (kk == KeyOk || kk == KeyBack) break;
      delay(8);
    }
    if (kk == KeyOk) { found = idx[k]; break; }
    if (kk == KeyBack) break;
  }
  S.irRepeat = rep;
  M5.Power.setExtOutput(false);
  if (found >= 0) {
    const IrSig& s = u.sigs[found];
    irFoundAppend(u.title, s.proto, s.a, s.b, s.off, s.len);
    beep(3200, 60);
    popup(T("Found!", "Gefunden!"), T("Saved to Found devices.\nIR -> Found devices.", "In Gefundene gespeichert.\nIR -> Gefundene."), nullptr, 0, 0, 2600);
    addXp(3);
  }
}

static void irBlast() {
  int t = irChooseRemote(T("Blast power codes", "Power-Codes blasten"));
  if (t < 0) return;
  const UniRemote& u = UNI_REMOTES[t];
  int pi = irPowerIndex(u);
  if (pi < 0) { popup(T("No power code", "Kein Power-Code"), u.title); return; }
  auto idx = irCollectPower(u, pi);
  if (idx.empty()) { popup(T("No signals", "Keine Signale"), u.title); return; }
  if (!dialogYesNo(T("Blast?", "Blasten?"), T("Sends every power code.\nBack stops.", "Sendet jeden Power-Code.\nBack stoppt."), T("Cancel", "Abbrechen"), T("Start", "Start"))) return;
  uint8_t rep = S.irRepeat;
  S.irRepeat = 1;
  irBegin();
  waitRelease();
  for (int k = 0; k < (int)idx.size(); k++) {
    const IrSig& s = u.sigs[idx[k]];
    cv.clear();
    cv.setFont(FontPrimary);
    cv.drawStr(2, 9, T("IR blast", "IR-Blast"));
    cv.setFont(FontSecondary);
    cv.drawStr(2, 22, u.title);
    char b[40];
    snprintf(b, sizeof b, "%d/%d  %s", k + 1, (int)idx.size(), s.proto ? PROTO_NAMES[s.proto] : "RAW");
    cv.drawStr(2, 34, b);
    cv.drawStr(2, 50, T("Back = stop", "Back = Stop"));
    el_progress(2, 64, 124, (float)k / idx.size());
    cv.flush();
    irSendDb(s);
    keepAwake();
    delay(650);
    if (readKey() == KeyBack) break;
  }
  S.irRepeat = rep;
  M5.Power.setExtOutput(false);
  addXp(1);
}

static int irProtoFromDecode(decode_type_t t) {
  switch (t) {
    case NEC: return 1;
    case NEC_LIKE: return 2;
    case SAMSUNG: return 5;
    case RC6: return 6;
    case RC5: return 7;
    case RC5X: return 8;
    case SONY: return 9;
    case PANASONIC: return 12;
    case PIONEER: return 14;
    default: return -1;
  }
}

static String irMatchDecoded(const decode_results& r, int proto) {
  if (proto < 0) return "";
  for (int u = 0; u < UNI_REMOTE_COUNT; u++) {
    const UniRemote& rm = UNI_REMOTES[u];
    for (int i = 0; i < rm.sigCount; i++) {
      const IrSig& s = rm.sigs[i];
      if (s.proto != proto) continue;
      bool hit = (r.address == s.a && r.command == s.b);
      if (!hit && (uint32_t)r.value == s.a) hit = true;
      if (!hit && (uint32_t)r.value == s.b) hit = true;
      if (!hit && (uint32_t)r.value == ((s.a << 16) | (s.b & 0xFFFF))) hit = true;
      if (hit) return String(rm.title) + " / " + rm.names[s.name];
    }
  }
  return "";
}

static void irSniffer() {
  irRecvStart();
  waitRelease();
  String match, lastLine;
  uint32_t lastAt = 0;
  while (true) {
    Key k = readKey();
    if (k == KeyBack) break;
    decode_results res;
    if (irrecv->decode(&res)) {
      int proto = irProtoFromDecode(res.decode_type);
      match = irMatchDecoded(res, proto);
      char b[40];
      snprintf(b, sizeof b, "%s %d bit", typeToString(res.decode_type, true).c_str(), res.bits);
      lastLine = b;
      cv.clear();
      cv.setFont(FontPrimary);
      cv.drawStr(2, 9, T("IR sniffer", "IR-Schnueffler"));
      cv.setFont(FontSecondary);
      cv.drawStr(2, 22, b);
      snprintf(b, sizeof b, "A %04lX  C %04lX", (unsigned long)res.address, (unsigned long)res.command);
      cv.drawStr(2, 34, b);
      snprintf(b, sizeof b, "V %08lX%08lX", (unsigned long)(res.value >> 32), (unsigned long)res.value);
      cv.drawStr(2, 44, b);
      if (match.length()) cv.drawStr(2, 54, (String("* ") + match).c_str());
      else cv.drawStr(2, 54, T("no DB match", "kein DB-Treffer"));
      cv.drawStr(2, 60, T("OK = save  Back = exit", "OK = sichern  Back = raus"));
      cv.flush();
      if (k == KeyOk) {
        irFoundAppend("sniff", proto > 0 ? proto : 0, res.address, res.command);
        popup(T("Saved", "Gesichert"), lastLine.c_str());
        addXp(1);
      }
      irrecv->resume();
      lastAt = millis();
    }
    if (lastAt && millis() - lastAt > 4000) { lastAt = 0; }
    keepAwake();
    delay(18);
  }
  irRecvStop();
}

// Full TV-B-Gone database from Bruce (WORLD_IR_CODES.h).
// Sends the real regional power-code tables; no fake entries.
static uint8_t irBitsLeft = 0, irBits = 0, irCodePtr = 0;
static const IrCode* irCode = nullptr;

static uint8_t irReadBits(uint8_t count) {
  uint8_t tmp = 0;
  while (count--) {
    if (irBitsLeft == 0) {
      irBits = irCode->codes[irCodePtr++];
      irBitsLeft = 8;
    }
    tmp = (uint8_t)((tmp << 1) | ((irBits >> --irBitsLeft) & 1));
  }
  return tmp;
}

static void irSendBruceParsed(const IrCode* c) {
  uint16_t raw[300];
  irCode = c;
  irCodePtr = 0;
  irBitsLeft = 0;
  for (uint8_t k = 0; k < c->numpairs; k++) {
    uint16_t ti = (uint16_t)(irReadBits(c->bitcompression) * 2);
    raw[k * 2] = (uint16_t)(c->times[ti] * 10);
    raw[k * 2 + 1] = (uint16_t)(c->times[ti + 1] * 10);
  }
  irsend.sendRaw(raw, c->numpairs * 2, c->timer_val);
}

static void irSendBruceRaw(const RawIrCode* c) {
  uint16_t raw[300];
  for (uint8_t k = 0; k < c->numpairs; k++) {
    raw[k * 2] = (uint16_t)c->times[k * 2];
    raw[k * 2 + 1] = (uint16_t)c->times[k * 2 + 1];
  }
  irsend.sendRaw(raw, c->numpairs * 2, c->timer_val);
}

static void irTvBGoneFull() {
  int region = submenu(T("TV-B-Gone full", "TV-B-Gone komplett"),
                       {T("North America / Asia", "Nordamerika / Asien"),
                        T("Europe / AU / NZ", "Europa / AU / NZ")}, 0);
  if (region < 0) return;
  if (!dialogYesNo(T("Send full TV-B-Gone?", "TV-B-Gone komplett senden?"),
                   T("Real regional power codes.\nBack stops.", "Echte regionale Power-Codes.\nBack stoppt."),
                   T("Cancel", "Abbrechen"), T("Start", "Start"))) return;
  irBegin();
  waitRelease();
  const IrCode* const* codes = region ? EUpowerCodes : NApowerCodes;
  uint8_t total = region ? num_EUcodes : num_NAcodes;
  for (uint8_t i = 0; i < total; i++) {
    cv.clear();
    cv.setFont(FontPrimary);
    cv.drawStr(2, 9, T("TV-B-Gone", "TV-B-Gone"));
    cv.setFont(FontSecondary);
    char b[40];
    snprintf(b, sizeof b, "%u/%u  %s", (unsigned)(i + 1), (unsigned)total,
             region ? "EU" : "NA");
    cv.drawStr(2, 24, b);
    cv.drawStr(2, 40, T("Back = stop", "Back = Stop"));
    el_progress(2, 58, 124, (float)i / total);
    cv.flush();
    irSendBruceParsed(codes[i]);
    keepAwake();
    delay(20);
    Key k = readKey();
    if (k == KeyBack || k == KeyOk) break;
  }
  M5.Power.setExtOutput(false);
  addXp(2);
}

static void irUniversalFull() {
  if (!dialogYesNo(T("Send universal codes?", "Universal-Codes senden?"),
                   T("All parsed + raw codes.\nBack stops.", "Alle parsed + raw Codes.\nBack stoppt."),
                   T("Cancel", "Abbrechen"), T("Start", "Start"))) return;
  irBegin();
  waitRelease();
  int total = num_UniversalParsedCodes + num_UniversalRawCodes;
  int done = 0;
  for (uint8_t i = 0; i < num_UniversalParsedCodes; i++) {
    cv.clear();
    cv.setFont(FontPrimary);
    cv.drawStr(2, 9, T("Universal IR", "Universal-IR"));
    cv.setFont(FontSecondary);
    char b[40];
    snprintf(b, sizeof b, "%d/%d  parsed", done + 1, total);
    cv.drawStr(2, 24, b);
    cv.drawStr(2, 40, T("Back = stop", "Back = Stop"));
    el_progress(2, 58, 124, (float)done / total);
    cv.flush();
    irSendBruceParsed(UniversalParsedCodes[i]);
    done++;
    keepAwake();
    delay(20);
    Key k = readKey();
    if (k == KeyBack || k == KeyOk) { M5.Power.setExtOutput(false); return; }
  }
  for (uint8_t i = 0; i < num_UniversalRawCodes; i++) {
    cv.clear();
    cv.setFont(FontPrimary);
    cv.drawStr(2, 9, T("Universal IR", "Universal-IR"));
    cv.setFont(FontSecondary);
    char b[40];
    snprintf(b, sizeof b, "%d/%d  raw", done + 1, total);
    cv.drawStr(2, 24, b);
    cv.drawStr(2, 40, T("Back = stop", "Back = Stop"));
    el_progress(2, 58, 124, (float)done / total);
    cv.flush();
    irSendBruceRaw(UniversalRawCodes[i]);
    done++;
    keepAwake();
    delay(20);
    Key k = readKey();
    if (k == KeyBack || k == KeyOk) { M5.Power.setExtOutput(false); return; }
  }
  M5.Power.setExtOutput(false);
  addXp(2);
}

static void appInfrared() {
  int sel = 0;
  while (true) {
    sel = submenu(nullptr, {T("Search nearby (smart)","In der Naehe suchen"), T("Step scan","Schritt-Scan"),
                            T("Blast power codes","Power-Codes blasten"), T("IR sniffer","IR-Schnueffler"),
                            T("Found devices","Gefundene Geraete"), T("Universal Remotes","Universal-Fernbed."),
                            T("Learn New Remote","Neue lernen"), T("Saved Remotes","Gespeicherte"),
                            T("Signal Repeat","Signal-Wiederhol."),
                            T("TV-B-Gone full DB","TV-B-Gone komplett"),
                            T("Universal codes full DB","Universal-Codes komplett")}, sel);
    if (sel < 0) return;
    if (sel == 0) irDiscover(false);
    if (sel == 1) irDiscover(true);
    if (sel == 2) irBlast();
    if (sel == 3) irSniffer();
    if (sel == 4) irFoundMenu();
    if (sel == 5) universalRemotes();
    if (sel == 6) learnNew();
    if (sel == 7) savedRemotes();
    if (sel == 8) {
      std::vector<VarItem> v = {{T("Repeat each signal","Signal wiederholen"), [] { return String(S.irRepeat) + "x"; }, [](int) { S.irRepeat = S.irRepeat % 3 + 1; }}};
      varItemList("IR", v);
    }
    if (sel == 9) irTvBGoneFull();
    if (sel == 10) irUniversalFull();
  }
}
