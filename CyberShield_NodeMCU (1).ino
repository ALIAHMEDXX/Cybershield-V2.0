// ╔══════════════════════════════════════════════════════════╗
// ║        TEAM 50 — CYBER SHIELD v2.0                       ║
// ║        NodeMCU ESP8266 Firmware                          ║
// ║                                                          ║
// ║  ⚠️  كل الـ Pins شغالة على 3.3V — مش 5V               ║
// ║                                                          ║
// ║  التوصيلات:                                              ║
// ║    D5 (GPIO14) → LED أخضر + مقاومة 220Ω  (SAFE)        ║
// ║    D6 (GPIO12) → LED أحمر + مقاومة 220Ω  (THREAT)      ║
// ║    D7 (GPIO13) → LED أزرق + مقاومة 220Ω  (SCANNING)    ║
// ║    D8 (GPIO15) → Buzzer Active 3.3V       (ALERT)       ║
// ║    GND         → GND مشترك لكل الأجهزة                  ║
// ║                                                          ║
// ║  Arduino IDE Settings:                                   ║
// ║    Board   : NodeMCU 1.0 (ESP-12E Module)               ║
// ║    Upload  : 115200                                      ║
// ║    CPU Freq: 80 MHz                                      ║
// ╚══════════════════════════════════════════════════════════╝

// ── Pin Definitions (D-labels على الـ NodeMCU) ─────────────
#define PIN_GREEN   14   // D5
#define PIN_RED     12   // D6
#define PIN_BLUE    13   // D7
#define PIN_BUZZER  15   // D8

// ── Serial Baud ─────────────────────────────────────────────
// NodeMCU بيستخدم Serial للـ USB بنفس الطريقة
#define BAUD_RATE   9600

// ── State Machine ───────────────────────────────────────────
enum State { IDLE, SCANNING, SAFE, THREAT, IGNORED };
State currentState = IDLE;

bool          blinkOn       = false;
unsigned long lastBlink     = 0;
const int     BLINK_FAST    = 150;   // ms — وميض التهديد
const int     BLINK_SLOW    = 250;   // ms — وميض الفحص

// ══════════════════════════════════════════════════════════
void setup() {
  // ⚠️ NodeMCU بيطبع boot messages على 74880 baud أول ما يشتغل
  // بعدين بنغير لـ 9600 عشان Python تفهمه
  Serial.begin(BAUD_RATE);
  Serial.setTimeout(100);

  pinMode(PIN_GREEN,  OUTPUT);
  pinMode(PIN_RED,    OUTPUT);
  pinMode(PIN_BLUE,   OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);

  allOff();

  // ⚠️ GPIO15 (D8) لازم يبدأ LOW في الـ NodeMCU عشان البوت يشتغل
  // allOff() بتعمل ده تلقائياً

  // انتظر ثانية عشان الـ Serial يستقر
  delay(1000);

  bootAnimation();
}

// ══════════════════════════════════════════════════════════
void loop() {
  // ── قراءة أوامر Python ─────────────────────────────────
  if (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();

    if (cmd == "CYBERSHIELD_HELLO") {
      // handshake — رد فوري
      Serial.println("CYBERSHIELD_OK");

    } else if (cmd == "PING") {
      // keepalive — مفيش رد مطلوب

    } else if (cmd == "SCAN_START") {
      currentState = SCANNING;
      allOff();

    } else if (cmd == "SAFE") {
      currentState = SAFE;
      showSafe();

    } else if (cmd == "THREAT") {
      currentState = THREAT;
      showThreat();

    } else if (cmd == "IGNORED") {
      currentState = IGNORED;
      showIgnored();

    } else if (cmd == "TEST") {
      testSequence();
      currentState = IDLE;
      allOff();
    }
  }

  // ── تحديث مستمر بدون delay() ───────────────────────────
  unsigned long now = millis();

  if (currentState == SCANNING) {
    // وميض أزرق بطيء
    if (now - lastBlink >= BLINK_SLOW) {
      lastBlink = now;
      blinkOn = !blinkOn;
      digitalWrite(PIN_BLUE, blinkOn ? HIGH : LOW);
    }

  } else if (currentState == THREAT) {
    // وميض أحمر سريع + buzzer
    if (now - lastBlink >= BLINK_FAST) {
      lastBlink = now;
      blinkOn = !blinkOn;
      digitalWrite(PIN_RED,    blinkOn ? HIGH : LOW);
      digitalWrite(PIN_BUZZER, blinkOn ? HIGH : LOW);
    }
  }

  // ⚠️ مهم جداً للـ ESP8266 — يخلي الـ WiFi stack يشتغل
  // (حتى لو مش بنستخدم WiFi، ده بيمنع الـ watchdog reset)
  yield();
}

// ══════════════════════════════════════════════════════════
//  HELPERS
// ══════════════════════════════════════════════════════════

void allOff() {
  digitalWrite(PIN_GREEN,  LOW);
  digitalWrite(PIN_RED,    LOW);
  digitalWrite(PIN_BLUE,   LOW);
  digitalWrite(PIN_BUZZER, LOW);
}

void showSafe() {
  allOff();
  digitalWrite(PIN_GREEN, HIGH);
  beep(100);
}

void showThreat() {
  allOff();
  // 3 بيبات تحذير
  for (int i = 0; i < 3; i++) {
    digitalWrite(PIN_RED,    HIGH);
    digitalWrite(PIN_BUZZER, HIGH);
    delay(200);
    digitalWrite(PIN_RED,    LOW);
    digitalWrite(PIN_BUZZER, LOW);
    delay(100);
    yield(); // مهم للـ ESP8266 داخل الـ loops
  }
  // خلي الـ RED شغال — الـ loop هيبلنكه
  digitalWrite(PIN_RED, HIGH);
}

void showIgnored() {
  allOff();
  // وميض أصفر (أحمر + أخضر) مرتين
  for (int i = 0; i < 2; i++) {
    digitalWrite(PIN_RED,   HIGH);
    digitalWrite(PIN_GREEN, HIGH);
    delay(300);
    allOff();
    delay(200);
    yield();
  }
}

void beep(int ms) {
  digitalWrite(PIN_BUZZER, HIGH);
  delay(ms);
  digitalWrite(PIN_BUZZER, LOW);
}

void bootAnimation() {
  // أخضر ← أزرق ← أحمر — مرتين
  for (int i = 0; i < 2; i++) {
    digitalWrite(PIN_GREEN, HIGH); delay(120); digitalWrite(PIN_GREEN, LOW);
    digitalWrite(PIN_BLUE,  HIGH); delay(120); digitalWrite(PIN_BLUE,  LOW);
    digitalWrite(PIN_RED,   HIGH); delay(120); digitalWrite(PIN_RED,   LOW);
    yield();
  }
  // بيبة تأكيد
  beep(80);
}

void testSequence() {
  allOff();
  delay(200);

  // أخضر + بيبة
  digitalWrite(PIN_GREEN, HIGH);
  beep(150);
  delay(300);
  digitalWrite(PIN_GREEN, LOW);

  // أزرق
  digitalWrite(PIN_BLUE, HIGH);
  delay(400);
  digitalWrite(PIN_BLUE, LOW);

  // أحمر + buzzer x3
  for (int i = 0; i < 3; i++) {
    digitalWrite(PIN_RED,    HIGH);
    digitalWrite(PIN_BUZZER, HIGH);
    delay(150);
    digitalWrite(PIN_RED,    LOW);
    digitalWrite(PIN_BUZZER, LOW);
    delay(100);
    yield();
  }

  allOff();
  beep(80);
}
