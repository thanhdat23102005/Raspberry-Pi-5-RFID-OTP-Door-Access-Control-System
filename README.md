<img width="704" height="399" alt="image" src="https://github.com/user-attachments/assets/cd2a0f7b-b086-49ad-8b12-f5342cbb954c" />🔐 Raspberry Pi 5 — RFID + OTP Two-Factor Door Access

A working laboratory access control system that pairs an RFID card with an SMS one-time passcode, logs every entry to the cloud, and physically unlocks a (simulated) door — all on a Raspberry Pi 5.

🎯 What it does
Tap card → get SMS code → enter code → door opens.
<img width="276" height="222" alt="image" src="https://github.com/user-attachments/assets/fe25d6db-e8d5-49df-a1e0-9626b8cc7f04" />


📡 RFID scan via MFRC522 over SPI
📱 OTP via SMS (Twilio, valid for 30 seconds)
🔐 TOTP verification (pyotp, same standard as Google Authenticator)
🟢 Servo + LED physical actuation (red → green, rotates 90°)
☁️ Firebase Realtime Database live cloud logging
💾 SQLite offline backup — no data ever lost
🌐 Live HTML dashboard — monitor access from any browser
⚙️ Admin CLI for user management
🔄 Auto-restart on reboot via crontab @reboot


🏗️ Architecture
  ┌────────┐    ┌──────┐    ┌──────────┐    ┌────────┐    ┌──────────┐
  │  RFID  │───▶│ Pi 5│───▶│  Twilio  │───▶│  OTP  │───▶│ Servo + │
  │  Scan  │    │ Auth │    │ OTP SMS  │    │ Verify │    │   LED    │
  └────────┘    └──┬───┘    └──────────┘    └────────┘    └──────────┘
                   │
                   ▼
        ┌─────────────────────┐
        │ SQLite  +  Firebase │
        │  (local)   (cloud)  │
        └──────────┬──────────┘
                   ▼
           🌐 Live Dashboard
Four clean layers: Edge (hardware) · Security (auth) · Data (dual storage) · Monitoring (dashboard)

🛠️ Tech Stack
LayerTechnologyHardwareRaspberry Pi 5, MFRC522 RFID, SG90 servo, bicolour LEDLanguagePython 3Authenticationpyotp (TOTP, RFC 6238)SMSTwilio REST APIStorageSQLite (local) + Firebase Realtime Database (cloud)DashboardHTML + Firebase JS SDKSecretspython-dotenv + .gitignore protection

📁 Project Structure
├── main.py            # Core authentication loop
├── manage_users.py    # Admin CLI (list / add / remove users)
├── add_user.py        # Standalone user registration
├── index.html         # Live Firebase dashboard
├── .env               # Twilio + Firebase secrets (gitignored)
├── firebase_key.json  # Service account key (gitignored)
└── lab_access.db      # SQLite database

🚀 Quick Start
bash# 1. Clone
git clone https://github.com/thanhdat23102005/Raspberry-Pi-5-RFID-OTP-Door-Access-Control-System.git
cd Raspberry-Pi-5-RFID-OTP-Door-Access-Control-System

# 2. Install dependencies
pip3 install RPi.GPIO rpi-lgpio spidev mfrc522 pyotp twilio \
             firebase-admin python-dotenv --break-system-packages

# 3. Enable SPI on the Pi
sudo raspi-config        # Interface Options → SPI → Enable

# 4. Add your secrets to .env
cat > .env << EOF
TWILIO_SID=your_sid
TWILIO_TOKEN=your_token
TWILIO_FROM=+1234567890
MY_PHONE=+61xxxxxxxxx
EOF

# 5. Drop your firebase_key.json in the project root

# 6. Register your first card
python3 add_user.py

# 7. Run the system
python3 main.py

🧪 Tested Scenarios
Test CaseExpectedResultValid RFID + correct OTPGreen LED, servo 90°, Firebase log✅ PASSValid RFID + wrong OTPRed flash ×3, denied log✅ PASSUnknown RFID cardInstant deny, no SMS sent✅ PASSExpired OTP (>30 sec)pyotp rejects, access denied✅ PASSFirebase loggingLive entry in dashboard✅ PASSSQLite offline logSaved locally on Pi✅ PASS

🔒 Security Highlights

✅ Credentials in .env, never pushed to GitHub
✅ Firebase service account JSON in .gitignore
✅ Firebase rules: public read, authenticated write only
✅ TOTP expires after 30 seconds
✅ Unknown cards rejected before OTP is ever generated (saves SMS cost, prevents abuse)
✅ Every event logged — granted and denied

🚧 Future Improvements

⌨️ Physical 4×4 keypad for OTP input
📺 LCD status display
🔋 UPS for outage resilience
👤 Face recognition as 3rd factor
📱 Mobile app for admins
🏢 Multi-door scalability
