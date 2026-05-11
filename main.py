import RPi.GPIO as GPIO
import sqlite3
import time
import pyotp
import os
from datetime import datetime

from dotenv import load_dotenv
from twilio.rest import Client
from mfrc522 import SimpleMFRC522

# ── Firebase Imports ──────────────────────────────────────
import firebase_admin
from firebase_admin import credentials
from firebase_admin import db

load_dotenv()

# ── Twilio Configuration ──────────────────────────────────
TWILIO_SID   = os.getenv("TWILIO_SID")
TWILIO_TOKEN = os.getenv("TWILIO_TOKEN")
TWILIO_FROM  = os.getenv("TWILIO_FROM")
MY_PHONE     = os.getenv("MY_PHONE")

# ── Firebase Configuration ────────────────────────────────
# Ensure the firebase_key.json file is in the same directory as main.py
try:
    cred = credentials.Certificate('firebase_key.json')
    # URL added here based on your Firebase project name!
    firebase_admin.initialize_app(cred, {
        'databaseURL': 'https://lab-pi5-door-default-rtdb.asia-southeast1.firebasedatabase.app/'
    })
    print("☁️ Firebase initialized successfully.")
except Exception as e:
    print(f"⚠️ Firebase initialization failed (check your JSON file): {e}")

# ── GPIO Pin Configuration ────────────────────────────────
# 2-pin Bipolar LED: Long leg to 27, short leg to 17
LED_G = 17  # Pin 11
LED_R = 27  # Pin 13
SERVO_PIN = 22 # Pin 15

GPIO.setmode(GPIO.BCM)
GPIO.setup(LED_G, GPIO.OUT)
GPIO.setup(LED_R, GPIO.OUT)
GPIO.setup(SERVO_PIN, GPIO.OUT)

# Initialize default state (Red Light)
GPIO.output(LED_R, GPIO.HIGH)
GPIO.output(LED_G, GPIO.LOW)

# Initialize Servo
servo = GPIO.PWM(SERVO_PIN, 50)
servo.start(0)

def set_servo_angle(angle):
    duty = 2 + (angle / 18)
    servo.ChangeDutyCycle(duty)
    time.sleep(0.5)
    servo.ChangeDutyCycle(0) # Stop sending pulse to prevent servo jitter

# ── RFID Reader ───────────────────────────────────────────
reader = SimpleMFRC522()

# ── OTP Configuration ─────────────────────────────────────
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
    # 1. Log to Local SQLite (Works offline)
    try:
        conn = sqlite3.connect('lab_access.db')
        c = conn.cursor()
        c.execute('INSERT INTO access_log (uid, name, result) VALUES (?,?,?)',
                  (str(uid), name, result))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"  ⚠️ SQLite Error: {e}")

    # 2. Log to Cloud Firebase Realtime (Requires Internet)
    try:
        ref = db.reference('access_logs')
        ref.push({
            'uid': str(uid),
            'name': name,
            'result': result,
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        print("  ☁️ Logged to Firebase Realtime Database!")
    except Exception as e:
        print(f"  ⚠️ Firebase Error (Internet drop?): {e}")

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
    set_servo_angle(90)  # Turn motor 90 degrees
    time.sleep(3)        # Wait 3 seconds
    set_servo_angle(0)   # Return to original position
    show_red()
    print("  🔒 Door locked.")

def access_denied():
    print("  ❌ ACCESS DENIED!")
    for _ in range(3):   # Flash red 3 times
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
