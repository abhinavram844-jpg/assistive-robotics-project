"""
robot.py — main robot program (runs on the Raspberry Pi 5)

Wanders around avoiding obstacles, looks for a known face with the camera,
turns toward that person, drives to them and stops in front of them.

- Camera + face recognition run in a separate process so driving never waits on it.
- Talks to the Arduino Uno over USB serial:
      Pi  -> Uno:  M,left,right          (motor speeds, -255..255)
      Uno -> Pi :  B,center,left,right   (bottom sensor distances in cm)
- Logs everything to /home/aram/robot_log.txt

Stop it any time with Ctrl+C / Thonny's Stop button. The Uno also stops the
motors by itself if it gets no command for 1 second.
"""

import serial, time, random, pickle
import multiprocessing as mp
import numpy as np

# ================= SETTINGS =================
PORT = '/dev/ttyUSB0'
MAX_SECONDS = 120         # safety limit (raise to 600 when you're happy)

MY_NAME = "ABHINAV"
SCALE = 1.0               # 1.0 = full image, sees your face from ~2 m
TOLERANCE = 0.5           # face match strictness (lower = stricter)

# wandering
FWD = 110
TURN = 150
STOP_FRONT = 30           # obstacle closer than this in front → turn away
CLEAR_FRONT = 50          # keep turning until front is this clear
SIDE_NEAR = 25
SIDE_TOO_CLOSE = 20
DRIVE_BEFORE_LOOK = 4.0   # drive this long, then stop and look for you
LOOK_TIME = 1.5           # stand still this long while looking
TURN_PULSE = 0.5          # avoiding obstacles: turn this long...
TURN_PAUSE = 0.4          # ...then stop this long and re-check

# coming to you
TRACK_TURN = 150          # speed of small turns toward your face
TRACK_PULSE = 0.25        # length of each small turn
APPROACH = 120            # forward speed toward you
CENTER_ZONE = 0.25        # how centered your face must be to drive forward
ARRIVE_CM = 50            # stop this far from you
LOST_AFTER = 3.0          # seconds without seeing you → back to wandering
# ============================================


def camera_process(offset, seen_time, frame_time, fps_val, stop_flag):
    import cv2, face_recognition
    from picamera2 import Picamera2
    with open("/home/aram/encodings.pickle", "rb") as f:
        data = pickle.load(f)
    known, names = data["encodings"], data["names"]
    cam = Picamera2()
    cam.configure(cam.create_preview_configuration(
        main={"format": "XRGB8888", "size": (640, 480)}))
    cam.start()
    time.sleep(1)
    last = time.time()
    while not stop_flag.value:
        t_cap = time.time()
        frame = cam.capture_array()
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGRA2RGB)
        if SCALE != 1.0:
            rgb = cv2.resize(rgb, (0, 0), fx=SCALE, fy=SCALE)
        locs = face_recognition.face_locations(rgb)
        encs = face_recognition.face_encodings(rgb, locs)
        half = rgb.shape[1] / 2
        for (top, right, bottom, left), enc in zip(locs, encs):
            d = face_recognition.face_distance(known, enc)
            i = int(np.argmin(d))
            if d[i] < TOLERANCE and names[i] == MY_NAME:
                offset.value = ((left + right) / 2 - half) / half   # -1 left … +1 right
                seen_time.value = t_cap
                break
        frame_time.value = t_cap
        now = time.time()
        fps_val.value = 1 / (now - last)
        last = now
    cam.stop()


def say(msg):
    line = f"{time.time() - t0:6.1f}s  {msg}"
    print(line)
    log.write(line + "\n")
    log.flush()

def read_sensors():
    while uno.in_waiting:
        line = uno.readline().decode(errors='ignore').strip()
        if line.startswith('B,'):
            try:
                c, l, r = line.split('|')[0].split(',')[1:4]
                dist['c'], dist['l'], dist['r'] = int(c), int(l), int(r)
            except ValueError:
                pass

def send(l, r):
    uno.write(f"M,{int(l)},{int(r)}\n".encode())

def set_state(s):
    global state, state_start
    state = s
    state_start = time.time()
    say(f"-> {s}")


if __name__ == "__main__":
    t0 = time.time()
    log = open('/home/aram/robot_log.txt', 'w')

    # start the camera in its own process
    offset     = mp.Value('d', 0.0)
    seen_time  = mp.Value('d', 0.0)
    frame_time = mp.Value('d', 0.0)
    fps_val    = mp.Value('d', 0.0)
    stop_flag  = mp.Value('b', 0)
    cam_proc = mp.Process(target=camera_process,
                          args=(offset, seen_time, frame_time, fps_val, stop_flag),
                          daemon=True)
    cam_proc.start()

    # connect to the Uno
    uno = serial.Serial(PORT, 115200, timeout=0.05)
    time.sleep(3)
    uno.reset_input_buffer()
    dist = {'c': 999, 'l': 999, 'r': 999}

    state = 'FORWARD'
    state_start = time.time()
    cmd = (0, 0)
    turn_dir = 1
    random_turn_len = 0.5
    next_random = time.time() + random.uniform(10, 20)
    last_look = time.time()
    move_until = 0.0
    found_you = False
    start = time.time()
    last_print = 0

    say("Starting")
    try:
        while not found_you and time.time() - start < MAX_SECONDS:
            if not cam_proc.is_alive():
                say("CAMERA FAILED - is another program using it? Stopping.")
                cmd = (0, 0)
                break
            read_sensors()
            c, l, r = dist['c'], dist['l'], dist['r']
            now = time.time()
            t = now - state_start
            off, seen_t, frame_t, fps = offset.value, seen_time.value, frame_time.value, fps_val.value

            # spotted you → stop and switch to coming to you
            if state != 'TRACK' and now - seen_t < 0.6:
                cmd = (0, 0)
                move_until = now
                set_state('TRACK')

            # ----- coming to you -----
            if state == 'TRACK':
                if c < ARRIVE_CM:
                    cmd = (0, 0)
                    found_you = True
                    say("FOUND YOU! Stopping.")
                elif now - seen_t > LOST_AFTER:
                    cmd = (0, 0)
                    last_look = now
                    set_state('FORWARD')
                elif now < move_until:
                    pass                                     # finishing a small turn
                elif frame_t > move_until + 0.15 and seen_t >= frame_t:
                    # fresh photo with you in it → decide
                    if abs(off) > CENTER_ZONE:               # off to the side → small turn
                        d = 1 if off > 0 else -1
                        cmd = (TRACK_TURN * d, -TRACK_TURN * d)
                        move_until = now + TRACK_PULSE
                    else:                                    # centered → keep rolling, steer gently
                        k = 60 * off
                        cmd = (APPROACH + k, APPROACH - k)
                elif cmd[0] * cmd[1] < 0:
                    cmd = (0, 0)                             # turn finished → stand still, wait for photo
                elif now - seen_t > 1.0:
                    cmd = (0, 0)                             # lost you for 1 s → stop and look

            # ----- wandering -----
            elif state == 'FORWARD':
                if c < STOP_FRONT:
                    cmd = (0, 0)
                    turn_dir = 1 if r > l else -1
                    set_state('TURN')
                elif min(l, r) < SIDE_TOO_CLOSE:
                    turn_dir = 1 if l < r else -1
                    set_state('TURN')
                elif now - last_look > DRIVE_BEFORE_LOOK:
                    cmd = (0, 0)
                    set_state('LOOK')
                elif now > next_random:
                    turn_dir = random.choice([-1, 1])
                    random_turn_len = random.uniform(0.4, 1.0)
                    set_state('RANDOM_TURN')
                elif l < SIDE_NEAR:
                    cmd = (FWD, FWD * 0.4)
                elif r < SIDE_NEAR:
                    cmd = (FWD * 0.4, FWD)
                else:
                    cmd = (FWD, FWD)

            elif state == 'LOOK':
                cmd = (0, 0)
                if t > LOOK_TIME:
                    last_look = now
                    set_state('FORWARD')

            elif state == 'TURN':
                phase = t % (TURN_PULSE + TURN_PAUSE)
                if phase < TURN_PULSE:
                    cmd = (TURN * turn_dir, -TURN * turn_dir)   # turn a bit
                else:
                    cmd = (0, 0)                                # stop and check
                    if phase > TURN_PULSE + 0.2 and c > CLEAR_FRONT:
                        last_look = now
                        set_state('FORWARD')
                if state == 'TURN' and t > 6:
                    set_state('BACKUP')

            elif state == 'BACKUP':
                cmd = (-120, -120)
                if t > 0.6:
                    turn_dir = -turn_dir
                    set_state('TURN')

            elif state == 'RANDOM_TURN':
                cmd = (TURN * turn_dir, -TURN * turn_dir)
                if t > random_turn_len:
                    next_random = now + random.uniform(10, 20)
                    set_state('FORWARD')

            send(*cmd)

            if now - last_print > 0.5:
                face_txt = f"face={off:+.2f}" if now - seen_t < 1 else "face=none "
                say(f"{state:11} front={c:4} left={l:4} right={r:4}  {face_txt}  cam={fps:.1f}fps")
                last_print = now

            time.sleep(0.05)

    finally:
        stop_flag.value = 1
        send(0, 0); time.sleep(0.2); send(0, 0)
        uno.close()
        say("Stopped")
        log.close()
        cam_proc.join(timeout=3)
