import RPi.GPIO as GPIO
import sqlite3
import time
import pyotp
import os

from dotenv import load_dotenv
from twilio.rest import Client
from mfrc522 import SimpleMFRC522

load_dotenv()

# ── Twilio Configuration ──────────────────────────────────
TWILIO_SID   = os.getenv("TWILIO_SID")
TWILIO_TOKEN = os.getenv("TWILIO_TOKEN")
TWILIO_FROM  = os.getenv("TWILIO_FROM")
MY_PHONE     = os.getenv("MY_PHONE")

#GPIO Pin Configuration ────────────────────────────────
# LED 2 chân: Chân dài vào 27, chân ngắn vào 17
LED_G = 17  # Pin 11
LED_R = 27  # Pin 13
SERVO_PIN = 22 # Pin 15

GPIO.setmode(GPIO.BCM)
GPIO.setup(LED_G, GPIO.OUT)
GPIO.setup(LED_R, GPIO.OUT)
GPIO.setup(SERVO_PIN, GPIO.OUT)

# Khởi tạo trạng thái mặc định (Đèn Đỏ)
GPIO.output(LED_R, GPIO.HIGH)
GPIO.output(LED_G, GPIO.LOW)

# Khởi tạo Servo
servo = GPIO.PWM(SERVO_PIN, 50)
servo.start(0)

def set_servo_angle(angle):
    duty = 2 + (angle / 18)
    servo.ChangeDutyCycle(duty)
    time.sleep(0.5)
    servo.ChangeDutyCycle(0) # Ngắt xung để servo không bị rung

# ── RFID Reader ───────────────────────────────────────────
reader = SimpleMFRC522()

# ── OTP Configuration ─────────────────────────────────────
# Lưu ý: Trong thực tế bạn nên lưu SECRET cố định cho mỗi user trong DB. 
# Ở đây dùng chung 1 SECRET ngẫu nhiên mỗi lần chạy để test nhanh.
SECRET = pyotp.random_base32()
totp   = pyotp.TOTP(SECRET)

# ── Database Functions ────────────────────────────────────
def get_user(uid):
    conn = sqlite3.connect('lab_access.db')
    c = conn.cursor()
    c.execute('SELECT name FROM users WHERE uid=?', (str(uid),))
    row = c.fetchone()
    conn.close()
    return row[0] if row else None

def log_access(uid, name, result):
    conn = sqlite3.connect('lab_access.db')
    c = conn.cursor()
    c.execute('INSERT INTO access_log (uid, name, result) VALUES (?,?,?)',
              (str(uid), name, result))
    conn.commit()
    conn.close()

# ── Hardware Functions ────────────────────────────────────
def show_red():
    GPIO.output(LED_R, GPIO.HIGH)
    GPIO.output(LED_G, GPIO.LOW)

def show_green():
    GPIO.output(LED_R, GPIO.LOW)
    GPIO.output(LED_G, GPIO.HIGH)

def turn_off_led():
    GPIO.output(LED_R, GPIO.LOW)
    GPIO.output(LED_G, GPIO.LOW)

def access_granted():
    print("  ✅ ACCESS GRANTED — Door unlocking...")
    show_green()
    set_servo_angle(90)  # Quay motor 90 độ
    time.sleep(3)        # Đợi 3 giây
    set_servo_angle(0)   # Quay về vị trí cũ
    show_red()
    print("  🔒 Door locked.")

def access_denied():
    print("  ❌ ACCESS DENIED!")
    for _ in range(3):   # Nháy đỏ 3 lần
        turn_off_led()
        time.sleep(0.2)
        show_red()
        time.sleep(0.2)

def send_otp():
    code = totp.now()
    client = Client(TWILIO_SID, TWILIO_TOKEN)
    client.messages.create(
        body=f"Lab Access OTP: {code}\nValid for 30 seconds only.",
        from_=TWILIO_FROM,
        to=MY_PHONE
    )
    print("  📱 OTP sent to your phone!")

# ── Main Loop ─────────────────────────────────────────────
def main():
    print("=" * 40)
    print("   LAB DOOR ACCESS CONTROL SYSTEM")
    print("=" * 40)

    try:
        while True:
            print("\n  Please scan your RFID card...")
            uid, _ = reader.read()
            print(f"  Card UID: {uid}")

            name = get_user(uid)
            if not name:
                print("  ⚠️  Unknown card — access denied!")
                log_access(uid, "Unknown", "DENIED - Unknown card")
                access_denied()
                continue

            print(f"  👤 Welcome {name}! Sending OTP...")
            send_otp()

            entered = input("\n  Enter the 6-digit OTP from your phone: ")

            if totp.verify(entered, valid_window=1):
                log_access(uid, name, "GRANTED")
                access_granted()
            else:
                log_access(uid, name, "DENIED - Wrong OTP")
                access_denied()

            time.sleep(1)

    except KeyboardInterrupt:
        print("\n  System shutting down...")
    finally:
        servo.stop()
        GPIO.cleanup()

if __name__ == "__main__":
    main()
