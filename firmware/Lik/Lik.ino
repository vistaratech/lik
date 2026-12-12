// LIK robot ball firmware - ESP32-C3 Super Mini + DRV8833 + 2x N20 + 3 face LEDs (2 eyes + mouth) (+ optional MPU6050)
// Face LEDs: plain 2-pin LEDs (PLAIN_LEDS 1, one GPIO + resistor each) or a WS2812 chain (PLAIN_LEDS 0).
// Phone: join Wi-Fi "LIK" (password below), the control page opens (or browse to 192.168.4.1).
// Board: "Nologo ESP32C3 Super Mini" (or "ESP32C3 Dev Module" with USB CDC On Boot = Enabled).
// Tools > Partition Scheme: "Huge APP (3MB No OTA/1MB SPIFFS)"  (Wi-Fi + Bluetooth do not fit the default 1.2 MB).
// Phone over Bluetooth: open the LIK web app (app/index.html on https) in Chrome (Android) or Bluefy (iPhone).

#include <WiFi.h>
#include <WebServer.h>
#include <DNSServer.h>
#include <Preferences.h>
#include <Wire.h>
#include <NimBLEDevice.h>  // library "NimBLE-Arduino" (Library Manager)
#include "page.h"

// Bluetooth LE service used by the web app (app/index.html). Keep in sync with BLE_* in page.h.
#define BLE_SVC "4c494b01-0000-4a6f-7973-7469636b0001"
#define BLE_CMD "4c494b01-0000-4a6f-7973-7469636b0002"
#define BLE_STATUS "4c494b01-0000-4a6f-7973-7469636b0003"

#define N_LEDS 3                           // left eye, right eye, mouth (must be above Arduino's auto prototypes)
#define PLAIN_LEDS 1                       // 1 = plain 2-pin LEDs (single colour, brightness only), 0 = WS2812 RGB

// ------------------------------------------------------------------ settings
const char *AP_SSID = "LIK";
const char *AP_PASS = "roboball123";       // at least 8 characters

const int PIN_L_A = 3, PIN_L_B = 4;        // robot's LEFT motor (when the eyes face you, it is on your right) -> DRV8833 IN1/IN2
const int PIN_R_A = 5, PIN_R_B = 6;        // right motor -> DRV8833 IN3/IN4
const int PIN_EYES = 7;                    // WS2812 DIN; LED 1 = left eye, LED 2 = right eye, LED 3 = mouth
const int PIN_LED_EYES = 7, PIN_LED_MOUTH = 10;  // plain LEDs: GPIO -> resistor -> LED + (long leg), LED - -> GND.
                                          // Both eyes share GPIO7 (one resistor each): the C3 has 6 PWM channels, motors use 4.
const int PIN_SDA = 8, PIN_SCL = 9;        // MPU6050 (optional)
const int PIN_VBAT = -1;                   // battery sense via 100k/100k divider on GPIO0 -> set to 0; -1 = none

const float MIN_DUTY = 0.12f;              // N20 does not start below this
const float THR_SLEW = 1.2f;               // throttle change per second (gentle: the robot must not loop)
const float THR_SLEW_TURBO = 3.5f;         // turbo: much faster pick-up (the inner robot swings up more)
const float STICK_FULL = 0.85f;            // stick this far out = full speed
const float TURN_SLEW = 3.0f;
const float MAX_TURN = 0.55f;
const float KP_HEAD = 0.018f;              // compass mode: turn per degree of heading error
const float KD_HEAD = 0.0015f;             //               damping per deg/s
const uint32_t FAILSAFE_MS = 400;          // no joystick packet for this long -> stop
const float LOW_BAT_V = 3.40f;

// ------------------------------------------------------------------ state
WebServer server(80);
DNSServer dns;
Preferences prefs;

float cmdX = 0, cmdY = 0;                  // joystick, -1..1 (x right, y up)
uint32_t lastCmdMs = 0;
bool cmdRaw = false;                       // aim buttons: plain turning even in compass mode
int mode = 0;                              // 0 = tank, 1 = compass (needs MPU6050)
float maxSpeed = 0.6f;
bool turbo = false;                        // faster ramp, sharper turns, full power
bool invL = false, invR = true;
uint8_t eyeR = 0, eyeG = 200, eyeB = 255, eyeBright = 160;
uint8_t mouthR = 0, mouthG = 200, mouthB = 255;
int mouthStyle = 0;                        // 0 = smile (steady), 1 = talk (flickers while driving), 2 = off

float thr = 0, turn = 0;                   // ramped outputs
float outL = 0, outR = 0;

bool imuOk = false;
float gyroBias = 0, heading = 0, headingRef = 0, yawRate = 0;
const float GYRO_SIGN = 1.0f;              // -1 if the MPU6050 is mounted upside down

float vbat = 0;
bool lowBat = false;
uint32_t lowSince = 0;

volatile bool bleConnected = false;
char testMotor = 0;                        // 'L' / 'R' during a motor test
uint32_t testUntil = 0;
bool clientSeen = false;

// ------------------------------------------------------------------ helpers
static float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }
static float wrap180(float a) {
  while (a > 180) a -= 360;
  while (a < -180) a += 360;
  return a;
}
static float approach(float cur, float target, float maxStep) {
  if (target > cur + maxStep) return cur + maxStep;
  if (target < cur - maxStep) return cur - maxStep;
  return target;
}

// ------------------------------------------------------------------ motors (DRV8833, 20 kHz)
void motorsInit() {
  const int pins[4] = {PIN_L_A, PIN_L_B, PIN_R_A, PIN_R_B};
  for (int p : pins) {
    ledcAttach(p, 20000, 10);
    ledcWrite(p, 0);
  }
}

void setMotor(int a, int b, float v, bool inv) {
  if (inv) v = -v;
  float mag = fabsf(v);
  uint32_t duty = mag < 0.02f ? 0 : (uint32_t)((MIN_DUTY + (1 - MIN_DUTY) * clampf(mag, 0, 1)) * 1023);
  // Slow decay (drive / brake): one input held high, the other PWMs low. The motor is shorted through the
  // driver between pulses instead of free-wheeling, so it keeps much more speed and torque at the same duty.
  if (duty == 0) {
    ledcWrite(a, 0);
    ledcWrite(b, 0);
  } else if (v > 0) {
    ledcWrite(a, 1023);
    ledcWrite(b, 1023 - duty);
  } else {
    ledcWrite(a, 1023 - duty);
    ledcWrite(b, 1023);
  }
}

// ------------------------------------------------------------------ face LEDs: eye, eye, mouth
#if PLAIN_LEDS
void eyesInit() {
  ledcAttach(PIN_LED_EYES, 5000, 10);
  ledcAttach(PIN_LED_MOUTH, 5000, 10);
  ledcWrite(PIN_LED_EYES, 0);
  ledcWrite(PIN_LED_MOUTH, 0);
}

static uint32_t ledLevel(const uint8_t c[3]) {  // single colour: brightness = brightest channel, gamma 2
  uint32_t v = max(c[0], max(c[1], c[2]));
  return v * v * 1023 / 65025;
}

void eyesWrite(const uint8_t rgb[N_LEDS][3]) {
  ledcWrite(PIN_LED_EYES, max(ledLevel(rgb[0]), ledLevel(rgb[1])));
  ledcWrite(PIN_LED_MOUTH, ledLevel(rgb[2]));
}
#else
rmt_data_t eyeBits[N_LEDS * 24];

void eyesInit() { rmtInit(PIN_EYES, RMT_TX_MODE, RMT_MEM_NUM_BLOCKS_1, 10000000); }

void eyesWrite(const uint8_t rgb[N_LEDS][3]) {
  int i = 0;
  for (int led = 0; led < N_LEDS; led++) {
    const uint8_t grb[3] = {rgb[led][1], rgb[led][0], rgb[led][2]};
    for (int c = 0; c < 3; c++)
      for (int bit = 7; bit >= 0; bit--) {
        bool one = grb[c] & (1 << bit);
        eyeBits[i].level0 = 1;
        eyeBits[i].duration0 = one ? 8 : 4;
        eyeBits[i].level1 = 0;
        eyeBits[i].duration1 = one ? 4 : 8;
        i++;
      }
  }
  rmtWrite(PIN_EYES, eyeBits, N_LEDS * 24, 10);
}
#endif

void eyesUpdate(uint32_t now) {
  uint8_t px[N_LEDS][3];
  float k[2] = {1, 1};
  float km = mouthStyle == 2 ? 0.0f : 0.85f;
  uint8_t r = eyeR, g = eyeG, b = eyeB;
  if (lowBat) {                                       // red blink: charge me
    r = 255; g = 0; b = 0;
    k[0] = k[1] = (now / 400) % 2 ? 1.0f : 0.0f;
    km = 0;
  } else if (!clientSeen) {                           // breathing until a phone connects
    float s = 0.25f + 0.75f * (0.5f + 0.5f * sinf(now / 600.0f));
    k[0] = k[1] = s;
    km *= s;
  } else {
    if (now % 4200 < 130) k[0] = k[1] = 0;            // blink
    if (turn > 0.15f) k[1] = 0.35f;                   // turning left: look left
    if (turn < -0.15f) k[0] = 0.35f;                  // turning right: look right
    if (mouthStyle == 1) {                            // talk: chatter while it moves
      float move = clampf(fabsf(thr) * 2 + fabsf(turn), 0, 1);
      float chat = 0.5f + 0.5f * sinf(now / 55.0f) * sinf(now / 170.0f);
      km = move > 0.05f ? 0.2f + 0.8f * chat * move : 0.55f;
    }
  }
  for (int e = 0; e < 2; e++) {
    float s = k[e] * eyeBright / 255.0f;
    px[e][0] = r * s;
    px[e][1] = g * s;
    px[e][2] = b * s;
  }
  float sm = km * eyeBright / 255.0f;
  px[2][0] = mouthR * sm;
  px[2][1] = mouthG * sm;
  px[2][2] = mouthB * sm;
  eyesWrite(px);
}

// ------------------------------------------------------------------ MPU6050 (yaw only)
const uint8_t MPU = 0x68;

void mpuWrite(uint8_t reg, uint8_t v) {
  Wire.beginTransmission(MPU);
  Wire.write(reg);
  Wire.write(v);
  Wire.endTransmission();
}

bool mpuReadGz(int16_t &gz) {
  Wire.beginTransmission(MPU);
  Wire.write(0x47);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(MPU, (uint8_t)2) != 2) return false;
  gz = (int16_t)((Wire.read() << 8) | Wire.read());
  return true;
}

bool imuInit() {
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  Wire.beginTransmission(MPU);
  if (Wire.endTransmission() != 0) return false;
  mpuWrite(0x6B, 0x00);  // wake up
  mpuWrite(0x1A, 0x03);  // 44 Hz low-pass
  mpuWrite(0x1B, 0x08);  // +/-500 deg/s -> 65.5 LSB per deg/s
  delay(100);
  double sum = 0;
  int n = 0;
  for (int i = 0; i < 400; i++) {  // keep the robot still for ~1 s at power-on
    int16_t gz;
    if (mpuReadGz(gz)) {
      sum += gz;
      n++;
    }
    delay(2);
  }
  if (n < 300) return false;
  gyroBias = sum / n;
  return true;
}

void imuUpdate(float dt, bool idle) {
  int16_t gz;
  if (!mpuReadGz(gz)) return;
  float raw = gz - gyroBias;
  if (idle && fabsf(raw) < 3 * 65.5f) gyroBias += 0.002f * raw;  // slowly cancel drift while parked
  yawRate = GYRO_SIGN * raw / 65.5f;                              // deg/s, + = turning left
  heading = wrap180(heading + yawRate * dt);
}

// ------------------------------------------------------------------ battery
void batteryUpdate(uint32_t now) {
  if (PIN_VBAT < 0) return;
  vbat = analogReadMilliVolts(PIN_VBAT) * 2 / 1000.0f;
  if (vbat > 1.0f && vbat < LOW_BAT_V) {
    if (!lowSince) lowSince = now;
    if (now - lowSince > 3000) lowBat = true;
  } else {
    lowSince = 0;
  }
}

// ------------------------------------------------------------------ driving
void controlStep(float dt, uint32_t now) {
  bool fresh = now - lastCmdMs < FAILSAFE_MS;
  float x = fresh ? cmdX : 0, y = fresh ? cmdY : 0;
  float tThr = 0, tTurn = 0;

  if (testMotor && now < testUntil) {
    setMotor(PIN_L_A, PIN_L_B, testMotor == 'L' ? 0.5f : 0, invL);
    setMotor(PIN_R_A, PIN_R_B, testMotor == 'R' ? 0.5f : 0, invR);
    thr = turn = 0;
    return;
  }
  testMotor = 0;

  x = clampf(x / STICK_FULL, -1, 1);
  y = clampf(y / STICK_FULL, -1, 1);
  float r = clampf(sqrtf(x * x + y * y), 0, 1);
  float maxTurn = turbo ? 0.8f : MAX_TURN;
  if (lowBat || r < 0.12f) {
    tThr = 0;
    tTurn = 0;
  } else if (mode == 1 && imuOk && !cmdRaw) {
    float joyAngle = atan2f(-x, y) * 180.0f / PI;    // up = 0, left = +90
    float err = wrap180(headingRef + joyAngle - heading);
    tTurn = clampf(KP_HEAD * err - KD_HEAD * yawRate, -maxTurn, maxTurn);
    tThr = fabsf(err) > 50 ? 0 : r * maxSpeed * cosf(err * PI / 180.0f);
  } else {
    tThr = y * maxSpeed;
    tTurn = -x * maxTurn * (0.5f + 0.5f * maxSpeed);
  }

  thr = approach(thr, tThr, (turbo ? THR_SLEW_TURBO : THR_SLEW) * dt);
  turn = approach(turn, tTurn, (turbo ? 2 : 1) * TURN_SLEW * dt);
  float l = thr - turn, rr = thr + turn;
  float m = fmaxf(1.0f, fmaxf(fabsf(l), fabsf(rr)));
  outL = l / m;
  outR = rr / m;
  setMotor(PIN_L_A, PIN_L_B, outL, invL);
  setMotor(PIN_R_A, PIN_R_B, outR, invR);
}

// ------------------------------------------------------------------ web
void savePrefs() {
  prefs.putBool("invL", invL);
  prefs.putBool("invR", invR);
  prefs.putFloat("max", maxSpeed);
  prefs.putBool("turbo", turbo);
  prefs.putInt("mode", mode);
  prefs.putUChar("r", eyeR);
  prefs.putUChar("g", eyeG);
  prefs.putUChar("b", eyeB);
  prefs.putUChar("br", eyeBright);
  prefs.putUChar("mr", mouthR);
  prefs.putUChar("mg", mouthG);
  prefs.putUChar("mb", mouthB);
  prefs.putInt("ms", mouthStyle);
}

void loadPrefs() {
  invL = prefs.getBool("invL", invL);
  invR = prefs.getBool("invR", invR);
  maxSpeed = prefs.getFloat("max", maxSpeed);
  turbo = prefs.getBool("turbo", turbo);
  mode = prefs.getInt("mode", mode);
  eyeR = prefs.getUChar("r", eyeR);
  eyeG = prefs.getUChar("g", eyeG);
  eyeB = prefs.getUChar("b", eyeB);
  eyeBright = prefs.getUChar("br", eyeBright);
  mouthR = prefs.getUChar("mr", mouthR);
  mouthG = prefs.getUChar("mg", mouthG);
  mouthB = prefs.getUChar("mb", mouthB);
  mouthStyle = prefs.getInt("ms", mouthStyle);
}

// ------------------------------------------------------------------ commands (shared by Wi-Fi and Bluetooth)
void applyJoy(float x, float y, bool raw) {
  cmdX = clampf(x, -1, 1);
  cmdY = clampf(y, -1, 1);
  cmdRaw = raw;
  lastCmdMs = millis();
  clientSeen = true;
}

static void hexColor(const String &v, uint8_t &r, uint8_t &g, uint8_t &b) {  // rrggbb
  long c = strtol(v.c_str(), nullptr, 16);
  r = (c >> 16) & 0xFF;
  g = (c >> 8) & 0xFF;
  b = c & 0xFF;
}

// One setting; returns true if it should be saved.
bool applySet(const String &k, const String &v) {
  clientSeen = true;
  if (k == "mode") mode = v.toInt() == 1 && imuOk ? 1 : 0;
  else if (k == "max") maxSpeed = clampf(v.toFloat(), 0.2f, 1.0f);
  else if (k == "turbo") turbo = v == "1";
  else if (k == "eye") hexColor(v, eyeR, eyeG, eyeB);
  else if (k == "mouth") hexColor(v, mouthR, mouthG, mouthB);
  else if (k == "ms") mouthStyle = constrain(v.toInt(), 0, 2);
  else if (k == "br") eyeBright = clampf(v.toInt(), 0, 255);
  else if (k == "invL") invL = v == "1";
  else if (k == "invR") invR = v == "1";
  else if (k == "aim") {
    headingRef = heading;  // "joystick up" = where the eyes point now
    return false;
  } else if (k == "test") {
    testMotor = v == "L" ? 'L' : 'R';
    testUntil = millis() + 800;
    return false;
  } else return false;
  return true;
}

int statusJson(char *buf, size_t n) {
  return snprintf(buf, n,
                  "{\"imu\":%d,\"mode\":%d,\"max\":%.2f,\"head\":%.0f,\"vbat\":%.2f,\"low\":%d,"
                  "\"invL\":%d,\"invR\":%d,\"eye\":\"%02x%02x%02x\",\"br\":%d,\"l\":%.2f,\"r\":%.2f,"
                  "\"mouth\":\"%02x%02x%02x\",\"ms\":%d,\"ble\":%d,\"rgb\":%d,\"turbo\":%d}",
                  imuOk, mode, maxSpeed, wrap180(heading - headingRef), vbat, lowBat, invL, invR, eyeR, eyeG, eyeB,
                  eyeBright, outL, outR, mouthR, mouthG, mouthB, mouthStyle, bleConnected, !PLAIN_LEDS, turbo);
}

// ------------------------------------------------------------------ Wi-Fi handlers
void handleJoy() {
  applyJoy(server.arg("x").toFloat(), server.arg("y").toFloat(), server.hasArg("raw"));
  server.send(204);
}

void handleSet() {
  bool save = false;
  for (int i = 0; i < server.args(); i++) save |= applySet(server.argName(i), server.arg(i));
  if (save) savePrefs();
  server.send(204);
}

void handleStatus() {
  char buf[340];
  statusJson(buf, sizeof(buf));
  server.send(200, "application/json", buf);
}

void handleRoot() { server.send_P(200, "text/html", PAGE_HTML); }

// ------------------------------------------------------------------ Bluetooth LE (works from the https web app)
// Commands (UTF-8 text):  "j <x> <y> [r]"  joystick   |   "s <key>=<value>"  one setting
// Status: read the status characteristic -> same JSON as GET /s
QueueHandle_t bleQueue;
struct BleCmd {
  char s[40];
};

class LikServerCB : public NimBLEServerCallbacks {
  void onConnect(NimBLEServer *, NimBLEConnInfo &) override { bleConnected = true; }
  void onDisconnect(NimBLEServer *, NimBLEConnInfo &, int) override {
    bleConnected = false;
    cmdX = cmdY = 0;  // stop at once; advertising restarts by itself
  }
};

class LikCmdCB : public NimBLECharacteristicCallbacks {
  void onWrite(NimBLECharacteristic *c, NimBLEConnInfo &) override {
    BleCmd m = {};
    NimBLEAttValue v = c->getValue();
    size_t n = v.length() < sizeof(m.s) - 1 ? v.length() : sizeof(m.s) - 1;
    memcpy(m.s, v.c_str(), n);
    xQueueSend(bleQueue, &m, 0);  // handled in loop(), not on the BLE task
  }
};

class LikStatusCB : public NimBLECharacteristicCallbacks {
  void onRead(NimBLECharacteristic *c, NimBLEConnInfo &) override {
    char buf[340];
    statusJson(buf, sizeof(buf));
    c->setValue(buf);
  }
};

void bleInit() {
  bleQueue = xQueueCreate(12, sizeof(BleCmd));
  NimBLEDevice::init(AP_SSID);
  NimBLEDevice::setMTU(247);
  NimBLEServer *srv = NimBLEDevice::createServer();
  srv->setCallbacks(new LikServerCB());
  NimBLEService *svc = srv->createService(BLE_SVC);
  svc->createCharacteristic(BLE_CMD, NIMBLE_PROPERTY::WRITE | NIMBLE_PROPERTY::WRITE_NR)->setCallbacks(new LikCmdCB());
  svc->createCharacteristic(BLE_STATUS, NIMBLE_PROPERTY::READ)->setCallbacks(new LikStatusCB());
  srv->start();
  NimBLEAdvertising *adv = NimBLEDevice::getAdvertising();
  adv->setName(AP_SSID);
  adv->addServiceUUID(BLE_SVC);
  adv->enableScanResponse(true);
  adv->start();
}

void bleProcess() {
  BleCmd m;
  bool save = false;
  while (xQueueReceive(bleQueue, &m, 0) == pdTRUE) {
    if (m.s[0] == 'j') {
      float x = 0, y = 0;
      char r = 0;
      if (sscanf(m.s + 1, "%f %f %c", &x, &y, &r) >= 2) applyJoy(x, y, r == 'r');
    } else if (m.s[0] == 's') {
      String kv(m.s + 2);
      int eq = kv.indexOf('=');
      if (eq > 0) save |= applySet(kv.substring(0, eq), kv.substring(eq + 1));
    }
  }
  if (save) savePrefs();
}

// ------------------------------------------------------------------ main
void setup() {
  Serial.begin(115200);
  motorsInit();
  eyesInit();
  prefs.begin("lik", false);
  loadPrefs();

  imuOk = imuInit();
  if (!imuOk) mode = 0;
  Serial.printf("MPU6050: %s\n", imuOk ? "found" : "not found (tank mode only)");

  WiFi.mode(WIFI_AP);
  WiFi.softAP(AP_SSID, AP_PASS);
  WiFi.setTxPower(WIFI_POWER_8_5dBm);  // less current spike on a single Li-ion; plenty for one room
  dns.start(53, "*", WiFi.softAPIP());  // any address opens the control page

  server.on("/", handleRoot);
  server.on("/j", handleJoy);
  server.on("/set", handleSet);
  server.on("/s", handleStatus);
  server.onNotFound(handleRoot);
  server.begin();
  Serial.printf("Wi-Fi \"%s\" ready, open http://%s\n", AP_SSID, WiFi.softAPIP().toString().c_str());
  bleInit();
  Serial.println("Bluetooth LE ready (web app: Connect)");
}

void loop() {
  static uint32_t lastCtl = micros(), lastEye = 0, lastBat = 0;
  dns.processNextRequest();
  server.handleClient();
  bleProcess();

  uint32_t nowUs = micros();
  if (nowUs - lastCtl >= 5000) {  // 200 Hz
    float dt = (nowUs - lastCtl) / 1e6f;
    lastCtl = nowUs;
    uint32_t now = millis();
    bool idle = now - lastCmdMs > 1500 && fabsf(thr) < 0.01f && fabsf(turn) < 0.01f;
    if (imuOk) imuUpdate(dt, idle);
    controlStep(dt, now);
  }
  uint32_t now = millis();
  if (now - lastEye >= 30) {
    lastEye = now;
    eyesUpdate(now);
  }
  if (now - lastBat >= 500) {
    lastBat = now;
    batteryUpdate(now);
  }
}
