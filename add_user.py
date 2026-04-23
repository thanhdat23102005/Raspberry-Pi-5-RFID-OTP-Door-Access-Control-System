import sqlite3
from mfrc522 import SimpleMFRC522

def add_user(uid, name):
    conn = sqlite3.connect('lab_access.db')
    c = conn.cursor()
    c.execute('INSERT OR REPLACE INTO users (uid, name) VALUES (?,?)', (uid, name))
    conn.commit()
    conn.close()
    print(f"✅ User added: {name} — UID: {uid}")

print("Scan your RFID card to get the UID...")
reader = SimpleMFRC522()
uid, _ = reader.read()
print(f"Card UID: {uid}")

name = input("Enter user name: ")
add_user(uid, name)
