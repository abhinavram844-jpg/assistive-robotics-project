"""
face_test.py — camera-only test (no motors)

Shows whether the known face is LEFT / CENTER / RIGHT of the camera view
and how many frames per second face recognition runs at.
Press Q in the window (or Stop in Thonny) to quit.
"""

import face_recognition, cv2, pickle, time
import numpy as np
from picamera2 import Picamera2

MY_NAME = "ABHINAV"
SCALE = 0.5        # shrink image for speed (smaller = faster, but sees less far)
TOLERANCE = 0.5    # lower = stricter match
SHOW = True        # show camera window

with open("/home/aram/encodings.pickle", "rb") as f:
    data = pickle.load(f)
known = data["encodings"]
names = data["names"]

picam2 = Picamera2()
picam2.configure(picam2.create_preview_configuration(
    main={"format": "XRGB8888", "size": (640, 480)}))
picam2.start()
time.sleep(1)

def find_me(frame):
    """Returns (offset, box) if MY face is seen, else (None, None).
       offset: -1 = far left, 0 = center, +1 = far right"""
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGRA2RGB)
    small = cv2.resize(rgb, (0, 0), fx=SCALE, fy=SCALE)
    locs = face_recognition.face_locations(small)
    encs = face_recognition.face_encodings(small, locs)
    for (top, right, bottom, left), enc in zip(locs, encs):
        d = face_recognition.face_distance(known, enc)
        i = int(np.argmin(d))
        if d[i] < TOLERANCE and names[i] == MY_NAME:
            cx = (left + right) / 2 / SCALE              # face center in full image
            offset = (cx - 320) / 320                    # -1 .. +1
            box = [int(v / SCALE) for v in (top, right, bottom, left)]
            return offset, box
    return None, None

print("Running. Press Q in the window (or Stop in Thonny) to quit.")
last = time.time()
while True:
    frame = picam2.capture_array()
    offset, box = find_me(frame)

    now = time.time()
    fps = 1 / (now - last)
    last = now

    if offset is None:
        print(f"no face            ({fps:.1f} fps)")
    else:
        side = "LEFT" if offset < -0.2 else "RIGHT" if offset > 0.2 else "CENTER"
        print(f"{MY_NAME} {side:6} offset={offset:+.2f}  ({fps:.1f} fps)")

    if SHOW:
        img = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
        if box:
            top, right, bottom, left = box
            cv2.rectangle(img, (left, top), (right, bottom), (0, 255, 0), 2)
        cv2.imshow("face_test", img)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

cv2.destroyAllWindows()
picam2.stop()
