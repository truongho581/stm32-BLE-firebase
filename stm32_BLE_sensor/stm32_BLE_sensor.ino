HardwareSerial BLE(USART2);   // PA2 TX, PA3 RX
const int mq6Pin = PA0;

#define BUZZER_PIN PB14       

int thresholdRaw = 500;      
int buzzerManual = 0;         

String rxLine;

void setBuzzer(bool on) {
  digitalWrite(BUZZER_PIN, on ? HIGH : LOW);
}

void handleCmd(String line) {
  line.trim();
  if (line.length() == 0) return;

  // THR=700
  if (line.startsWith("THR=")) {
    int t = line.substring(4).toInt();
    if (t >= 0 && t <= 1023) thresholdRaw = t;
    return;
  }

  // BUZ_MAN=1 / BUZ_MAN=0
  if (line.startsWith("BUZ_MAN=")) {
    int v = line.substring(8).toInt();
    buzzerManual = (v != 0) ? 1 : 0;
    return;
  }
}

void setup() {
  Serial.begin(9600);
  BLE.begin(9600);

  pinMode(mq6Pin, INPUT_ANALOG);

  pinMode(BUZZER_PIN, OUTPUT);
  setBuzzer(false);
}

unsigned long lastSend = 0;

void loop() {
  // ===== Nhận lệnh BLE (Python/Firebase) =====
  while (BLE.available()) {
    char c = (char)BLE.read();
    if (c == '\n') {
      handleCmd(rxLine);
      rxLine = "";
    } else if (c != '\r') {
      rxLine += c;
      if (rxLine.length() > 80) rxLine = ""; // chống tràn
    }
  }

  // ===== Đọc MQ6 raw =====
  int raw = analogRead(mq6Pin);   // 0..1023

  bool alarm = (raw >= thresholdRaw);
  bool buzState = (buzzerManual == 1) || alarm;

  setBuzzer(buzState);

  // ===== Gửi telemetry lên BLE để Python đẩy lên Firebase =====
  if (millis() - lastSend >= 500) {
    lastSend = millis();

    BLE.print("MQ6_RAW="); BLE.print(raw);
    BLE.print(";THR=");    BLE.print(thresholdRaw);
    BLE.print(";ALARM=");  BLE.print(alarm ? 1 : 0);
    BLE.print(";BUZ=");    BLE.println(buzState ? 1 : 0);
  }
}
