import sqlite3
import RPi.GPIO as GPIO
from mfrc522 import SimpleMFRC522

DB_NAME = 'lab_access.db'

def connect_db():
    return sqlite3.connect(DB_NAME)

def list_users():
    print("\n--- 📋 CURRENT USERS ---")
    conn = connect_db()
    c = conn.cursor()
    c.execute('SELECT uid, name FROM users')
    rows = c.fetchall()
    
    if not rows:
        print("No users found in the database.")
    else:
        print(f"{'UID':<15} | {'NAME'}")
        print("-" * 35)
        for row in rows:
            print(f"{row[0]:<15} | {row[1]}")
    conn.close()

def add_user():
    print("\n--- ➕ ADD NEW USER ---")
    print("Please scan the new RFID card...")
    reader = SimpleMFRC522()
    
    try:
        uid, _ = reader.read()
        print(f"Card detected! UID: {uid}")
        name = input("Enter the new user's name: ")
        
        conn = connect_db()
        c = conn.cursor()
        # INSERT OR REPLACE updates the name if the card UID already exists
        c.execute('INSERT OR REPLACE INTO users (uid, name) VALUES (?,?)', (str(uid), name))
        conn.commit()
        conn.close()
        print(f"✅ Successfully added user: {name}")
    except Exception as e:
        print(f"⚠️ Error reading card: {e}")
    finally:
        GPIO.cleanup()

def remove_user():
    print("\n--- ❌ REMOVE USER ---")
    list_users()
    
    uid_to_remove = input("\nEnter the UID of the user you want to remove (or press Enter to cancel): ")
    
    if not uid_to_remove.strip():
        print("Operation cancelled.")
        return

    conn = connect_db()
    c = conn.cursor()
    c.execute('DELETE FROM users WHERE uid=?', (str(uid_to_remove),))
    
    if c.rowcount > 0:
        print(f"✅ Successfully removed UID: {uid_to_remove}")
    else:
        print("⚠️ UID not found in the database. No one was removed.")
        
    conn.commit()
    conn.close()

def main():
    while True:
        print("\n" + "="*35)
        print("   ⚙️ USER MANAGEMENT MENU")
        print("="*35)
        print("1. List all users")
        print("2. Add a new user (Scan Card)")
        print("3. Remove a user (By UID)")
        print("4. Exit")
        
        choice = input("\nSelect an option (1-4): ")
        
        if choice == '1':
            list_users()
        elif choice == '2':
            add_user()
        elif choice == '3':
            remove_user()
        elif choice == '4':
            print("Exiting User Management. Goodbye!")
            break
        else:
            print("⚠️ Invalid choice, please try again.")

if __name__ == '__main__':
    # Ensure the users table exists just in case
    conn = connect_db()
    conn.execute('''CREATE TABLE IF NOT EXISTS users (uid TEXT PRIMARY KEY, name TEXT)''')
    conn.close()
    
    try:
        main()
    except KeyboardInterrupt:
        print("\nExiting...")
        GPIO.cleanup()
