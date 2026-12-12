"""
test_uno.py — checks the Pi can talk to the Uno

Sends "drive forward" for 2 seconds and prints what the Uno reports back
(sensor distances, the command it received, and what it sent to the motors).
Give the robot room to roll, or put it on a box so the wheels spin in the air.
"""

import serial, time

uno = serial.Serial('/dev/ttyUSB0', 115200, timeout=1)
time.sleep(3)                      # the Uno restarts when the port opens
uno.reset_input_buffer()

print("Driving forward for 2 seconds...")
end = time.time() + 2
while time.time() < end:
    uno.write(b"M,120,120\n")      # keep sending so the Uno doesn't time out
    uno.flush()
    line = uno.readline().decode(errors='ignore').strip()
    print(line)

uno.write(b"M,0,0\n")
uno.flush()
print("Done")
