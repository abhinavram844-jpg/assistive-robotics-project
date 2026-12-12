// =====================================================================
// uno_main.ino  —  Arduino Uno (bottom of the robot)
//
// Jobs:
//   1. Read the 3 bottom ultrasonic sensors and send them to the Pi
//   2. Take motor commands from the Pi and drive the 2 BTS7960 drivers
//   3. Safety: refuse to drive forward if anything is closer than STOP_CM,
//              and stop the motors if the Pi goes quiet for CMD_TIMEOUT ms
//
// Serial (USB, 115200 baud):
//   Uno -> Pi :  B,center,left,right | got L,R | motors L,R
//   Pi  -> Uno:  M,left,right        (each -255..255, negative = reverse)
// =====================================================================

// ---- Motor pins (BTS7960 drivers) ----
const int L_RPWM = 5,  L_LPWM = 6,  L_REN = 7,  L_LEN = 8;
const int R_RPWM = 9,  R_LPWM = 10, R_REN = 11, R_LEN = 12;

// ---- Bottom sensors (HC-SR04) ----
const int TRIG[3] = {A0, A2, A4};   // center, left, right
const int ECHO[3] = {A1, A3, A5};

// ---- Settings ----
const int STOP_CM = 20;                  // won't drive forward if anything is closer
const unsigned long CMD_TIMEOUT = 1000;  // stop if no command for 1 s

int dist[3] = {999, 999, 999};
int cmdL = 0, cmdR = 0, curL = 1, curR = 1;
unsigned long lastCmd = 0;
String buf = "";

void setMotor(int rpwm, int lpwm, int ren, int len, int speed) {
  speed = constrain(speed, -255, 255);
  analogWrite(rpwm, 0); analogWrite(lpwm, 0);
  if (speed == 0) { digitalWrite(ren, LOW); digitalWrite(len, LOW); return; }
  digitalWrite(ren, HIGH); digitalWrite(len, HIGH);
  if (speed > 0) analogWrite(rpwm, speed); else analogWrite(lpwm, -speed);
}

void drive(int l, int r) {
  if (l == curL && r == curR) return;            // only change when needed
  setMotor(L_RPWM, L_LPWM, L_REN, L_LEN, -l);    // left motor is wired reversed
  setMotor(R_RPWM, R_LPWM, R_REN, R_LEN, r);
  curL = l; curR = r;
}

int readCm(int i) {
  digitalWrite(TRIG[i], LOW);  delayMicroseconds(2);
  digitalWrite(TRIG[i], HIGH); delayMicroseconds(10);
  digitalWrite(TRIG[i], LOW);
  long t = pulseIn(ECHO[i], HIGH, 15000);        // ~2.5 m max
  if (t == 0) return 999;                        // nothing in range
  return t / 58;                                 // microseconds -> cm
}

void readCommands() {                            // expects lines like: M,120,-120
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\n') {
      if (buf.startsWith("M,")) {
        int comma = buf.indexOf(',', 2);
        if (comma > 0) {
          cmdL = buf.substring(2, comma).toInt();
          cmdR = buf.substring(comma + 1).toInt();
          lastCmd = millis();
        }
      }
      buf = "";
    } else if (ch != '\r') {
      buf += ch;
      if (buf.length() > 30) buf = "";
    }
  }
}

void setup() {
  Serial.begin(115200);
  int pins[] = {L_RPWM, L_LPWM, L_REN, L_LEN, R_RPWM, R_LPWM, R_REN, R_LEN};
  for (int p : pins) pinMode(p, OUTPUT);
  for (int i = 0; i < 3; i++) { pinMode(TRIG[i], OUTPUT); pinMode(ECHO[i], INPUT); }
  drive(0, 0);
}

void loop() {
  for (int i = 0; i < 3; i++) { dist[i] = readCm(i); delay(15); readCommands(); }

  int l = cmdL, r = cmdR;
  if (millis() - lastCmd > CMD_TIMEOUT) { l = 0; r = 0; }          // no orders -> stop

  bool forward = (l >= 0 && r >= 0 && (l + r) > 0);
  bool blocked = dist[0] < STOP_CM || dist[1] < STOP_CM || dist[2] < STOP_CM;
  if (forward && blocked) { l = 0; r = 0; }                         // safety stop

  drive(l, r);

  // B,center,left,right | received L,R | sending L,R
  Serial.print("B,"); Serial.print(dist[0]);
  Serial.print(",");  Serial.print(dist[1]);
  Serial.print(",");  Serial.print(dist[2]);
  Serial.print(" | got "); Serial.print(cmdL); Serial.print(","); Serial.print(cmdR);
  Serial.print(" | motors "); Serial.print(l); Serial.print(","); Serial.println(r);
}
