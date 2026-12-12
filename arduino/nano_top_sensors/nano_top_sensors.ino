// =====================================================================
// nano_top_sensors.ino  —  Arduino Nano (top of the robot)
//
// Reads the 3 top ultrasonic sensors and sends them to the Pi.
//
// Serial (USB, 115200 baud):
//   Nano -> Pi :  T,center,left,right      (cm, 999 = nothing in range)
//
// Note: not yet used by robot.py — needs a USB-C *data* cable to the Pi.
// =====================================================================

const int TRIG[3] = {2, 4, 6};   // center, left, right
const int ECHO[3] = {3, 5, 7};

void setup() {
  Serial.begin(115200);
  for (int i = 0; i < 3; i++) {
    pinMode(TRIG[i], OUTPUT);
    pinMode(ECHO[i], INPUT);
  }
}

int readCm(int i) {
  digitalWrite(TRIG[i], LOW);  delayMicroseconds(2);
  digitalWrite(TRIG[i], HIGH); delayMicroseconds(10);
  digitalWrite(TRIG[i], LOW);
  long t = pulseIn(ECHO[i], HIGH, 15000);   // ~2.5 m max
  if (t == 0) return 999;                    // nothing in range
  return t / 58;                             // microseconds -> cm
}

void loop() {
  int c = readCm(0); delay(20);
  int l = readCm(1); delay(20);
  int r = readCm(2); delay(20);
  Serial.print("T,"); Serial.print(c);
  Serial.print(",");  Serial.print(l);
  Serial.print(",");  Serial.println(r);
}
