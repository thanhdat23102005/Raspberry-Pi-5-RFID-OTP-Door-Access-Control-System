import RPi.GPIO as GPIO
import sqlite3
import time
import pyotp
import os

from dotenv import load_dotenv

from twilio.rest import Client
from mfrc522 import SimpleMFRC522

load_dotenv()

TWILIO_SID   = os.getenv("TWILIO_SID")
TWILIO_TOKEN = os.getenv("TWILIO_TOKEN")
TWILIO_FROM  = os.getenv("TWILIO_FROM")
MY_PHONE     = os.getenv("MY_PHONE")

LED_GREEN  = 17   # Pin 11
LED_RED    = 27   # Pin 13
SERVO_PIN  = 22   # Pin 15

GPIO.setmode(GPIO.BCM)
GPIO.setup(LED_GREEN, GPIO.OUT, initial=GPIO.LOW)
GPIO.setup(LED_RED,   GPIO.OUT, initial=GPIO.HIGH)
GPIO.setup(SERVO_PIN, GPIO.OUT)

servo = GPIO.PWM(SERVO_PIN, 50)
servo.start(0)

def set_servo_angle(angle):
    duty = 2 + (angle / 18)
    servo.ChangeDutyCycle(duty)
    time.sleep(0.5)
    servo.ChangeDutyCycle(0)

reader = SimpleMFRC522()
SECRET = pyotp.random_base32()
totp   = pyotp.TOTP(SECRET)

def init_db():
    conn = sqlite3.connect('lab_access.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (uid TEXT PRIMARY KEY, name TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS access_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        uid TEXT, name TEXT, result TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)''')
    conn.commit()
    conn.close()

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
    c.execute('INSERT INTO access_log (uid, name, result) VALUES (?,?,?)', (str(uid), name, result))
    conn.commit()
    conn.close()

def access_granted():
    print("  ✅ ACCESS GRANTED — Door unlocking...")
    GPIO.output(LED_RED,   GPIO.LOW)
    GPIO.output(LED_GREEN, GPIO.HIGH)
    set_servo_angle(90)        # door opens
    time.sleep(3)
    set_servo_angle(0)         # door closes
    GPIO.output(LED_GREEN, GPIO.LOW)
    GPIO.output(LED_RED,   GPIO.HIGH)
    print("  🔒 Door locked.")

def access_denied():
    print("  ❌ ACCESS DENIED!")
    for _ in range(3):
        GPIO.output(LED_RED, GPIO.LOW)
        time.sleep(0.2)
        GPIO.output(LED_RED, GPIO.HIGH)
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

def main():
    init_db()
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
