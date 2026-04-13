from gpiozero import DigitalInputDevice, DigitalOutputDevice, PWMOutputDevice
import threading
import time

# ================== MOTOR 1 PINS ==================
ENCA1 = 9
ENCB1 = 27
PWM1  = 20
IN1_1 = 16
IN2_1 = 21

# ================== MOTOR 2 PINS ==================
ENCA2 = 5
ENCB2 = 13
PWM2  = 6
IN1_2 = 10
IN2_2 = 11

# ================== MOTOR 3 PINS ==================
ENCA3 = 19
ENCB3 = 26
PWM3  = 18
IN1_3 = 23
IN2_3 = 12

# ================== MOTOR 4 PINS ==================
ENCA4 = 24
ENCB4 = 25
PWM4  = 4
IN1_4 = 17
IN2_4 = 22

# ================== GPIO SETUP ==================
enca1 = DigitalInputDevice(ENCA1)
encb1 = DigitalInputDevice(ENCB1)

enca2 = DigitalInputDevice(ENCA2)
encb2 = DigitalInputDevice(ENCB2)

enca3 = DigitalInputDevice(ENCA3)
encb3 = DigitalInputDevice(ENCB3)

enca4 = DigitalInputDevice(ENCA4)
encb4 = DigitalInputDevice(ENCB4)

pwm1 = PWMOutputDevice(PWM1, frequency=1000)
pwm2 = PWMOutputDevice(PWM2, frequency=1000)
pwm3 = PWMOutputDevice(PWM3, frequency=1000)
pwm4 = PWMOutputDevice(PWM4, frequency=1000)

in1_1 = DigitalOutputDevice(IN1_1)
in2_1 = DigitalOutputDevice(IN2_1)

in1_2 = DigitalOutputDevice(IN1_2)
in2_2 = DigitalOutputDevice(IN2_2)

in1_3 = DigitalOutputDevice(IN1_3)
in2_3 = DigitalOutputDevice(IN2_3)

in1_4 = DigitalOutputDevice(IN1_4)
in2_4 = DigitalOutputDevice(IN2_4)

# ================== GLOBALS ==================
pos1 = 0
pos2 = 0
pos3 = 0
pos4 = 0

lock1 = threading.Lock()
lock2 = threading.Lock()
lock3 = threading.Lock()
lock4 = threading.Lock()

# ================== ENCODER ISRs ==================
def read_encoder_1():
    global pos1
    with lock1:
        pos1 += 1 if encb1.value else -1

def read_encoder_2():
    global pos2
    with lock2:
        pos2 += 1 if encb2.value else -1

def read_encoder_3():
    global pos3
    with lock3:
        pos3 += 1 if encb3.value else -1

def read_encoder_4():
    global pos4
    with lock4:
        pos4 += 1 if encb4.value else -1

enca1.when_activated = read_encoder_1
enca2.when_activated = read_encoder_2
enca3.when_activated = read_encoder_3
enca4.when_activated = read_encoder_4

# ================== MOTOR CONTROL ==================
def setMotor(pwm, in1, in2, direction):
    if direction == 1:
        pwm.value = 1.0
        in1.on(); in2.off()
    elif direction == -1:
        pwm.value = 1.0
        in1.off(); in2.on()
    else:
        pwm.value = 0.0
        in1.off(); in2.off()

# ================== MAIN LOOP ==================
print("4 Motors + Encoders running (Ctrl+C to stop)")

try:
    while True:
        with lock1: p1 = pos1
        with lock2: p2 = pos2
        with lock3: p3 = pos3
        with lock4: p4 = pos4

        setMotor(pwm1, in1_1, in2_1, 1)
        setMotor(pwm2, in1_2, in2_2, 1)
        setMotor(pwm3, in1_3, in2_3, 1)
        setMotor(pwm4, in1_4, in2_4, 1)
        time.sleep(2)
        print(f"M1:{p1} | M2:{p2} | M3:{p3} | M4:{p4}")

#        setMotor(pwm1, in1_1, in2_1, -1, 180)
#        setMotor(pwm2, in1_2, in2_2, -1, 180)
#        setMotor(pwm3, in1_3, in2_3, -1, 180)
#        setMotor(pwm4, in1_4, in2_4, -1, 180)
#        time.sleep(2)
#        print(f"M1:{p1} | M2:{p2} | M3:{p3} | M4:{p4}")

#        setMotor(pwm1, in1_1, in2_1, 0, 0)
#        setMotor(pwm2, in1_2, in2_2, 0, 0)
#        setMotor(pwm3, in1_3, in2_3, 0, 0)
#        setMotor(pwm4, in1_4, in2_4, 0, 0)
#        time.sleep(1)

except KeyboardInterrupt:
    setMotor(pwm1, in1_1, in2_1, 0)
    setMotor(pwm2, in1_2, in2_2, 0)
    setMotor(pwm3, in1_3, in2_3, 0)
    setMotor(pwm4, in1_4, in2_4, 0)
    print("Stopped")
