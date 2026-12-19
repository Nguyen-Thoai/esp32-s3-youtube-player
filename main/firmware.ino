// Buid For ESP32 S3 1.9" Parallel 8 Bit
// By Nguyen Thoai
#define LGFX_USE_V1
#include <WiFi.h>
#include <WiFiUdp.h>
#include <WiFiClientSecure.h>
#include "esp_random.h"
#include <AsyncUDP.h>
#include <Preferences.h>
#include <WiFiManager.h>
#include <LovyanGFX.hpp>
#include <JPEGDEC.h>
#include "driver/gpio.h"
#include "driver/i2s_std.h"
#include "freertos/stream_buffer.h"
#include "freertos/ringbuf.h"
#include <lwip/sockets.h>
#include "esp_timer.h"
#include "esp_sleep.h"
#include "driver/rtc_io.h"

const char* AP_NAME = "ESP32_S3";
const char* AUTH_KEY = "342e6dc687efbf0522bd52a294510294c9f1035cdda5a699c0f92118acaa0354";
#define TLS_VERIFY 1
const uint16_t SERVER_PORT_DEFAULT = 8080;
const uint16_t BEACON_PORT = 8081;
const uint16_t UDP_PORT = 8082;
const int FRAG = 1200;

volatile bool serialLog = false;
#define LOGF(...) do { if (serialLog) Serial.printf(__VA_ARGS__); } while (0)

#define PIN_POWER_ON 15
#define PIN_BAT 4
#define BAT_DIV 2
#define BAT_CAL 1.000f
#define BAT_SAMPLES 64
#define BAT_EVERY_MS 10000
#define PIN_ENC_A 11
#define PIN_ENC_B 12
#define PIN_ENC_SW 10
#define ENC_STEPS 2
#define PIN_AUX_BACK 14
#define PIN_AUX_HOME 0
#define PIN_I2S_BCLK 2
#define PIN_I2S_LRC 1
#define PIN_I2S_DIN 3

#define AUDIO_RATE 16000
#define ABUF_SZ (1536 * 1024)
#define AMAX 4096
#define START_MS 600
#define REBUF_MS 1500
#define DMA_DESC 6
#define DMA_FRAMES 256
#define RXRB_SZ (192 * 1024)

const uint32_t LONG_PRESS_MS = 500;
const uint32_t VLONG_PRESS_MS = 1800;
const uint32_t SW_WOBBLE_MS = 80;
const uint8_t  DEBOUNCE_MS = 8;

const size_t JMAX = 65536;
const size_t UIMAX = 112 * 1024;
const size_t LBUF_SZ = 24576;
const size_t VR_SZ = 4096 * 1024;
const int VQ_N = 220;
const int NUI = 3;
const int SCR_W = 320, SCR_H = 170;
const uint16_t KEYC = 0xF81F;
const uint32_t AUDIO_FALLBACK_MS = 15000;

struct Key {
  int8_t pin;
  bool down;
  uint8_t cnt;
  uint32_t t0;
  bool rotated, longSent, vlongSent;
};

struct Assembly {
  bool have;
  uint16_t fid;
  uint8_t got, cnt;
  uint32_t pts, total;
};

typedef bool (*CheckFn)(char*, size_t);

const int NAT_H_MAX = 720, NAT_ITEMS = 64, NAT_HDR_H = 31;
struct NItem { uint16_t x, y, w, h, scroll; };
struct NMenu {
  uint8_t grid, accel;
  uint16_t animMs, count, contentH, viewH, barX, barW, barTrack, barThumb, maxScroll;
  NItem it[NAT_ITEMS];
};
struct NRect { float x, y, w, h, scroll; };


class LGFX : public lgfx::LGFX_Device {
  lgfx::Bus_Parallel8 _bus_instance;
  lgfx::Panel_ST7789 _panel_instance;
  lgfx::Light_PWM _light_instance;

public:
  LGFX(void) {
    {
      auto cfg = _bus_instance.config();
      cfg.freq_write = 20000000;
      cfg.pin_wr = 8;
      cfg.pin_rd = 9;
      cfg.pin_rs = 7;
      cfg.pin_d0 = 39;
      cfg.pin_d1 = 40;
      cfg.pin_d2 = 41;
      cfg.pin_d3 = 42;
      cfg.pin_d4 = 45;
      cfg.pin_d5 = 46;
      cfg.pin_d6 = 47;
      cfg.pin_d7 = 48;
      _bus_instance.config(cfg);
      _panel_instance.setBus(&_bus_instance);
    }
    {
      auto cfg = _panel_instance.config();
      cfg.pin_cs = 6;
      cfg.pin_rst = 5;
      cfg.pin_busy = -1;
      cfg.panel_width = 170;
      cfg.panel_height = 320;
      cfg.offset_x = 35;
      cfg.offset_y = 0;
      cfg.offset_rotation = 1;
      cfg.readable = false;
      cfg.invert = true;
      cfg.rgb_order = false;
      cfg.dlen_16bit = false;
      cfg.bus_shared = false;
      _panel_instance.config(cfg);
    }
    {
      auto cfg = _light_instance.config();
      cfg.pin_bl = 38;
      cfg.invert = false;
      cfg.freq = 22000;
      cfg.pwm_channel = 7;
      _light_instance.config(cfg);
      _panel_instance.setLight(&_light_instance);
    }
    setPanel(&_panel_instance);
  }
};

class Link {
public:
  WiFiClient plain;
  WiFiClientSecure tls;
  WiFiClient* c = &plain;
  bool ws = false, drop = false;
  uint8_t hb[10];
  int hbn = 0;
  uint32_t remain = 0;

  void stop() {
    plain.stop();
    tls.stop();
    c = &plain; ws = false; drop = false; hbn = 0; remain = 0;
  }
  bool connected() { return c->connected(); }
  int fd() { return c == &plain ? plain.fd() : -1; }

  int available() {
    if (!ws) return c->available();
    for (;;) {
      if (remain) {
        int a = c->available();
        if (a <= 0) return 0;
        if (!drop) return a < (int)remain ? a : (int)remain;
        while (a-- > 0 && remain) { c->read(); remain--; }
        continue;
      }
      while (hbn < 2) { if (!c->available()) return 0; hb[hbn++] = c->read(); }
      int ext = (hb[1] & 0x7F) == 126 ? 2 : (hb[1] & 0x7F) == 127 ? 8 : 0;
      if (hb[1] & 0x80) { c->stop(); return 0; }
      while (hbn < 2 + ext) { if (!c->available()) return 0; hb[hbn++] = c->read(); }
      uint32_t len = hb[1] & 0x7F;
      if (ext == 2) len = ((uint32_t)hb[2] << 8) | hb[3];
      else if (ext == 8) len = ((uint32_t)hb[6] << 24) | ((uint32_t)hb[7] << 16) | ((uint32_t)hb[8] << 8) | hb[9];
      uint8_t op = hb[0] & 0x0F;
      hbn = 0;
      if (op == 8) { c->stop(); return 0; }
      drop = op > 2;
      remain = len;
    }
  }

  int read(uint8_t* dst, size_t n) {
    if (!ws) return c->read(dst, n);
    int a = available();
    if (a <= 0) return 0;
    if ((size_t)a > n) a = (int)n;
    int r = c->read(dst, a);
    if (r > 0) remain -= r;
    return r;
  }

  size_t write(const uint8_t* b, size_t n) {
    if (!ws) return c->write(b, n);
    size_t done = 0;
    while (done < n) {
      size_t k = n - done > 120 ? 120 : n - done;
      uint8_t f[6 + 120];
      uint32_t m = esp_random();
      const uint8_t* mk = (const uint8_t*)&m;
      f[0] = 0x82;
      f[1] = 0x80 | (uint8_t)k;
      memcpy(f + 2, mk, 4);
      for (size_t i = 0; i < k; i++) f[6 + i] = b[done + i] ^ mk[i & 3];
      c->write(f, 6 + k);
      done += k;
    }
    return n;
  }
};

LGFX tft;
Link client;
WiFiUDP udp;
AsyncUDP aud;
JPEGDEC jpeg;

Preferences prefs;
String serverIp = "";
uint16_t serverPort = SERVER_PORT_DEFAULT;
bool serverManual = false;

portMUX_TYPE mux = portMUX_INITIALIZER_UNLOCKED;
portMUX_TYPE clkMux = portMUX_INITIALIZER_UNLOCKED;
TaskHandle_t dispTask = nullptr;
TaskHandle_t audioTaskH = nullptr;
TaskHandle_t keysTaskH = nullptr;
TaskHandle_t netTaskH = nullptr;
TaskHandle_t udpTaskH = nullptr;
QueueHandle_t brightQ = nullptr;
SemaphoreHandle_t aMtx = nullptr;

RingbufHandle_t rxRb = nullptr;
StaticRingbuffer_t rxRbStruct;
volatile uint32_t stRxDrop = 0;
volatile uint32_t serverAddr = 0;
volatile bool wsMode = false;

StreamBufferHandle_t abuf = nullptr;
StaticStreamBuffer_t abufStruct;
i2s_chan_handle_t i2sTx = nullptr;
uint8_t atmp[AMAX + 8];
volatile uint32_t gainQ8 = 0;

volatile uint16_t curSess = 0;
volatile bool active = false;
volatile bool audioMode = false;
volatile bool paused = false;
volatile bool ended = false;
volatile bool aEnded = false;
volatile uint32_t epoch = 0;
volatile uint32_t aWritten = 0;
volatile int64_t aPlayEndUs = 0;
volatile int64_t aPausePosUs = 0;
volatile bool audioStarted = false;
volatile bool vidWait = false;
volatile uint32_t aRate = AUDIO_RATE;
volatile uint32_t wantRate = AUDIO_RATE;
volatile uint32_t lastPts = 0;
volatile uint32_t sessT0 = 0;
volatile bool swStarted = false;
volatile bool portalUsed = false;
volatile int32_t swBase = 0;
volatile int64_t swT0 = 0;
volatile uint32_t decEmaUs = 20000;

const int VIZ_N = 32, VIZ_Y = 99, VIZ_H = 32, VIZ_BASE = 130 - VIZ_Y;
const int VFFT = 1024, VRING = 8192;
const uint32_t VIZ_MS = 16;
int16_t vizRing[VRING];
volatile bool vizOn = false;

static inline int64_t audioPosUsLocked(int64_t nowUs) {
  int64_t ahead = aPlayEndUs - nowUs;
  if (ahead < 0) ahead = 0;
  uint32_t r = aRate;
  int64_t p = (int64_t)aWritten * 1000000LL / (r ? r : AUDIO_RATE) - ahead;
  return p < 0 ? 0 : p;
}

int32_t clockMs() {
  int32_t r;
  portENTER_CRITICAL(&clkMux);
  if (audioMode) {
    if (!audioStarted) {
      r = 0;
    } else {
      int64_t us = paused ? aPausePosUs : audioPosUsLocked(esp_timer_get_time());
      r = (int32_t)(us / 1000);
    }
  } else if (!swStarted) {
    r = 0;
  } else if (paused) {
    r = swBase;
  } else {
    r = swBase + (int32_t)((esp_timer_get_time() - swT0) / 1000);
  }
  portEXIT_CRITICAL(&clkMux);
  return r;
}

struct VFrame { uint32_t off, len, pts; };
VFrame vq[VQ_N];
int vTail = 0, vCount = 0;
volatile bool haveShown = false;
uint8_t* vr = nullptr;
uint8_t* asmBuf = nullptr;
uint32_t vWpos = 0;
SemaphoreHandle_t vMtx;
volatile bool redraw = false;
volatile bool videoMode = false;

volatile uint32_t stShown = 0;
volatile uint32_t stDropped = 0;
volatile uint32_t stDecUs = 0;
volatile uint32_t stRx = 0;
volatile uint32_t stFrameLost = 0;
volatile uint32_t stAudioGap = 0;
volatile uint32_t stUnderrun = 0;
volatile uint32_t stAudioOvf = 0;

bool vAlloc(uint32_t len, uint32_t& off) {
  int cnt;
  uint32_t rpos;
  portENTER_CRITICAL(&mux);
  cnt = vCount;
  rpos = cnt ? vq[vTail].off : 0;
  portEXIT_CRITICAL(&mux);
  if (cnt >= VQ_N) return false;
  if (cnt == 0) vWpos = 0;
  if (vWpos >= rpos) {
    if ((size_t)vWpos + len <= VR_SZ) { off = vWpos; return true; }
    if (len < rpos) { off = 0; return true; }
    return false;
  }
  if (len < rpos - vWpos) { off = vWpos; return true; }
  return false;
}

bool vCommit(uint32_t off, uint32_t len, uint32_t pts, uint16_t sess) {
  bool ok = false;
  portENTER_CRITICAL(&mux);
  if (sess == curSess && vCount < VQ_N) {
    vq[(vTail + vCount) % VQ_N] = {off, len, pts};
    vCount++;
    vWpos = off + len;
    ok = true;
  }
  portEXIT_CRITICAL(&mux);
  return ok;
}

uint8_t* uiBuf[NUI];
uint32_t uiLen[NUI];
char uiKind[NUI];
volatile int uiReady = -1;
volatile int uiShowing = -1;

struct Layer { uint16_t* buf; size_t cap; int x, y, w, h; bool on; };
Layer layers[2];
SemaphoreHandle_t layerMtx;
volatile bool useLayers = false;
uint16_t* fb = nullptr;
uint8_t* lbuf = nullptr;

char statusMsg[128] = "";
bool statusDirty = false;

inline void wakeDisplay() {
  if (dispTask) xTaskNotifyGive(dispTask);
}

inline void wakeAudio() {
  if (audioTaskH) xTaskNotifyGive(audioTaskH);
}

extern volatile bool nOn, progOn;
static inline void nOnOff() { nOn = false; progOn = false; }

void postStatus(const char* s) {
  bool changed = false;
  portENTER_CRITICAL(&mux);
  if (strcmp(s, statusMsg) != 0) {
    strncpy(statusMsg, s, sizeof(statusMsg) - 1);
    statusMsg[sizeof(statusMsg) - 1] = 0;
    statusDirty = true;
    uiReady = -1;
    videoMode = false;
    nOnOff();
    changed = true;
  }
  portEXIT_CRITICAL(&mux);
  if (changed) wakeDisplay();
}

int pickFreeUI() {
  int r = 0;
  portENTER_CRITICAL(&mux);
  for (int i = 0; i < NUI; i++) {
    if (i != uiReady && i != uiShowing) { r = i; break; }
  }
  portEXIT_CRITICAL(&mux);
  return r;
}

void commitUI(int i, uint32_t len, char kind) {
  portENTER_CRITICAL(&mux);
  uiLen[i] = len;
  uiKind[i] = kind;
  uiReady = i;
  videoMode = false;
  nOnOff();
  statusMsg[0] = 0;
  statusDirty = false;
  portEXIT_CRITICAL(&mux);
  wakeDisplay();
}

const int PROG_Y0 = 133, PROG_H = 28;
const uint16_t C_BG = 0x0862, C_PANEL = 0x10C4, C_SEL = 0x2148, C_ACC = 0xFA27, C_WHITE = 0xF7DF;

static inline uint16_t mix565(uint16_t a, uint16_t b, int t) {
  int r = (a >> 11) + ((((b >> 11) - (a >> 11)) * t) >> 8);
  int g = ((a >> 5) & 63) + (((((b >> 5) & 63) - ((a >> 5) & 63)) * t) >> 8);
  int bl = (a & 31) + ((((b & 31) - (a & 31)) * t) >> 8);
  return (uint16_t)((r << 11) | (g << 5) | bl);
}

static inline uint16_t natTint(uint16_t p) {
  if (p == C_BG || p == C_PANEL) return C_SEL;
  int r = p >> 11, g = (p >> 5) & 63, b = p & 31;
  if (r >= 20 || g >= 40 || b >= 20) return p;
  r += 2; g += 4; b += 4;
  return (uint16_t)((r << 11) | (g << 5) | b);
}

static int rrCover(int px, int py, int w, int h, int r) {
  if (px < 0 || py < 0 || px >= w || py >= h) return 0;
  float x = px + 0.5f, y = py + 0.5f;
  float dx = x < r ? r - x : (x > w - r ? x - (w - r) : 0);
  float dy = y < r ? r - y : (y > h - r ? y - (h - r) : 0);
  if (dx <= 0 || dy <= 0) return 256;
  float c = r - sqrtf(dx * dx + dy * dy) + 0.5f;
  return c <= 0 ? 0 : (c >= 1 ? 256 : (int)(c * 256));
}

static void natCompose(uint16_t* out, const uint16_t* hdr, const uint16_t* a, const uint16_t* b,
                       const NMenu& m, int idx, const NRect& rc) {
  memcpy(out, hdr, (size_t)320 * NAT_HDR_H * 2);
  int scroll = (int)(rc.scroll + 0.5f);
  int viewEnd = NAT_HDR_H + m.viewH;
  if (viewEnd > 170) viewEnd = 170;
  for (int y = NAT_HDR_H; y < 170; y++) {
    int cy = y - NAT_HDR_H + scroll;
    uint16_t* d = out + y * 320;
    if (y < viewEnd && cy < m.contentH) memcpy(d, a + cy * 320, 640);
    else for (int x = 0; x < 320; x++) d[x] = C_BG;
  }
  const NItem& s = m.it[idx];
  for (int cy = s.y; cy < s.y + s.h && cy < m.contentH; cy++) {
    int y = cy - scroll + NAT_HDR_H;
    if (y >= NAT_HDR_H && y < viewEnd) memcpy(out + y * 320 + s.x, b + cy * 320 + s.x, (size_t)s.w * 2);
  }
  int hx = (int)(rc.x + 0.5f), hy = (int)(rc.y - rc.scroll + 0.5f) + NAT_HDR_H;
  int hw = (int)(rc.w + 0.5f), hh = (int)(rc.h + 0.5f);
  int rad = m.grid ? 11 : 8;
  for (int py = 0; py < hh; py++) {
    int y = hy + py;
    if (y < NAT_HDR_H || y >= viewEnd) continue;
    bool edgeRow = py < rad || py >= hh - rad;
    for (int px = 0; px < hw; px++) {
      int x = hx + px;
      if (x < 0 || x >= 320) continue;
      bool edge = px < rad || px >= hw - rad;
      int outer = (edge && edgeRow) ? rrCover(px, py, hw, hh, rad) : 256;
      if (!outer) continue;
      uint16_t base = out[y * 320 + x];
      uint16_t c = natTint(base);
      if (m.grid && (edgeRow || edge)) {
        int inner = rrCover(px - 2, py - 2, hw - 4, hh - 4, rad - 2);
        if (inner < 256) c = mix565(c, C_ACC, 256 - inner);
      } else if (!m.grid && px < 3 && py >= 5 && py <= hh - 6) {
        c = C_ACC;
      }
      out[y * 320 + x] = outer >= 256 ? c : mix565(base, c, outer);
    }
  }
  if (m.barThumb && m.maxScroll) {
    int ty = NAT_HDR_H + (m.barTrack - m.barThumb) * scroll / m.maxScroll;
    for (int y = NAT_HDR_H; y <= NAT_HDR_H + m.barTrack && y < 170; y++)
      for (int x = m.barX; x < m.barX + m.barW; x++) {
        uint16_t p = mix565(out[y * 320 + x], 0xFFFF, 25);
        if (y >= ty && y <= ty + m.barThumb) p = mix565(p, 0xFFFF, 140);
        out[y * 320 + x] = p;
      }
  }
}

static NRect natItemRect(const NMenu& m, int i) {
  const NItem& s = m.it[i];
  return {(float)s.x, (float)s.y, (float)s.w, (float)s.h, (float)s.scroll};
}

static NRect natLerp(const NRect& a, const NRect& b, float t) {
  float e = 1 - (1 - t) * (1 - t) * (1 - t);
  return {a.x + (b.x - a.x) * e, a.y + (b.y - a.y) * e, a.w + (b.w - a.w) * e,
          a.h + (b.h - a.h) * e, a.scroll + (b.scroll - a.scroll) * e};
}

static void progDraw(uint16_t* out, const uint16_t* base, const uint16_t* atlas, int gw, int gh,
                     const uint8_t* adv, uint32_t posMs, uint32_t durMs) {
  memcpy(out + PROG_Y0 * 320, base, (size_t)320 * PROG_H * 2);
  const int bx0 = 12, bx1 = 308, by = 138;
  float f = durMs ? (float)posMs / durMs : 0;
  if (f > 1) f = 1;
  int px = bx0 + (int)((bx1 - bx0) * f + 0.5f);
  if (px < bx0 + 3) px = bx0 + 3;
  for (int y = by - 2; y <= by + 2; y++)
    for (int x = bx0; x <= px; x++) {
      if ((y == by - 2 || y == by + 2) && (x == bx0 || x == px)) continue;
      out[y * 320 + x] = C_ACC;
    }
  for (int y = by - 5; y <= by + 5; y++)
    for (int x = px - 5; x <= px + 5 && x < 320; x++) {
      float dx = x - px, dy = y - by;
      float c = 6.0f - sqrtf(dx * dx + dy * dy);
      if (c <= 0) continue;
      out[y * 320 + x] = c >= 1 ? C_WHITE : mix565(out[y * 320 + x], C_WHITE, (int)(c * 256));
    }
  uint32_t s = posMs / 1000;
  char t[16];
  if (s >= 3600) snprintf(t, sizeof(t), "%u:%02u:%02u", (unsigned)(s / 3600), (unsigned)(s / 60 % 60), (unsigned)(s % 60));
  else snprintf(t, sizeof(t), "%u:%02u", (unsigned)(s / 60), (unsigned)(s % 60));
  int tx = bx0;
  for (char* p = t; *p; p++) {
    int g = *p == ':' ? 10 : *p - '0';
    for (int y = 0; y < gh; y++)
      for (int x = 0; x < gw; x++) {
        uint16_t v = atlas[y * gw * 11 + g * gw + x];
        if (v != C_BG) out[(by + 7 + y) * 320 + tx + x] = v;
      }
    tx += adv[g];
  }
}

void natKey(char c);
uint8_t* allocBig(size_t bytes);

bool rleDecode(const uint8_t* src, size_t n, uint16_t* dst, size_t npx) {
  size_t i = 0, o = 0;
  while (i < n && o < npx) {
    uint8_t c = src[i++];
    if (c < 128) {
      size_t cnt = (size_t)c + 1;
      if (i + 2 > n) return false;
      uint16_t v = (uint16_t)src[i] | ((uint16_t)src[i + 1] << 8);
      i += 2;
      if (o + cnt > npx) cnt = npx - o;
      for (size_t k = 0; k < cnt; k++) dst[o++] = v;
    } else {
      size_t cnt = (size_t)c - 127;
      if (i + cnt * 2 > n) return false;
      size_t take = cnt;
      if (o + take > npx) take = npx - o;
      memcpy(dst + o, src + i, take * 2);
      i += cnt * 2;
      o += take;
    }
  }
  return o == npx;
}

void applyLayer(const uint8_t* p, size_t len) {
  int id = p[0];
  if (id > 1) return;
  int x = (p[1] << 8) | p[2];
  int y = (p[3] << 8) | p[4];
  int w = (p[5] << 8) | p[6];
  int h = (p[7] << 8) | p[8];
  Layer& L = layers[id];
  xSemaphoreTake(layerMtx, portMAX_DELAY);
  if (w == 0 || h == 0 || (size_t)w * h > L.cap || !L.buf) {
    L.on = false;
  } else if (rleDecode(p + 9, len - 9, L.buf, (size_t)w * h)) {
    for (size_t i = 0; i < (size_t)w * h; i++) L.buf[i] = __builtin_bswap16(L.buf[i]);
    L.x = x; L.y = y; L.w = w; L.h = h;
    L.on = true;
  } else {
    L.on = false;
  }
  xSemaphoreGive(layerMtx);
}

int jpegDraw(JPEGDRAW* p) {
  if (useLayers) {
    for (int k = 0; k < 2; k++) {
      Layer& L = layers[k];
      if (!L.on) continue;
      int x0 = max(p->x, L.x);
      int y0 = max(p->y, L.y);
      int x1 = min(p->x + p->iWidth, L.x + L.w);
      int y1 = min(p->y + p->iHeight, L.y + L.h);
      if (x0 >= x1 || y0 >= y1) continue;
      for (int yy = y0; yy < y1; yy++) {
        uint16_t* d = p->pPixels + (yy - p->y) * p->iWidth + (x0 - p->x);
        const uint16_t* s = L.buf + (yy - L.y) * L.w + (x0 - L.x);
        if (k == 0) {
          memcpy(d, s, (size_t)(x1 - x0) * 2);
        } else {
          for (int xx = 0; xx < x1 - x0; xx++) if (s[xx] != __builtin_bswap16(KEYC)) d[xx] = s[xx];
        }
      }
    }
  }
  tft.pushImage(p->x, p->y, p->iWidth, p->iHeight, (const lgfx::swap565_t*)p->pPixels);
  return 1;
}

void decodeJpeg(const uint8_t* data, uint32_t len, bool lay) {
  xSemaphoreTake(layerMtx, portMAX_DELAY);
  useLayers = lay;
  if (jpeg.openRAM((uint8_t*)data, len, jpegDraw)) {
    jpeg.setPixelType(RGB565_BIG_ENDIAN);
    tft.startWrite();
    jpeg.decode(0, 0, 0);
    tft.endWrite();
    jpeg.close();
  }
  xSemaphoreGive(layerMtx);
}

static float vRe[VFFT], vIm[VFFT], vWin[VFFT], vCos[VFFT / 2], vSin[VFFT / 2];
static uint16_t vLo[VIZ_N], vHi[VIZ_N];
static float vLvl[VIZ_N], vPeak[VIZ_N];

static void vizInit(uint32_t rate) {
  static uint32_t cur = 0;
  if (rate == cur) return;
  cur = rate;
  for (int i = 0; i < VFFT; i++) vWin[i] = 0.5f - 0.5f * cosf(6.2831853f * i / (VFFT - 1));
  for (int i = 0; i < VFFT / 2; i++) {
    vCos[i] = cosf(-6.2831853f * i / VFFT);
    vSin[i] = sinf(-6.2831853f * i / VFFT);
  }
  float binHz = rate / 2.0f / VFFT;
  float top = rate / 4.0f - 1;
  if (top > 8000) top = 8000;
  for (int b = 0; b < VIZ_N; b++) {
    int lo = (int)ceilf(60.0f * powf(top / 60.0f, (float)b / VIZ_N) / binHz);
    int hi = (int)ceilf(60.0f * powf(top / 60.0f, (float)(b + 1) / VIZ_N) / binHz);
    vLo[b] = lo;
    vHi[b] = hi > lo ? hi : lo + 1;
  }
}

static void vizFft() {
  for (int i = 1, j = 0; i < VFFT; i++) {
    int bit = VFFT >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j |= bit;
    if (i < j) {
      float t = vRe[i]; vRe[i] = vRe[j]; vRe[j] = t;
    }
  }
  for (int len = 2; len <= VFFT; len <<= 1) {
    int step = VFFT / len;
    for (int i = 0; i < VFFT; i += len) {
      for (int k = 0; k < len / 2; k++) {
        float wr = vCos[k * step], wi = vSin[k * step];
        int a = i + k, b = a + len / 2;
        float xr = vRe[b] * wr - vIm[b] * wi;
        float xi = vRe[b] * wi + vIm[b] * wr;
        vRe[b] = vRe[a] - xr; vIm[b] = vIm[a] - xi;
        vRe[a] += xr; vIm[a] += xi;
      }
    }
  }
}

static bool vizTargets(float* out) {
  if (!audioMode || !audioStarted || paused) return false;
  portENTER_CRITICAL(&clkMux);
  int64_t us = audioPosUsLocked(esp_timer_get_time());
  uint32_t written = aWritten, rate = aRate;
  portEXIT_CRITICAL(&clkMux);
  uint32_t end = (uint32_t)(us * rate / 1000000LL);
  if (end > written) end = written;
  if (end < VFFT * 2) return false;
  vizInit(rate);
  uint32_t p = end - VFFT * 2;
  for (int i = 0; i < VFFT; i++, p += 2) {
    int32_t v = (int32_t)vizRing[p & (VRING - 1)] + vizRing[(p + 1) & (VRING - 1)];
    vRe[i] = v / 65536.0f * vWin[i];
    vIm[i] = 0;
  }
  vizFft();
  for (int b = 0; b < VIZ_N; b++) {
    float m = 0;
    for (int k = vLo[b]; k < vHi[b] && k <= VFFT / 2; k++) {
      float e = vRe[k] * vRe[k] + vIm[k] * vIm[k];
      if (e > m) m = e;
    }
    float db = 20.0f * log10f(sqrtf(m) / (VFFT / 4.0f) + 1e-6f) + b * 12.0f / VIZ_N;
    float l = (db + 60.0f) / 45.0f;
    out[b] = l < 0 ? 0 : (l > 1 ? 1 : l);
  }
  return true;
}

static uint16_t vizMix(int r, int g, int b, int a) {
  r = 10 + (r - 10) * a / 255;
  g = 12 + (g - 12) * a / 255;
  b = 19 + (b - 19) * a / 255;
  return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3);
}

static void vizRow(int x, int y, uint16_t c) {
  uint16_t* d = fb + (VIZ_Y + y) * SCR_W + x;
  for (int i = 0; i < 5; i++) d[i] = c;
}

static void vizRender() {
  uint16_t bg = vizMix(10, 12, 19, 255);
  uint16_t* s = fb + VIZ_Y * SCR_W;
  for (int i = 0; i < SCR_W * VIZ_H; i++) s[i] = bg;
  for (int b = 0; b < VIZ_N; b++) {
    int x = 14 + b * 37 / 4;
    float h = 2 + vLvl[b] * 24;
    int full = (int)h;
    int a = 115 + (int)(140 * vLvl[b]);
    uint16_t c = vizMix(255, 69, 58, a);
    for (int y = VIZ_BASE - full; y < VIZ_BASE; y++) vizRow(x, y, c);
    vizRow(x, VIZ_BASE - full - 1, vizMix(255, 69, 58, (int)(a * (h - full))));
    int py = VIZ_BASE - (int)(2 + vPeak[b] * 24 + 0.5f) - 4;
    uint16_t gold = vizMix(255, 196, 0, 255);
    vizRow(x, py, gold);
    vizRow(x, py + 1, gold);
  }
}

static void vizFrame() {
  static uint32_t last = 0;
  uint32_t now = millis();
  if (now - last < VIZ_MS) return;
  float dt = (now - last > 100 ? 100 : now - last) / 1000.0f;
  last = now;
  float tgt[VIZ_N];
  bool live = vizTargets(tgt);
  float up = 1 - expf(-dt / 0.02f);
  float down = 1 - expf(-dt / 0.15f);
  for (int b = 0; b < VIZ_N; b++) {
    float t = live ? tgt[b] : 0;
    vLvl[b] += (t - vLvl[b]) * (t > vLvl[b] ? up : down);
    if (vLvl[b] < 0.005f) vLvl[b] = 0;
    float pk = vPeak[b] - 0.6f * dt;
    vPeak[b] = pk > vLvl[b] ? pk : vLvl[b];
  }
  vizRender();
  tft.startWrite();
  tft.pushImage(0, VIZ_Y, SCR_W, VIZ_H, (const lgfx::rgb565_t*)(fb + VIZ_Y * SCR_W));
  tft.endWrite();
}

SemaphoreHandle_t nMtx = nullptr;
uint16_t *nA = nullptr, *nB = nullptr, *nHdr = nullptr, *progBase = nullptr, *atlas = nullptr;
uint8_t* nRx = nullptr;
const size_t NAT_RX = 160 * 1024;
bool natReady = false;
NMenu nm;
NRect nFrom, nTo;
uint32_t nT0 = 0, nLastKey = 0, nAccAt = 0;
uint16_t nSent = 0;
int nIdx = 0, nStreak = 0;
char nAccKey = 0;
volatile bool nOn = false;
bool nLoaded = false, nNew = true, nLocked = false, nDirty = false, nMoving = false;

volatile bool progOn = false;
uint16_t progSess = 0;
uint32_t progStart = 0, progDur = 0;
int atlasW = 0, atlasH = 0;
uint8_t atlasAdv[11];

bool natInit() {
  nMtx = xSemaphoreCreateMutex();
  nA = (uint16_t*)allocBig((size_t)320 * NAT_H_MAX * 2);
  nB = (uint16_t*)allocBig((size_t)320 * NAT_H_MAX * 2);
  nHdr = (uint16_t*)allocBig((size_t)320 * NAT_HDR_H * 2);
  progBase = (uint16_t*)allocBig((size_t)320 * PROG_H * 2);
  atlas = (uint16_t*)allocBig((size_t)8 * 11 * 16 * 2);
  nRx = allocBig(NAT_RX);
  return nMtx && nA && nB && nHdr && progBase && atlas && nRx;
}

static NRect natNow() {
  float t = nm.animMs ? (millis() - nT0) / (float)nm.animMs : 1;
  return t >= 1 ? nTo : natLerp(nFrom, nTo, t);
}

static void natGo(int i, bool snap) {
  NRect to = natItemRect(nm, i);
  NRect from = snap ? to : natNow();
  if (!nm.grid) {
    const float lim = 2.5f * 27;
    if (from.y < to.y - lim) { from.y = to.y - lim; from.scroll = to.scroll; }
    if (from.y > to.y + lim) { from.y = to.y + lim; from.scroll = to.scroll; }
  }
  nFrom = from;
  nTo = to;
  nT0 = millis();
  nIdx = i;
  nDirty = true;
}

void natKey(char c) {
  if (!natReady) return;
  xSemaphoreTake(nMtx, portMAX_DELAY);
  nSent++;
  nLastKey = millis();
  int d = c == 'n' ? 1 : c == 'p' ? -1 : 0;
  if (nOn && nm.grid && (c == 'N' || c == 'P')) d = c == 'N' ? 4 : -4;
  if (!d) {
    nLocked = true;
  } else if (nOn && !nLocked && nm.count) {
    int step = 1;
    if (nm.accel) {
      uint32_t now = millis();
      nStreak = (c == nAccKey && now - nAccAt < 90) ? nStreak + 1 : 0;
      nAccKey = c;
      nAccAt = now;
      step = nStreak < 3 ? 1 : nStreak < 8 ? 3 : 5;
    }
    int n = nm.count, i = nIdx + d * step;
    if (step == 1) i = ((i % n) + n) % n;
    else i = i < 0 ? 0 : (i >= n ? n - 1 : i);
    if (i != nIdx) natGo(i, false);
  }
  xSemaphoreGive(nMtx);
  wakeDisplay();
}

static uint16_t be16(const uint8_t* p) { return (p[0] << 8) | p[1]; }

void natContent(const uint8_t* p, size_t len) {
  const size_t HEAD = 20;
  if (len < HEAD) return;
  xSemaphoreTake(nMtx, portMAX_DELAY);
  uint8_t grid = p[0];
  uint16_t count = be16(p + 4), ch = be16(p + 6);
  bool shape = !nLoaded || grid != nm.grid || count != nm.count;
  size_t items = HEAD + (size_t)count * 10;
  nLoaded = false;
  if (count && count <= NAT_ITEMS && ch <= NAT_H_MAX && len >= items + 4) {
    nm.grid = grid;
    nm.accel = p[1];
    nm.animMs = be16(p + 2);
    nm.count = count;
    nm.contentH = ch;
    nm.viewH = be16(p + 8);
    nm.barX = be16(p + 10);
    nm.barW = be16(p + 12);
    nm.barTrack = be16(p + 14);
    nm.barThumb = be16(p + 16);
    nm.maxScroll = be16(p + 18);
    bool fit = nm.barX + nm.barW <= 320;
    for (int i = 0; i < count; i++) {
      const uint8_t* q = p + HEAD + i * 10;
      NItem& it = nm.it[i];
      it = {be16(q), be16(q + 2), be16(q + 4), be16(q + 6), be16(q + 8)};
      if (it.x + it.w > 320 || it.y + it.h > ch) fit = false;
    }
    uint32_t la = ((uint32_t)be16(p + items) << 16) | be16(p + items + 2);
    size_t off = items + 4;
    if (fit && la <= len - off && rleDecode(p + off, la, nA, (size_t)320 * ch) &&
        rleDecode(p + off + la, len - off - la, nB, (size_t)320 * ch)) {
      for (size_t i = 0; i < (size_t)320 * ch; i++) nB[i] ^= nA[i];
      nLoaded = true;
    }
  }
  if (shape || !nLoaded) { nOn = false; nNew = true; }
  else { nTo = natItemRect(nm, nIdx); nDirty = true; }
  xSemaphoreGive(nMtx);
}

void natState(const uint8_t* p, size_t len) {
  if (len < 5) return;
  xSemaphoreTake(nMtx, portMAX_DELAY);
  uint16_t ack = be16(p);
  int idx = be16(p + 2);
  if (nLoaded && idx < nm.count && rleDecode(p + 4, len - 4, nHdr, (size_t)320 * NAT_HDR_H)) {
    bool fresh = !nOn || nNew;
    bool current = ack == nSent || millis() - nLastKey > 600;
    if (current) nLocked = false;
    else if (fresh) nLocked = true;
    if (fresh) natGo(idx, true);
    else if (current && idx != nIdx) natGo(idx, false);
    nNew = false;
    nDirty = true;
    nOn = true;
  }
  bool on = nOn;
  xSemaphoreGive(nMtx);
  if (!on) return;
  portENTER_CRITICAL(&mux);
  uiReady = -1;
  videoMode = false;
  statusMsg[0] = 0;
  statusDirty = false;
  portEXIT_CRITICAL(&mux);
  progOn = false;
  vizOn = false;
  wakeDisplay();
}

void natConnect() {
  if (!natReady) return;
  xSemaphoreTake(nMtx, portMAX_DELAY);
  nSent = 0;
  nOn = false;
  nLoaded = false;
  nNew = true;
  nLocked = false;
  progOn = false;
  xSemaphoreGive(nMtx);
}

void natAtlas(const uint8_t* p, size_t len) {
  if (!natReady || len < 13 || p[0] > 8 || p[1] > 16) return;
  if (!rleDecode(p + 13, len - 13, atlas, (size_t)p[0] * 11 * p[1])) return;
  memcpy(atlasAdv, p + 2, 11);
  atlasW = p[0];
  atlasH = p[1];
}

static bool natFrame() {
  if (!nOn) return false;
  xSemaphoreTake(nMtx, portMAX_DELAY);
  bool moving = nm.animMs && millis() - nT0 < nm.animMs;
  bool draw = nOn && (nDirty || moving || nMoving);
  if (draw) {
    nDirty = false;
    nMoving = moving;
    natCompose(fb, nHdr, nA, nB, nm, nIdx, natNow());
  }
  xSemaphoreGive(nMtx);
  if (draw) {
    tft.startWrite();
    tft.pushImage(0, 0, SCR_W, SCR_H, (const lgfx::rgb565_t*)fb);
    tft.endWrite();
  }
  return moving;
}

static uint32_t progPos() {
  uint32_t ms = progStart;
  if (progSess == curSess) ms += (uint32_t)clockMs();
  return ms > progDur ? progDur : ms;
}

static void progFrame(bool force) {
  static uint32_t lastSec = 0;
  static int lastPx = -1;
  if (!progOn || !atlasW || !progDur) return;
  uint32_t ms = progPos();
  uint32_t sec = ms / 1000;
  int px = (int)((uint64_t)ms * 296 / progDur);
  if (!force && sec == lastSec && px == lastPx) return;
  lastSec = sec;
  lastPx = px;
  progDraw(fb, progBase, atlas, atlasW, atlasH, atlasAdv, ms, progDur);
  if (!force) {
    tft.startWrite();
    tft.pushImage(0, PROG_Y0, SCR_W, PROG_H, (const lgfx::rgb565_t*)(fb + PROG_Y0 * SCR_W));
    tft.endWrite();
  }
}

void showUI(int i) {
  char k = uiKind[i];
  vizOn = false;
  progOn = false;
  if (k == 'p') {
    const uint8_t* b = uiBuf[i];
    if (uiLen[i] > 11 && rleDecode(b + 11, uiLen[i] - 11, fb, (size_t)SCR_W * SCR_H)) {
      progSess = be16(b);
      progStart = ((uint32_t)be16(b + 2) << 16) | be16(b + 4);
      progDur = ((uint32_t)be16(b + 6) << 16) | be16(b + 8);
      memcpy(progBase, fb + PROG_Y0 * SCR_W, (size_t)SCR_W * PROG_H * 2);
      progOn = true;
      progFrame(true);
      if (b[10]) {
        vizRender();
        vizOn = true;
      }
      tft.startWrite();
      tft.pushImage(0, 0, SCR_W, SCR_H, (const lgfx::rgb565_t*)fb);
      tft.endWrite();
    }
  } else if (k == 'U' || k == 'u') {
    if (rleDecode(uiBuf[i], uiLen[i], fb, (size_t)SCR_W * SCR_H)) {
      if (k == 'u') {
        vizRender();
        vizOn = true;
      }
      tft.startWrite();
      tft.pushImage(0, 0, SCR_W, SCR_H, (const lgfx::rgb565_t*)fb);
      tft.endWrite();
    }
  } else {
    decodeJpeg(uiBuf[i], uiLen[i], false);
  }
}

void drawStatus(char* text) {
  vizOn = false;
  int nl = 1;
  for (char* c = text; *c; c++) if (*c == '\n') nl++;
  const int lh = 20;
  int y = SCR_H / 2 - (nl * lh) / 2 + lh / 2;
  tft.startWrite();
  tft.fillScreen(TFT_BLACK);
  tft.setFont(&fonts::Font2);
  tft.setTextColor(TFT_WHITE, TFT_BLACK);
  tft.setTextSize(1);
  tft.setTextWrap(false);
  tft.setTextDatum(middle_center);
  char* p = text;
  while (p) {
    char* e = strchr(p, '\n');
    if (e) *e = 0;
    tft.drawString(p, SCR_W / 2, y);
    y += lh;
    p = e ? e + 1 : nullptr;
  }
  tft.setTextDatum(top_left);
  tft.endWrite();
}

void displayTask(void*) {
  char local[128];
  int curBr = 0, tgtBr = 200;
  bool shown = false;
  uint32_t lastRamp = 0;
  const int BR_STEP = 20;
  const uint32_t BR_MS = 15;
  for (;;) {
    uint8_t bright;
    if (xQueueReceive(brightQ, &bright, 0) == pdTRUE) tgtBr = bright;

    bool ramping = false;
    if (shown && curBr != tgtBr) {
      ramping = true;
      uint32_t now = millis();
      if (now - lastRamp >= BR_MS) {
        lastRamp = now;
        int d = tgtBr - curBr;
        if (d > BR_STEP) d = BR_STEP;
        if (d < -BR_STEP) d = -BR_STEP;
        curBr += d;
        tft.setBrightness(curBr);
        ramping = curBr != tgtBr;
      }
    }

    bool dirty = false;
    int ui = -1;
    portENTER_CRITICAL(&mux);
    if (statusDirty) {
      strcpy(local, statusMsg);
      statusDirty = false;
      dirty = true;
    } else if (uiReady >= 0) {
      ui = uiReady;
      uiReady = -1;
      uiShowing = ui;
    }
    portEXIT_CRITICAL(&mux);

    if (dirty) {
      drawStatus(local);
      shown = true;
      continue;
    }
    if (ui >= 0) {
      showUI(ui);
      shown = true;
      portENTER_CRITICAL(&mux);
      uiShowing = -1;
      portEXIT_CRITICAL(&mux);
      continue;
    }

    if (nOn) { shown = true; vizOn = false; progOn = false; }
    if (vizOn && !videoMode) vizFrame();
    bool sliding = !videoMode && natFrame();
    if (!videoMode) progFrame(false);

    uint32_t waitMs = active ? 10 : 100;
    if (active) {
      if (audioMode && !audioStarted && !paused && vCount > 0 && millis() - sessT0 > AUDIO_FALLBACK_MS) {
        portENTER_CRITICAL(&clkMux);
        audioMode = false;
        swStarted = true;
        swBase = 0;
        swT0 = esp_timer_get_time();
        portEXIT_CRITICAL(&clkMux);
      }

      xSemaphoreTake(vMtx, portMAX_DELAY);
      int32_t clk = clockMs();
      int32_t lead = 4 + (int32_t)(decEmaUs / 1000);
      if (lead > 60) lead = 60;
      bool advanced = false;
      bool nextKnown = false;
      uint32_t nextPts = 0;
      portENTER_CRITICAL(&mux);
      int skip = haveShown ? 1 : 0;
      int pend = vCount - skip;
      if (pend > 0) {
        int first = (vTail + skip) % VQ_N;
        int best = -1;
        for (int k = 0; k < pend; k++) {
          if ((int32_t)vq[(first + k) % VQ_N].pts <= clk + lead) best = k;
          else break;
        }
        if (best >= 0) {
          int newTail = (first + best) % VQ_N;
          vCount -= (newTail - vTail + VQ_N) % VQ_N;
          vTail = newTail;
          stDropped += best;
          haveShown = true;
          advanced = true;
          pend = vCount - 1;
        }
        if (pend > 0) {
          nextKnown = true;
          nextPts = vq[(vTail + 1) % VQ_N].pts;
        }
      }
      bool draw = videoMode && haveShown && vCount > 0 && (advanced || redraw);
      uint32_t off = 0, len = 0;
      if (draw) {
        off = vq[vTail].off;
        len = vq[vTail].len;
        redraw = false;
      }
      portEXIT_CRITICAL(&mux);

      if (draw) {
        uint32_t t0 = micros();
        decodeJpeg(vr + off, len, true);
        uint32_t dt = micros() - t0;
        stDecUs += dt;
        uint32_t e = decEmaUs;
        decEmaUs = e - (e >> 3) + (dt >> 3);
        stShown++;
        shown = true;
      }
      xSemaphoreGive(vMtx);
      if (draw) continue;

      if (nextKnown) {
        int32_t d = (int32_t)nextPts - lead - clockMs();
        waitMs = d < 1 ? 1 : (d > 10 ? 10 : d);
      }
    }
    if (ramping && waitMs > 5) waitMs = 5;
    if (vizOn && waitMs > 4) waitMs = 4;
    if (progOn && waitMs > 30) waitMs = 30;
    if (sliding) waitMs = 1;
    ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(waitMs));
  }
}

const int8_t ENC_TAB[16] = {0, -1, 1, 0,  1, 0, 0, -1,  -1, 0, 0, 1,  0, 1, -1, 0};

portMUX_TYPE encMux = portMUX_INITIALIZER_UNLOCKED;
volatile uint8_t encPrev = 3;
volatile int8_t  encAcc = 0;
volatile int16_t encDetents = 0;

static inline uint8_t encRead() {
  return (uint8_t)((gpio_get_level((gpio_num_t)PIN_ENC_A) << 1) | gpio_get_level((gpio_num_t)PIN_ENC_B));
}

void IRAM_ATTR encISR() {
  uint8_t cur = encRead();
  portENTER_CRITICAL_ISR(&encMux);
  if (cur != encPrev) {
    encAcc += ENC_TAB[(encPrev << 2) | cur];
    encPrev = cur;
    if (encAcc >= ENC_STEPS) { encAcc = 0; encDetents++; }
    else if (encAcc <= -ENC_STEPS) { encAcc = 0; encDetents--; }
#if ENC_STEPS == 4
    if (cur == 3) encAcc = 0;
#endif
  }
  portEXIT_CRITICAL_ISR(&encMux);
}

Key sw = {PIN_ENC_SW, false, 0, 0, false, false, false};
Key auxB = {PIN_AUX_BACK, false, 0, 0, false, false, false};
Key auxH = {PIN_AUX_HOME, false, 0, 0, false, false, false};
uint32_t lastSwEdge = 0;
QueueHandle_t keyQ;

void qpush(char c) { xQueueSend(keyQ, &c, 0); }

bool debounce(Key& k, bool raw) {
  if (raw != k.down) {
    if (++k.cnt >= DEBOUNCE_MS) { k.cnt = 0; k.down = raw; return true; }
  } else {
    k.cnt = 0;
  }
  return false;
}

void onRotate(int dir, uint32_t now) {
  if (now - lastSwEdge < SW_WOBBLE_MS) return;
  if (sw.down) {
    sw.rotated = true;
    qpush(dir > 0 ? 'N' : 'P');
  } else {
    qpush(dir > 0 ? 'n' : 'p');
  }
}

void inputTask(void*) {
  TickType_t wake = xTaskGetTickCount();
  for (;;) {
    uint32_t now = millis();

    if (debounce(sw, digitalRead(PIN_ENC_SW) == LOW)) {
      lastSwEdge = now;
      if (sw.down) {
        sw.t0 = now;
        sw.rotated = sw.longSent = sw.vlongSent = false;
      } else if (!sw.rotated && !sw.longSent) {
        qpush('k');
      }
    }
    if (sw.down && !sw.rotated) {
      if (!sw.longSent && now - sw.t0 >= LONG_PRESS_MS) {
        sw.longSent = true;
        qpush('K');
      } else if (sw.longSent && !sw.vlongSent && now - sw.t0 >= VLONG_PRESS_MS) {
        sw.vlongSent = true;
        qpush('G');
      }
    }

    if (auxB.pin >= 0 && debounce(auxB, digitalRead(auxB.pin) == LOW) && auxB.down) qpush('B');
    if (auxH.pin >= 0 && debounce(auxH, digitalRead(auxH.pin) == LOW) && auxH.down) qpush('H');

    int16_t d;
    portENTER_CRITICAL(&encMux);
    d = encDetents;
    encDetents = 0;
    portEXIT_CRITICAL(&encMux);
    if (d > 16) d = 16;
    if (d < -16) d = -16;
    while (d > 0) { onRotate(+1, now); d--; }
    while (d < 0) { onRotate(-1, now); d++; }

    vTaskDelayUntil(&wake, 1);
  }
}

bool audioInit() {
  uint8_t* store = (uint8_t*)heap_caps_malloc(ABUF_SZ + 1, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
  if (!store) store = (uint8_t*)heap_caps_malloc(ABUF_SZ + 1, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
  if (!store) return false;
  abuf = xStreamBufferCreateStatic(ABUF_SZ, 1, store, &abufStruct);
  if (!abuf) return false;

  i2s_chan_config_t cc = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
  cc.dma_desc_num = DMA_DESC;
  cc.dma_frame_num = DMA_FRAMES;
  cc.auto_clear = true;
  if (i2s_new_channel(&cc, &i2sTx, NULL) != ESP_OK) { abuf = nullptr; return false; }

  i2s_std_config_t sc = {
    .clk_cfg  = I2S_STD_CLK_DEFAULT_CONFIG(AUDIO_RATE),
    .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_STEREO),
    .gpio_cfg = {
      .mclk = I2S_GPIO_UNUSED,
      .bclk = (gpio_num_t)PIN_I2S_BCLK,
      .ws   = (gpio_num_t)PIN_I2S_LRC,
      .dout = (gpio_num_t)PIN_I2S_DIN,
      .din  = I2S_GPIO_UNUSED,
      .invert_flags = { .mclk_inv = false, .bclk_inv = false, .ws_inv = false },
    },
  };
  if (i2s_channel_init_std_mode(i2sTx, &sc) != ESP_OK || i2s_channel_enable(i2sTx) != ESP_OK) {
    abuf = nullptr;
    return false;
  }
  return true;
}

void audioTask(void*) {
  static int16_t mono[DMA_FRAMES];
  static int16_t st[DMA_FRAMES * 2];
  const size_t BLK = sizeof(mono);
  bool playing = false, everPlayed = false;
  uint32_t lastEp = epoch;
  for (;;) {
    if (epoch != lastEp) { lastEp = epoch; playing = false; everPlayed = false; }
    if (wantRate != aRate) {
      uint32_t r = wantRate;
      i2s_std_clk_config_t ck = I2S_STD_CLK_DEFAULT_CONFIG(r);
      i2s_channel_disable(i2sTx);
      if (i2s_channel_reconfig_std_clock(i2sTx, &ck) == ESP_OK) aRate = r;
      else wantRate = aRate;
      i2s_channel_enable(i2sTx);
      portENTER_CRITICAL(&clkMux);
      aPlayEndUs = 0;
      portEXIT_CRITICAL(&clkMux);
      LOGF("[audio] rate=%u\n", (unsigned)aRate);
    }
    if (!audioMode || paused || !active) { ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(100)); continue; }

    size_t avail = xStreamBufferBytesAvailable(abuf);
    bool ae = aEnded;
    if (!playing) {
      size_t need = ((size_t)aRate * 2 * (everPlayed ? REBUF_MS : START_MS) / 1000) & ~(size_t)1;
      bool vidOk = everPlayed || !vidWait || (videoMode && vCount >= 2) || ae || (millis() - sessT0 > 25000);
      if (vidOk && (avail >= need || (ae && avail >= 2))) { playing = true; everPlayed = true; }
      else { ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(10)); continue; }
    }
    if ((avail < BLK && !ae) || avail < 2) {
      if (!ae) stUnderrun++;
      playing = false;
      vTaskDelay(1);
      continue;
    }

    xSemaphoreTake(aMtx, portMAX_DELAY);
    uint32_t ep = epoch;
    size_t got = xStreamBufferReceive(abuf, mono, BLK, 0);
    xSemaphoreGive(aMtx);
    if (!got) continue;
    if (got < BLK) memset((uint8_t*)mono + got, 0, BLK - got);
    const int n = DMA_FRAMES;
    int32_t g = (int32_t)gainQ8;
    for (int i = 0; i < n; i++) {
      int16_t v = (int16_t)(((int32_t)mono[i] * g) >> 8);
      st[2 * i] = v;
      st[2 * i + 1] = v;
    }

    uint32_t wp = aWritten;
    for (int i = 0; i < n; i++) vizRing[(wp + i) & (VRING - 1)] = mono[i];

    size_t wr = 0;
    int64_t t0 = esp_timer_get_time();
    i2s_channel_write(i2sTx, st, (size_t)n * 4, &wr, portMAX_DELAY);
    int64_t t1 = esp_timer_get_time();

    portENTER_CRITICAL(&clkMux);
    if (ep == epoch) {
      int64_t r = aRate ? aRate : AUDIO_RATE;
      int64_t chunk = (int64_t)n * 1000000LL / r;
      int64_t depth = chunk * DMA_DESC;
      bool blocked = (t1 - t0) > chunk / 4;

      int64_t floorUs = t1 + chunk / 2;
      int64_t pe = (aPlayEndUs > floorUs ? aPlayEndUs : floorUs) + chunk;

      if (blocked) {
        int64_t target = t1 + depth;
        int64_t err = target - pe;
        pe = (err > 30000 || err < -30000) ? target : pe + err / 4;
      }
      if (pe > t1 + depth) pe = t1 + depth;

      aPlayEndUs = pe;
      aWritten += n;
      audioStarted = true;
    }
    portEXIT_CRITICAL(&clkMux);
  }
}

uint16_t aSess = 0xFFFF;
uint32_t aExp = 0;
bool aSync = false;

void audioIn(uint16_t s, uint32_t off, const uint8_t* d, size_t pl) {
  static const uint8_t zeros[512] = {0};
  if (s != curSess || !audioMode || !abuf || pl == 0) return;
  if (s != aSess) { aSess = s; aSync = false; }
  if (!aSync) { aExp = off; aSync = true; }
  if (off < aExp) return;
  uint32_t gap = (off - aExp) & ~1u;
  if (gap > 16000) gap = 0;
  if (gap) stAudioGap++;
  while (gap) {
    size_t z = gap > sizeof(zeros) ? sizeof(zeros) : gap;
    xStreamBufferSend(abuf, zeros, z, 0);
    gap -= z;
  }
  if (xStreamBufferSend(abuf, d, pl, 0) < pl) stAudioOvf++;
  aExp = off + pl;
  wakeAudio();
}

uint32_t lastRep = 0;
uint32_t lastBat = 0;
volatile bool batNow = true;

uint32_t batteryMv() {
  uint16_t s[BAT_SAMPLES];
  for (int i = 0; i < BAT_SAMPLES; i++) {
    uint16_t v = analogReadMilliVolts(PIN_BAT);
    int j = i;
    while (j > 0 && s[j - 1] > v) { s[j] = s[j - 1]; j--; }
    s[j] = v;
    delayMicroseconds(100);
  }
  uint32_t sum = 0;
  for (int i = BAT_SAMPLES / 4; i < BAT_SAMPLES * 3 / 4; i++) sum += s[i];
  return (uint32_t)(sum * (BAT_DIV * BAT_CAL) / (BAT_SAMPLES / 2) + 0.5f);
}
int batteryPct(uint32_t mv) {
  static const uint16_t V[] = {3300, 3600, 3700, 3800, 3900, 4000, 4100, 4180};
  static const uint8_t  P[] = {   0,   10,   25,   50,   65,   80,   92,  100};
  if (mv < 2500) return -1;
  if (mv >= 4300) return 101;
  if (mv <= V[0]) return 0;
  for (int i = 1; i < 8; i++)
    if (mv <= V[i]) return P[i - 1] + ((P[i] - P[i - 1]) * (mv - V[i - 1]) + (V[i] - V[i - 1]) / 2) / (V[i] - V[i - 1]);
  return 100;
}

volatile bool ctrlUp = false;

int32_t reportMs() {
  int32_t ms = clockMs();
  if (ended) {
    bool drained = (vCount - (haveShown ? 1 : 0)) <= 0;
    if (audioMode && abuf && xStreamBufferBytesAvailable(abuf) >= 2) drained = false;
    if (drained && ms < (int32_t)lastPts) ms = (int32_t)lastPts;
  }
  return ms;
}

void flushKeys() {
  uint8_t buf[72];
  int n = 0;
  char c;
  while (n < 32 && xQueueReceive(keyQ, &c, 0) == pdTRUE) {
    buf[n++] = (uint8_t)c;
    natKey(c);
  }
  uint32_t now = millis();
  if (active && now - lastRep >= 100) {
    lastRep = now;
    n += snprintf((char*)buf + n, sizeof(buf) - n, "#%u,%d\n", (unsigned)curSess, (int)reportMs());
  }

  static uint32_t lastRead = 0, hist[11];
  static int batPct = -1;
  static uint32_t batMv = 0;
  static int cnt = 0, pos = 0;
  if (ctrlUp && (batNow || now - lastRead >= 500)) {
    lastRead = now;
    if (batNow) cnt = pos = 0;
    hist[pos] = batteryMv();
    pos = (pos + 1) % 11;
    if (cnt < 11) cnt++;
    uint32_t t[11];
    for (int i = 0; i < cnt; i++) {
      int j = i;
      while (j > 0 && t[j - 1] > hist[i]) { t[j] = t[j - 1]; j--; }
      t[j] = hist[i];
    }
    uint32_t mv = t[cnt / 2];
    batPct = batteryPct(mv);
    batMv = mv;
    if (batNow || now - lastBat >= BAT_EVERY_MS) {
      batNow = false;
      lastBat = now;
      LOGF("[bat] %u mV %d%%\n", (unsigned)mv, batPct);
    }
  }

  static uint32_t lastRssi = 0;
  if (ctrlUp && now - lastRssi >= 2000) {
    lastRssi = now;
    n += snprintf((char*)buf + n, sizeof(buf) - n, "~%d,%d,%u\n", (int)WiFi.RSSI(), batPct, (unsigned)batMv);
  }
  if (n && client.connected()) client.write(buf, n);
}

void waitSocket(uint32_t ms) {
  int fd = client.fd();
  if (fd < 0) { vTaskDelay(pdMS_TO_TICKS(ms)); return; }
  fd_set rd;
  FD_ZERO(&rd);
  FD_SET(fd, &rd);
  struct timeval tv = {0, (suseconds_t)(ms * 1000)};
  if (select(fd + 1, &rd, nullptr, nullptr, &tv) < 0) vTaskDelay(pdMS_TO_TICKS(ms));
}

bool readN(uint8_t* dst, size_t n, uint32_t timeoutMs) {
  size_t got = 0;
  uint32_t t = millis();
  while (got < n) {
    flushKeys();
    int a = client.available();
    if (a > 0) {
      int r = client.read(dst + got, min((size_t)a, n - got));
      if (r > 0) { got += r; stRx += r; }
      t = millis();
    } else {
      if (!client.connected()) return false;
      if (millis() - t > timeoutMs) return false;
      waitSocket(5);
    }
  }
  return true;
}

bool skipN(size_t n) {
  while (n) {
    size_t c = n > AMAX ? AMAX : n;
    if (!readN(atmp, c, 3000)) return false;
    n -= c;
  }
  return true;
}

bool recvVideoTcp(uint32_t len) {
  uint8_t h[6];
  if (len < 7 || len > JMAX + 6 || !readN(h, 6, 3000)) return false;
  uint16_t s = ((uint16_t)h[0] << 8) | h[1];
  uint32_t pts = ((uint32_t)h[2] << 24) | ((uint32_t)h[3] << 16) | ((uint32_t)h[4] << 8) | h[5];
  uint32_t total = len - 6, off;
  if (s != curSess || !active || !vAlloc(total, off)) return skipN(total);
  if (!readN(vr + off, total, 3000)) return false;
  if (!vCommit(off, total, pts, s)) return true;
  lastPts = pts;
  if (!audioMode && !swStarted) {
    portENTER_CRITICAL(&clkMux);
    swStarted = true;
    swBase = 0;
    swT0 = esp_timer_get_time();
    portEXIT_CRITICAL(&clkMux);
  }
  wakeDisplay();
  return true;
}

bool skipHeaders(WiFiClient& c) {
  int state = 0;
  uint32_t t = millis();
  while (millis() - t < 5000) {
    if (c.available()) {
      char ch = c.read();
      t = millis();
      if (ch == '\r') state = (state == 2) ? 3 : 1;
      else if (ch == '\n') state = (state == 1 || state == 3) ? state + 1 : 0;
      else state = 0;
      if (state == 4) return true;
    } else {
      if (!c.connected()) return false;
      delay(1);
    }
  }
  return false;
}

WiFiManager wm;
WiFiManagerParameter pIp("sip", "IP hoac ten mien server", "", 60,
                         "placeholder=\"LAN: 192.168.1.5   Cloudflare: wss://abc.trycloudflare.com\"");

void loadConfig() {
  prefs.begin("tdisp", true);
  serverIp = prefs.getString("sip", "");
  serverManual = prefs.getBool("sman", false);
  prefs.end();
  if (serverManual && serverIp.length() == 0) serverManual = false;
}

void saveServerIp() {
  prefs.begin("tdisp", false);
  prefs.putString("sip", serverIp);
  prefs.end();
}

void saveServerCfg() {
  prefs.begin("tdisp", false);
  prefs.putString("sip", serverIp);
  prefs.putBool("sman", serverManual);
  prefs.end();
}

void wifiTune() {
  WiFi.setSleep(false);
  WiFi.setTxPower(WIFI_POWER_19_5dBm);
  WiFi.setAutoReconnect(true);
}

void applyServerParam() {
  String v = pIp.getValue();
  v.trim();
  if (v.length() == 0) {
    if (serverManual) { serverManual = false; saveServerCfg(); }
    return;
  }
  bool wss = v.startsWith("wss://");
  if (v.indexOf(' ') >= 0) return;
  if (!wss && (v.indexOf('/') >= 0 || v.indexOf(':') >= 0)) return;
  if (!serverManual || v != serverIp) {
    serverIp = v;
    serverManual = true;
    saveServerCfg();
  }
}

void apCallback(WiFiManager*) {
  char m[128];
  snprintf(m, sizeof(m), "Ket noi WiFi: %s", AP_NAME);
  portalUsed = true;
  if (dispTask) postStatus(m);
  else drawStatus(m);
}

void portalPrepare() {
  pIp.setValue(serverManual ? serverIp.c_str() : "", 60);
}

bool bootHold() {
  if (digitalRead(PIN_ENC_SW) != LOW) return false;
  char m[] = "Giu nut de cai dat WiFi...";
  drawStatus(m);
  portalUsed = true;
  uint32_t t = millis();
  while (millis() - t < 1500) {
    if (digitalRead(PIN_ENC_SW) != LOW) return false;
    delay(10);
  }
  return true;
}

void wifiBringUp() {
  loadConfig();
  WiFi.mode(WIFI_STA);
  bool force = bootHold();

  wm.setConnectTimeout(20);
  wm.setConfigPortalTimeout(180);
  wm.setBreakAfterConfig(true);
  wm.setClass("invert");
  wm.setAPCallback(apCallback);
  wm.addParameter(&pIp);
  wm.setSaveParamsCallback(applyServerParam);
  portalPrepare();

  bool ok;
  if (force) {
    ok = wm.startConfigPortal(AP_NAME);
  } else {
    postStatus("Ket noi WiFi...");
    ok = wm.autoConnect(AP_NAME);
  }
  while (!ok) {
    portalPrepare();
    ok = wm.autoConnect(AP_NAME);
  }
  applyServerParam();
  wifiTune();
  Serial.printf("[wifi] %s ip=%s server=%s%s\n", WiFi.SSID().c_str(), WiFi.localIP().toString().c_str(),
                serverIp.length() ? serverIp.c_str() : "(tu tim)", serverManual ? " (nhap tay)" : "");
}

void openPortalRuntime() {
  portalPrepare();
  wm.startConfigPortal(AP_NAME);
  applyServerParam();
  wifiTune();
}

bool discoverServer(uint32_t ms) {
  udp.begin(BEACON_PORT);
  uint32_t t = millis();
  bool found = false;
  while (millis() - t < ms && !found) {
    int n = udp.parsePacket();
    if (n > 0) {
      char buf[32];
      int r = udp.read(buf, sizeof(buf) - 1);
      if (r > 0) {
        buf[r] = 0;
        if (strncmp(buf, "TDSRV", 5) == 0) {
          String ip = udp.remoteIP().toString();
          uint16_t port = SERVER_PORT_DEFAULT;
          if (r > 6 && buf[5] == ':') {
            int p = atoi(buf + 6);
            if (p > 0 && p < 65536) port = (uint16_t)p;
          }
          serverPort = port;
          if (ip != serverIp) {
            serverIp = ip;
            saveServerIp();
            Serial.printf("[server] tim thay %s:%u\n", ip.c_str(), (unsigned)port);
          }
          found = true;
        }
      }
    }
    delay(20);
  }
  udp.stop();
  return found;
}

bool announced = false;

void mediaReset(uint16_t sess, uint8_t flags, uint32_t rate) {
  xSemaphoreTake(vMtx, portMAX_DELAY);
  portENTER_CRITICAL(&mux);
  vCount = 0;
  vTail = 0;
  haveShown = false;
  redraw = false;
  vWpos = 0;
  curSess = sess;
  portEXIT_CRITICAL(&mux);
  xSemaphoreGive(vMtx);

  xSemaphoreTake(aMtx, portMAX_DELAY);
  portENTER_CRITICAL(&clkMux);
  epoch++;
  aWritten = 0;
  audioStarted = false;
  aEnded = false;
  ended = false;
  paused = false;
  audioMode = (flags & 1) && abuf;
  active = (flags & 2) != 0;
  vidWait = (flags & 4) != 0;
  swStarted = false;
  swBase = 0;
  lastPts = 0;
  sessT0 = millis();
  if (rate) wantRate = rate;
  portEXIT_CRITICAL(&clkMux);
  if (abuf) xStreamBufferReset(abuf);
  xSemaphoreGive(aMtx);
  aSync = false;
  wakeAudio();
  wakeDisplay();
}

extern const uint8_t rootca_crt_bundle_start[] asm("_binary_x509_crt_bundle_start") __attribute__((weak));
extern const uint8_t rootca_crt_bundle_end[] asm("_binary_x509_crt_bundle_end") __attribute__((weak));
const char* wsFail = "Khong noi duoc\nCloudflare";

bool timeSynced() {
  static bool started = false;
  if (time(nullptr) > 1700000000) return true;
  if (!started) {
    started = true;
    configTime(0, 0, "pool.ntp.org", "time.cloudflare.com", "time.google.com");
  }
  for (int i = 0; i < 150 && time(nullptr) <= 1700000000; i++) delay(100);
  return time(nullptr) > 1700000000;
}

bool wsOpen() {
  wsFail = "Khong noi duoc\nCloudflare";
  String host = serverIp.substring(6);
  host.trim();
  while (host.endsWith("/")) host.remove(host.length() - 1);
  if (!host.length()) return false;
  client.stop();
  client.c = &client.tls;
#if TLS_VERIFY
  if (!rootca_crt_bundle_start || !rootca_crt_bundle_end) {
    wsFail = "Thieu goi\nchung chi TLS";
    return false;
  }
  if (!timeSynced()) {
    wsFail = "Chua lay duoc gio\n(NTP bi chan?)";
    return false;
  }
#if defined(ESP_ARDUINO_VERSION_MAJOR) && ESP_ARDUINO_VERSION_MAJOR >= 3
  client.tls.setCACertBundle(rootca_crt_bundle_start, rootca_crt_bundle_end - rootca_crt_bundle_start);
#else
  client.tls.setCACertBundle(rootca_crt_bundle_start);
#endif
#else
  client.tls.setInsecure();
#endif
  if (!client.tls.connect(host.c_str(), 443, 8000)) return false;
  client.tls.printf("GET /ws HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                    "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n"
                    "X-Key: %s\r\n%s\r\n",
                    host.c_str(), AUTH_KEY, natReady ? "X-Native: 1\r\n" : "");
  char first[40];
  int fl = 0, state = 0;
  bool firstDone = false;
  uint32_t t = millis();
  while (millis() - t < 8000 && state != 4) {
    if (client.tls.available()) {
      char ch = client.tls.read();
      t = millis();
      if (!firstDone) { if (ch == '\n') firstDone = true; else if (fl < 39) first[fl++] = ch; }
      if (ch == '\r') state = (state == 2) ? 3 : 1;
      else if (ch == '\n') state = (state == 1 || state == 3) ? state + 1 : 0;
      else state = 0;
    } else {
      if (!client.tls.connected()) return false;
      delay(1);
    }
  }
  first[fl] = 0;
  if (state != 4 || !strstr(first, " 101")) return false;
  client.ws = true;
  client.hbn = 0;
  client.remain = 0;
  client.drop = false;
  return true;
}

bool connectStream() {
  ctrlUp = false;
  if (!announced) { postStatus("Ket noi server..."); announced = true; }
  client.stop();
  bool ok = false;
  wsMode = serverManual && serverIp.startsWith("wss://");
  if (wsMode) {
    if (!wsOpen()) {
      client.stop();
      postStatus(wsFail);
      return false;
    }
  } else {
    if (serverIp.length()) ok = client.plain.connect(serverIp.c_str(), serverPort, 2000);
    if (!ok && !serverManual) {
      postStatus("Tim server...");
      if (discoverServer(4000)) ok = client.plain.connect(serverIp.c_str(), serverPort, 3000);
    }
    if (!ok) {
      postStatus(serverManual ? "Khong thay server\n(IP nhap tay)" : "Khong thay server");
      return false;
    }
    client.plain.setNoDelay(true);
    client.plain.printf("GET /stream HTTP/1.0\r\nHost: ESP32S3\r\nX-Key: %s\r\n%s\r\n",
                        AUTH_KEY, natReady ? "X-Native: 1\r\n" : "");
    if (!skipHeaders(client.plain)) { client.stop(); return false; }
  }
  announced = false;
  serverAddr = wsMode ? 0 : (uint32_t)client.plain.remoteIP();
  xQueueReset(keyQ);
  natConnect();
  mediaReset(0, 0, 0);
  batNow = true;
  ctrlUp = true;
  return true;
}

void onUdp(AsyncUDPPacket& p) {
  size_t n = p.length();
  if (n < 1 || n > 1400) return;
  if (xRingbufferSend(rxRb, p.data(), n, 0) != pdTRUE) stRxDrop++;
}

void handlePacket(Assembly& a, const uint8_t* pkt, size_t n) {
  if (pkt[0] != 'T' || n <= 11) return;
  uint16_t s = ((uint16_t)pkt[1] << 8) | pkt[2];
  uint16_t fid = ((uint16_t)pkt[3] << 8) | pkt[4];
  uint32_t p = ((uint32_t)pkt[5] << 24) | ((uint32_t)pkt[6] << 16) | ((uint32_t)pkt[7] << 8) | pkt[8];
  uint8_t idx = pkt[9], c = pkt[10];
  size_t pl = n - 11;
  if (s != curSess || !active || c == 0 || idx >= c || (size_t)idx * FRAG + pl > JMAX) return;
  if (!a.have || fid != a.fid) {
    if (a.have && a.got < a.cnt) stFrameLost++;
    a = {true, fid, 0, c, p, 0};
  }
  memcpy(asmBuf + (size_t)idx * FRAG, pkt + 11, pl);
  if (idx == a.cnt - 1) a.total = (uint32_t)idx * FRAG + pl;
  if (++a.got < a.cnt) return;
  a.have = false;
  uint32_t off;
  if (!vAlloc(a.total, off)) return;
  memcpy(vr + off, asmBuf, a.total);
  if (!vCommit(off, a.total, a.pts, s)) return;
  lastPts = a.pts;
  if (!audioMode && !swStarted) {
    portENTER_CRITICAL(&clkMux);
    swStarted = true;
    swBase = 0;
    swT0 = esp_timer_get_time();
    portEXIT_CRITICAL(&clkMux);
  }
  wakeDisplay();
}

void udpTask(void*) {
  bool bound = false;
  uint32_t lastHello = 0;
  Assembly a = {};

  for (;;) {
    if (!bound) {
      if (WiFi.status() != WL_CONNECTED) { vTaskDelay(pdMS_TO_TICKS(200)); continue; }
      aud.onPacket(onUdp);
      bound = aud.listen(UDP_PORT);
      if (!bound) { vTaskDelay(pdMS_TO_TICKS(500)); continue; }
    }

    uint32_t now = millis();
    if (ctrlUp && !wsMode && now - lastHello > 1000) {
      lastHello = now;
      char hello[64];
      int hl = snprintf(hello, sizeof(hello), "?%s", AUTH_KEY);
      aud.writeTo((const uint8_t*)hello, hl, IPAddress((uint32_t)serverAddr), UDP_PORT);
    }

    size_t n = 0;
    uint8_t* pkt = (uint8_t*)xRingbufferReceive(rxRb, &n, pdMS_TO_TICKS(100));
    if (!pkt) continue;
    if (ctrlUp) {
      stRx += n;
      handlePacket(a, pkt, n);
    } else {
      a.have = false;
    }
    vRingbufferReturnItem(rxRb, pkt);
  }
}

void sleepNow(bool deep) {
  active = false;
  audioMode = false;
  uint8_t z = 0;
  xQueueOverwrite(brightQ, &z);
  delay(700);
  client.stop();

  if (deep) {
    if (i2sTx) i2s_channel_disable(i2sTx);
    WiFi.disconnect(true);
    digitalWrite(PIN_POWER_ON, LOW);
    rtc_gpio_pullup_en((gpio_num_t)PIN_ENC_SW);
    rtc_gpio_pulldown_dis((gpio_num_t)PIN_ENC_SW);
    esp_sleep_enable_ext1_wakeup(1ULL << PIN_ENC_SW, ESP_EXT1_WAKEUP_ANY_LOW);
    esp_deep_sleep_start();
    return;
  }

  WiFi.mode(WIFI_OFF);
  while (digitalRead(PIN_ENC_SW) == LOW) delay(10);
  gpio_wakeup_enable((gpio_num_t)PIN_ENC_SW, GPIO_INTR_LOW_LEVEL);
  esp_sleep_enable_gpio_wakeup();
  esp_light_sleep_start();
  gpio_wakeup_disable((gpio_num_t)PIN_ENC_SW);

  while (digitalRead(PIN_ENC_SW) == LOW) delay(10);
  delay(150);
  xQueueReset(keyQ);
  sw.down = false;
  sw.rotated = sw.longSent = sw.vlongSent = false;

  WiFi.mode(WIFI_STA);
  WiFi.begin();
  wifiTune();
  uint8_t on = 200;
  xQueueOverwrite(brightQ, &on);
  wakeDisplay();
}

void netTask(void*) {
  uint32_t downSince = 0, lastTry = 0;
  for (;;) {
    if (WiFi.status() != WL_CONNECTED) {
      ctrlUp = false;
      if (!downSince) downSince = millis();
      postStatus("Ket noi WiFi...");
      if (millis() - lastTry > 8000) {
        lastTry = millis();
        WiFi.reconnect();
      }
      vTaskDelay(pdMS_TO_TICKS(200));
      if (millis() - downSince > 60000) {
        openPortalRuntime();
        downSince = millis();
      }
      continue;
    }
    downSince = 0;
    if (!connectStream()) {
      vTaskDelay(pdMS_TO_TICKS(1500));
      continue;
    }

    uint8_t hdr[5];
    char msgbuf[64];
    bool slept = false;
    for (;;) {
      if (!readN(hdr, 5, 6000)) break;
      char type = (char)hdr[0];
      uint32_t len = ((uint32_t)hdr[1] << 24) | ((uint32_t)hdr[2] << 16) |
                     ((uint32_t)hdr[3] << 8) | hdr[4];

      if (type == 'H') continue;

      if (type == 'A') {
        if (len < 8 || len > AMAX + 6 || !readN(atmp, len, 3000)) break;
        uint16_t s = ((uint16_t)atmp[0] << 8) | atmp[1];
        uint32_t off = ((uint32_t)atmp[2] << 24) | ((uint32_t)atmp[3] << 16) |
                       ((uint32_t)atmp[4] << 8) | atmp[5];
        audioIn(s, off, atmp + 6, (size_t)(len - 6) & ~(size_t)1);
        continue;
      }

      if (type == 'T') {
        if (!recvVideoTcp(len)) break;
        continue;
      }

      if (type == 'Y') {
        uint8_t b[2];
        if (len != 2 || !readN(b, 2, 3000)) break;
        if ((((uint16_t)b[0] << 8) | b[1]) == curSess) aEnded = true;
        continue;
      }

      if (type == 'X') {
        uint8_t b[2];
        if (len != 2 || !readN(b, 2, 3000)) break;
        if ((((uint16_t)b[0] << 8) | b[1]) == curSess && audioMode) {
          int32_t c = clockMs();
          portENTER_CRITICAL(&clkMux);
          bool startNow = audioStarted || vCount > 0;
          audioMode = false;
          swStarted = startNow;
          swBase = startNow ? c : 0;
          swT0 = esp_timer_get_time();
          portEXIT_CRITICAL(&clkMux);
          wakeDisplay();
        }
        continue;
      }

      if (type == 'E') {
        uint8_t b[2];
        if (len != 2 || !readN(b, 2, 3000)) break;
        if ((((uint16_t)b[0] << 8) | b[1]) == curSess) { aEnded = true; ended = true; }
        continue;
      }

      if (type == 'R') {
        uint8_t b[7];
        if ((len != 3 && len != 7) || !readN(b, len, 3000)) break;
        uint32_t rate = 0;
        if (len == 7) {
          rate = ((uint32_t)b[3] << 24) | ((uint32_t)b[4] << 16) | ((uint32_t)b[5] << 8) | b[6];
          if (rate < 8000 || rate > 48000) rate = 0;
        }
        mediaReset(((uint16_t)b[0] << 8) | b[1], b[2], rate);
        continue;
      }

      if (type == 'Z') {
        uint8_t v;
        if (len != 1 || !readN(&v, 1, 3000)) break;
        portENTER_CRITICAL(&clkMux);
        int64_t nowUs = esp_timer_get_time();
        if (v) {
          if (!paused) {
            if (audioMode && audioStarted) {
              aPausePosUs = audioPosUsLocked(nowUs);
            } else if (!audioMode && swStarted) {
              swBase += (int32_t)((nowUs - swT0) / 1000);
            }
          }
          paused = true;
        } else {
          if (paused && !audioMode && swStarted) swT0 = nowUs;
          paused = false;
          sessT0 = millis();
        }
        portEXIT_CRITICAL(&clkMux);
        wakeAudio();
        wakeDisplay();
        continue;
      }

      if (type == 'W') {
        if (len && !skipN(len)) break;
        portENTER_CRITICAL(&mux);
        uiReady = -1;
        videoMode = true;
        redraw = true;
        nOnOff();
        portEXIT_CRITICAL(&mux);
        wakeDisplay();
        continue;
      }

      if (type == 'S') {
        uint8_t v;
        if (len != 1 || !readN(&v, 1, 3000)) break;
        xQueueOverwrite(brightQ, &v);
        wakeDisplay();
        continue;
      }
      if (type == 'M') {
        if (len >= sizeof(msgbuf) || !readN((uint8_t*)msgbuf, len, 3000)) break;
        msgbuf[len] = 0;
        postStatus(msgbuf);
        continue;
      }
      if (type == 'G') {
        uint8_t v;
        if (len != 1 || !readN(&v, 1, 3000)) break;
        if (v > 100) v = 100;
        gainQ8 = ((uint32_t)v * v * 256) / 10000;
        continue;
      }
      if (type == 'L') {
        if (len < 9 || len > LBUF_SZ || !readN(lbuf, len, 3000)) break;
        applyLayer(lbuf, len);
        if (paused && videoMode && haveShown) {
          redraw = true;
          wakeDisplay();
        }
        continue;
      }
      if (type == 'N' && natReady) {
        if (len > NAT_RX || !readN(nRx, len, 3000)) break;
        natContent(nRx, len);
        continue;
      }
      if ((type == 'n' || type == 'F') && natReady) {
        if (len > LBUF_SZ || !readN(lbuf, len, 3000)) break;
        if (type == 'n') natState(lbuf, len);
        else natAtlas(lbuf, len);
        continue;
      }
      if (type == 'U' || type == 'V' || type == 'u' || type == 'p') {
        if (len == 0 || len > UIMAX) break;
        int w = pickFreeUI();
        if (!readN(uiBuf[w], len, 3000)) break;
        commitUI(w, len, type);
        continue;
      }
      if (type == 'D') {
        uint8_t v;
        if (len != 1 || !readN(&v, 1, 3000)) break;
        bool on = v != 0;
        if (on != serialLog) {
          Serial.printf("[serial] in log %s\n", on ? "BAT" : "TAT");
          serialLog = on;
        }
        continue;
      }
      if (type == 'Q') {
        uint8_t m = 0;
        if (len != 1 || !readN(&m, 1, 3000)) break;
        slept = true;
        sleepNow(m != 0);
        break;
      }
      if (len > (1u << 20) || !skipN(len)) break;
    }
    ctrlUp = false;
    client.stop();
    mediaReset(0, 0, 0);
    if (!slept) postStatus("Mat ket noi server");
    vTaskDelay(pdMS_TO_TICKS(800));
  }
}

void bootIntro() {
  LGFX_Sprite cv(&tft);
  cv.setBuffer(fb, SCR_W, SCR_H, 16);

  const int cx = SCR_W / 2, cy = SCR_H / 2;
  const uint32_t TOTAL = 2800;
  const uint32_t T_LINE = 450;
  const uint32_t T_OPEN = 900;
  const uint32_t T_FADE = 300;
  const char* TITLE = "ESP32-S3";

  uint32_t t0 = millis();
  for (;;) {
    uint32_t t = millis() - t0;
    if (t >= TOTAL) break;

    cv.fillScreen(TFT_BLACK);

    if (t < T_LINE) {
      int w = SCR_W * t / T_LINE;
      cv.fillRect(cx - w / 2, cy - 1, w, 2, TFT_WHITE);
    } else {
      int h = SCR_H;
      if (t < T_OPEN) h = 2 + (SCR_H - 2) * (t - T_LINE) / (T_OPEN - T_LINE);
      int top = cy - h / 2;
      for (int y = top; y < top + h; y++) {
        int b = 10 + 40 * y / SCR_H;
        cv.drawFastHLine(0, y, SCR_W, cv.color565(0, b / 4, b));
      }

      if (t >= T_OPEN) {
        uint32_t u = t - T_OPEN;

        for (int i = 0; i < 3; i++) {
          int r = (u / 7 + i * 45) % 150;
          int br = 255 - r * 255 / 150;
          cv.drawCircle(cx, cy - 8, r, cv.color565(0, br / 2, br));
        }

        int a = u < 500 ? (int)(u * 255 / 500) : 255;
        cv.setFont(&fonts::Font4);
        cv.setTextSize(1.6f);
        cv.setTextDatum(middle_center);
        cv.setTextColor(cv.color565(0, a * 200 / 255, a));
        cv.drawString(TITLE, cx, cy - 12);

        if (u > 600) {
          int sx = (int)((u - 600) * (SCR_W + 60) / 900) - 30;
          cv.setClipRect(sx - 12, 0, 24, SCR_H);
          cv.setTextColor(TFT_WHITE);
          cv.drawString(TITLE, cx, cy - 12);
          cv.clearClipRect();
        }

        cv.setFont(&fonts::Font2);
        cv.setTextSize(1);
        cv.setTextColor(cv.color565(160, 190, 255));
        cv.drawString("Dang khoi dong...", cx, SCR_H - 38);

        int bw = 200, bx = cx - bw / 2, by = SCR_H - 22;
        int fill = bw * u / (TOTAL - T_OPEN - T_FADE);
        if (fill > bw) fill = bw;
        cv.drawRoundRect(bx, by, bw, 8, 4, TFT_WHITE);
        if (fill > 4) cv.fillRoundRect(bx + 1, by + 1, fill - 2, 6, 3, cv.color565(0, 200, 255));
      }
    }

    if (t > TOTAL - T_FADE) {
      tft.setBrightness(200 * (TOTAL - t) / T_FADE);
    }

    cv.setTextDatum(top_left);
    cv.pushSprite(0, 0);
    delay(1);
  }

  tft.fillScreen(TFT_BLACK);
  tft.setBrightness(200);
  cv.deleteSprite();
}

uint16_t* allocFast(size_t bytes) {
  uint16_t* p = (uint16_t*)heap_caps_malloc(bytes, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
  if (!p) p = (uint16_t*)heap_caps_malloc(bytes, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
  return p;
}

uint8_t* allocBig(size_t bytes) {
  uint8_t* p = (uint8_t*)heap_caps_malloc(bytes, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
  if (!p) p = (uint8_t*)heap_caps_malloc(bytes, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
  return p;
}

static const int T_Y0 = 6, T_LH = 18, T_X = 8, T_TX = 62;
static bool ramOk = true, audioOk = false, tAllOk = true;
static int tRow = 0;
static char tTxt[8][64];
static bool tRes[8];

static void termRow(int y, const char* tag, uint16_t col, const char* text) {
  tft.startWrite();
  tft.fillRect(0, y, SCR_W, T_LH, TFT_BLACK);
  tft.setTextColor(col, TFT_BLACK);
  tft.drawString(tag, T_X, y);
  tft.setTextColor(TFT_WHITE, TFT_BLACK);
  tft.drawString(text, T_TX, y);
  tft.endWrite();
}

static void termFont() {
  tft.setFont(&fonts::Font2);
  tft.setTextSize(1);
  tft.setTextWrap(false);
  tft.setTextDatum(top_left);
}

static void termRedraw() {
  tft.fillScreen(TFT_BLACK);
  termFont();
  for (int i = 0; i < tRow; i++)
    termRow(T_Y0 + i * T_LH, tRes[i] ? "[ OK ]" : "[FAIL]", tRes[i] ? TFT_GREEN : TFT_RED, tTxt[i]);
}

typedef bool (*CheckFn)(char*, size_t);

static void termCheck(const char* text, CheckFn fn) {
  int y = T_Y0 + tRow * T_LH;
  char typed[48];
  int len = strlen(text);
  for (int i = 1; i <= len; i++) {
    memcpy(typed, text, i);
    typed[i] = 0;
    termRow(y, "[ ... ]", TFT_YELLOW, typed);
    delay(18);
  }
  char detail[32] = "";
  bool ok = fn(detail, sizeof(detail));
  if (portalUsed) { portalUsed = false; termRedraw(); }
  snprintf(tTxt[tRow], sizeof(tTxt[tRow]), "%s%s", text, detail);
  tRes[tRow] = ok;
  termRow(y, ok ? "[ OK ]" : "[FAIL]", ok ? TFT_GREEN : TFT_RED, tTxt[tRow]);
  if (!ok) tAllOk = false;
  tRow++;
  delay(150);
}

static bool chkScreen(char* d, size_t n) {
  snprintf(d, n, " %dx%d", (int)tft.width(), (int)tft.height());
  return tft.width() > 0 && tft.height() > 0;
}
static bool chkPsram(char* d, size_t n) {
  size_t mb = heap_caps_get_total_size(MALLOC_CAP_SPIRAM) / (1024 * 1024);
  snprintf(d, n, " %uMB", (unsigned)mb);
  return ramOk && mb > 0;
}
static bool chkAudio(char* d, size_t n) {
  audioOk = audioInit();
  Serial.printf("[boot] audio=%s\n", audioOk ? "OK" : "FAIL");
  snprintf(d, n, " %ukHz", (unsigned)(AUDIO_RATE / 1000));
  return audioOk;
}
static bool chkWifi(char* d, size_t n) {
  wifiBringUp();
  snprintf(d, n, " %s", WiFi.localIP().toString().c_str());
  return WiFi.status() == WL_CONNECTED;
}
static bool chkServer(char* d, size_t n) {
  if (serverManual && serverIp.startsWith("wss://")) {
    snprintf(d, n, " Cloudflare");
    announced = true;
    return true;
  }
  WiFiClient c;
  bool ok = false;
  if (serverIp.length()) ok = c.connect(serverIp.c_str(), serverPort, 1500);
  if (!ok && !serverManual && discoverServer(3000)) ok = c.connect(serverIp.c_str(), serverPort, 1500);
  c.stop();
  if (ok) { snprintf(d, n, " %s", serverIp.c_str()); announced = true; }
  return ok;
}

static bool chkReady(char*, size_t) { return true; }
static bool chkNotReady(char*, size_t) { return false; }

static void termFinish() {
  if (!ramOk) {
    while (true) delay(1000);
  }
  if (tAllOk) termCheck("Ready - Nguyen Thoai", chkReady);
  else        termCheck("Not Ready - Continue", chkNotReady);
  delay(tAllOk ? 900 : 2500);
  for (int b = 200; b >= 0; b -= 20) { tft.setBrightness(b); delay(15); }
}

void bootTerminal() {
  tft.fillScreen(TFT_BLACK);
  termFont();
  termCheck("Screen", chkScreen);
  termCheck("Memory", chkPsram);
  termCheck("Audio", chkAudio);
  termCheck("WiFi", chkWifi);
  termCheck("Server", chkServer);
  termFinish();
}

void statsTask(void*) {
  static uint32_t lastShown = 0, lastDec = 0, lastDrop = 0, lastRx = 0, lastLost = 0, lastGap = 0, lastRxDrop = 0;
  TickType_t wake = xTaskGetTickCount();
  for (;;) {
    vTaskDelayUntil(&wake, pdMS_TO_TICKS(1000));
    uint32_t rx = stRx;
    LOGF("[net] rx=%uKB/s rssi=%ddBm\n", (unsigned)((rx - lastRx) / 1024), WiFi.RSSI());
    lastRx = rx;
    if (!active) continue;
    uint32_t shown = stShown, dec = stDecUs, drop = stDropped, lost = stFrameLost, gap = stAudioGap, rxd = stRxDrop;
    uint32_t dn = shown - lastShown;
    size_t ab = abuf ? xStreamBufferBytesAvailable(abuf) : 0;
    int aheadMs = (int)((aPlayEndUs - esp_timer_get_time()) / 1000);
    LOGF("[stat] fps=%u dec=%.1fms(ema %ums) q=%d/%d abuf=%.1fs amode=%d astart=%d dma=%dms und=%u aOvf=%u drop=%u(+%u) lostF=%u(+%u) aGap=%u(+%u) ringDrop=%u(+%u) clk=%d\n",
                  (unsigned)dn,
                  dn ? (dec - lastDec) / 1000.0f / dn : 0.0f,
                  (unsigned)(decEmaUs / 1000),
                  vCount, VQ_N,
                  ab / (float)(aRate * 2),
                  (int)audioMode, (int)audioStarted, aheadMs,
                  (unsigned)stUnderrun, (unsigned)stAudioOvf,
                  (unsigned)drop, (unsigned)(drop - lastDrop),
                  (unsigned)lost, (unsigned)(lost - lastLost),
                  (unsigned)gap, (unsigned)(gap - lastGap),
                  (unsigned)rxd, (unsigned)(rxd - lastRxDrop),
                  (int)clockMs());
    lastShown = shown; lastDec = dec; lastDrop = drop; lastLost = lost; lastGap = gap; lastRxDrop = rxd;
    LOGF("[stack] disp=%u audio=%u keys=%u net=%u udp=%u\n",
                  (unsigned)uxTaskGetStackHighWaterMark(dispTask),
                  (unsigned)(audioTaskH ? uxTaskGetStackHighWaterMark(audioTaskH) : 0),
                  (unsigned)uxTaskGetStackHighWaterMark(keysTaskH),
                  (unsigned)uxTaskGetStackHighWaterMark(netTaskH),
                  (unsigned)uxTaskGetStackHighWaterMark(udpTaskH));
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_POWER_ON, OUTPUT);
  digitalWrite(PIN_POWER_ON, HIGH);
  analogSetAttenuation(ADC_11db);
  pinMode(PIN_ENC_A, INPUT_PULLUP);
  pinMode(PIN_ENC_B, INPUT_PULLUP);
  pinMode(PIN_ENC_SW, INPUT_PULLUP);
  if (PIN_AUX_BACK >= 0) pinMode(PIN_AUX_BACK, INPUT_PULLUP);
  if (PIN_AUX_HOME >= 0) pinMode(PIN_AUX_HOME, INPUT_PULLUP);

  keyQ = xQueueCreate(32, sizeof(char));
  layerMtx = xSemaphoreCreateMutex();
  vMtx = xSemaphoreCreateMutex();
  aMtx = xSemaphoreCreateMutex();
  brightQ = xQueueCreate(1, sizeof(uint8_t));

  tft.init();
  tft.setRotation(0);
  if (tft.width() < tft.height()) tft.setRotation(1);
  tft.setBrightness(200);
  tft.fillScreen(TFT_BLACK);

  for (int i = 0; i < NUI; i++) {
    uiBuf[i] = allocBig(UIMAX);
    if (!uiBuf[i]) ramOk = false;
  }
  vr = allocBig(VR_SZ);
  if (!vr) ramOk = false;
  asmBuf = allocBig(JMAX);
  if (!asmBuf) ramOk = false;
  uint8_t* rxStore = allocBig(RXRB_SZ);
  if (rxStore) rxRb = xRingbufferCreateStatic(RXRB_SZ, RINGBUF_TYPE_NOSPLIT, rxStore, &rxRbStruct);
  if (!rxRb) ramOk = false;
  fb = (uint16_t*)allocBig((size_t)SCR_W * SCR_H * 2);
  lbuf = allocBig(LBUF_SZ);
  layers[0].cap = (size_t)SCR_W * 48;
  layers[1].cap = (size_t)SCR_W * 32;
  for (int i = 0; i < 2; i++) {
    layers[i].buf = allocFast(layers[i].cap * 2);
    layers[i].on = false;
    if (!layers[i].buf) ramOk = false;
  }
  if (!fb || !lbuf) ramOk = false;
  natReady = ramOk && natInit();

  bootTerminal();
  portENTER_CRITICAL(&mux);
  statusMsg[0] = 0;
  statusDirty = false;
  portEXIT_CRITICAL(&mux);
  tft.fillScreen(TFT_BLACK);
  tft.setBrightness(0);

  xTaskCreatePinnedToCore(displayTask, "disp", 8192, nullptr, 3, &dispTask, 1);
  if (audioOk) xTaskCreatePinnedToCore(audioTask, "audio", 4096, nullptr, 5, &audioTaskH, 1);
  xTaskCreatePinnedToCore(inputTask, "keys", 3072, nullptr, 3, &keysTaskH, 0);

  encPrev = encRead();
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_A), encISR, CHANGE);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_B), encISR, CHANGE);

  xTaskCreatePinnedToCore(netTask, "net", 20480, nullptr, 3, &netTaskH, 0);
  xTaskCreatePinnedToCore(udpTask, "udp", 4096, nullptr, 4, &udpTaskH, 0);
  xTaskCreatePinnedToCore(statsTask, "stats", 4096, nullptr, 1, nullptr, 1);
}

void loop() {
  vTaskDelete(nullptr);
}
