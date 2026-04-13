"""
Teleop Keyboard Controller – 4 Motor Drive
==========================================
Controls:
  W / ↑   : Forward
  S / ↓   : Backward
  A / ←   : Strafe Left
  D / →   : Strafe Right
  SPACE    : Stop
  +/=      : Increase speed
  -        : Decrease speed
  X        : Exit

Each keypress moves for 0.1 s then stops automatically.

Motor layout (top-down view):
  M1 (FL) ── M2 (FR)
  M3 (BL) ── M4 (BR)
"""

from gpiozero import DigitalInputDevice, DigitalOutputDevice, PWMOutputDevice
import threading
import time
import sys
import termios
import tty

# ───────────────────────────────────────────────
#  CONFIG
# ───────────────────────────────────────────────
MOVE_DURATION = 0.1        # seconds to run motors per keypress
SPEED_STEP    = 0.1
SPEED_MIN     = 0.2
SPEED_MAX     = 1.0
ENCODER_PRINT_INTERVAL = 0.5

# ───────────────────────────────────────────────
#  MOTOR PINS
# ───────────────────────────────────────────────
ENCA1, ENCB1, PWM1, IN1_1, IN2_1 =  9, 27, 20, 16, 21
ENCA2, ENCB2, PWM2, IN1_2, IN2_2 =  5, 13,  6, 10, 11
ENCA3, ENCB3, PWM3, IN1_3, IN2_3 = 19, 26, 18, 23, 12
ENCA4, ENCB4, PWM4, IN1_4, IN2_4 = 24, 25,  4, 17, 22

# ───────────────────────────────────────────────
#  GPIO SETUP
# ───────────────────────────────────────────────
enca1 = DigitalInputDevice(ENCA1);  encb1 = DigitalInputDevice(ENCB1)
enca2 = DigitalInputDevice(ENCA2);  encb2 = DigitalInputDevice(ENCB2)
enca3 = DigitalInputDevice(ENCA3);  encb3 = DigitalInputDevice(ENCB3)
enca4 = DigitalInputDevice(ENCA4);  encb4 = DigitalInputDevice(ENCB4)

pwm1 = PWMOutputDevice(PWM1, frequency=1000)
pwm2 = PWMOutputDevice(PWM2, frequency=1000)
pwm3 = PWMOutputDevice(PWM3, frequency=1000)
pwm4 = PWMOutputDevice(PWM4, frequency=1000)

in1_1 = DigitalOutputDevice(IN1_1); in2_1 = DigitalOutputDevice(IN2_1)
in1_2 = DigitalOutputDevice(IN1_2); in2_2 = DigitalOutputDevice(IN2_2)
in1_3 = DigitalOutputDevice(IN1_3); in2_3 = DigitalOutputDevice(IN2_3)
in1_4 = DigitalOutputDevice(IN1_4); in2_4 = DigitalOutputDevice(IN2_4)

# ───────────────────────────────────────────────
#  ENCODER STATE
# ───────────────────────────────────────────────
pos1 = pos2 = pos3 = pos4 = 0
lock1 = threading.Lock(); lock2 = threading.Lock()
lock3 = threading.Lock(); lock4 = threading.Lock()

def read_encoder_1():
    global pos1
    with lock1: pos1 += 1 if encb1.value else -1

def read_encoder_2():
    global pos2
    with lock2: pos2 += 1 if encb2.value else -1

def read_encoder_3():
    global pos3
    with lock3: pos3 += 1 if encb3.value else -1

def read_encoder_4():
    global pos4
    with lock4: pos4 += 1 if encb4.value else -1

enca1.when_activated = read_encoder_1
enca2.when_activated = read_encoder_2
enca3.when_activated = read_encoder_3
enca4.when_activated = read_encoder_4

# ───────────────────────────────────────────────
#  MOTOR DRIVER
# ───────────────────────────────────────────────
def set_motor(pwm, in1, in2, speed):
    """speed: -1.0 … +1.0"""
    speed = max(-1.0, min(1.0, speed))
    if speed > 0:
        pwm.value = speed
        in1.on(); in2.off()
    elif speed < 0:
        pwm.value = -speed
        in1.off(); in2.on()
    else:
        pwm.value = 0.0
        in1.off(); in2.off()

def stop_all():
    for pwm, a, b in [
        (pwm1, in1_1, in2_1), (pwm2, in1_2, in2_2),
        (pwm3, in1_3, in2_3), (pwm4, in1_4, in2_4),
    ]:
        set_motor(pwm, a, b, 0)

def drive(fl, fr, bl, br):
    set_motor(pwm1, in1_1, in2_1, fl)
    set_motor(pwm2, in1_2, in2_2, fr)
    set_motor(pwm3, in1_3, in2_3, bl)
    set_motor(pwm4, in1_4, in2_4, br)

# ───────────────────────────────────────────────
#  TIMED MOVE  (drive → auto-stop after MOVE_DURATION)
# ───────────────────────────────────────────────
# Single shared timer; rapid keypresses cancel & restart it cleanly.
_stop_timer = None

def move(fl, fr, bl, br):
    """Start motors then stop them after MOVE_DURATION seconds."""
    global _stop_timer
    if _stop_timer is not None and _stop_timer.is_alive():
        _stop_timer.cancel()
    drive(fl, fr, bl, br)
    _stop_timer = threading.Timer(MOVE_DURATION, stop_all)
    _stop_timer.daemon = True
    _stop_timer.start()

def cmd_backward(s):  move( s,  s,  s,  s)
def cmd_forward(s): move(-s, -s, -s, -s)
def cmd_left(s):     move(-s,  -s,  s, s)   # Mecanum strafe left
def cmd_right(s):    move(s, s, -s,  -s)   # Mecanum strafe right

# ───────────────────────────────────────────────
#  KEYBOARD READER
# ───────────────────────────────────────────────
def get_key():
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        ch = sys.stdin.read(1)
        if ch == '\x1b':
            ch2 = sys.stdin.read(1)
            ch3 = sys.stdin.read(1)
            return ch + ch2 + ch3
        return ch
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)

ARROW_UP    = '\x1b[A'
ARROW_DOWN  = '\x1b[B'
ARROW_LEFT  = '\x1b[D'
ARROW_RIGHT = '\x1b[C'

# ───────────────────────────────────────────────
#  ENCODER PRINTER (background thread)
# ───────────────────────────────────────────────
running = True

def encoder_printer():
    while running:
        with lock1: p1 = pos1
        with lock2: p2 = pos2
        with lock3: p3 = pos3
        with lock4: p4 = pos4
        print(f"\r  Encoders → M1:{p1:+7d}  M2:{p2:+7d}  M3:{p3:+7d}  M4:{p4:+7d}   ",
              end='', flush=True)
        time.sleep(ENCODER_PRINT_INTERVAL)

enc_thread = threading.Thread(target=encoder_printer, daemon=True)

# ───────────────────────────────────────────────
#  MAIN
# ───────────────────────────────────────────────
HELP = """
╔══════════════════════════════════════════════╗
║       TELEOP KEYBOARD  –  4-Motor Drive      ║
╠══════════════════════════════════════════════╣
║  W / ↑    Forward        SPACE  Stop         ║
║  S / ↓    Backward       +/-    Speed ±10%   ║
║  A / ←    Left           X      Quit         ║
║  D / →    Right                              ║
╚══════════════════════════════════════════════╝
  Each keypress moves for {dur}s then stops.
  Speed : {speed:.0%}
"""

speed = 0.5
print(HELP.format(dur=MOVE_DURATION, speed=speed))
enc_thread.start()

try:
    while True:
        key = get_key()

        if   key in ('w', 'W', ARROW_UP):    cmd_forward(speed)
        elif key in ('s', 'S', ARROW_DOWN):   cmd_backward(speed)
        elif key in ('a', 'A', ARROW_LEFT):   cmd_left(speed)
        elif key in ('d', 'D', ARROW_RIGHT):  cmd_right(speed)
        elif key == ' ':                       stop_all()
        elif key in ('+', '='):
            speed = min(SPEED_MAX, round(speed + SPEED_STEP, 2))
            print(f"\n  Speed → {speed:.0%}")
        elif key in ('-', '_'):
            speed = max(SPEED_MIN, round(speed - SPEED_STEP, 2))
            print(f"\n  Speed → {speed:.0%}")
        elif key in ('x', 'X', '\x03'):
            break

except KeyboardInterrupt:
    pass

finally:
    running = False
    if _stop_timer:
        _stop_timer.cancel()
    stop_all()
    print("\nStopped. Goodbye!")
