# rehash_admin_password.py
import bcrypt
import os
from dotenv import load_dotenv
import mysql.connector
from mysql.connector import Error

# load .env in project root
load_dotenv("universityCourseSystem.env")

def get_db_connection():
    try:
        return mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME")
        )
    except Error as e:
        print("DB connection error:", e)
        return None

def hash_password(password: str) -> str:
    hashed_bytes = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    return hashed_bytes.decode("utf-8")   # store this string in DB

def update_admin_password(admin_id: str, new_plain_password: str):
    conn = get_db_connection()
    if conn is None:
        print("Cannot connect to DB.")
        return False

    hashed = hash_password(new_plain_password)
    try:
        cur = conn.cursor()
        cur.execute("UPDATE admins SET password = %s WHERE admin_id = %s", (hashed, admin_id))
        conn.commit()
        if cur.rowcount == 0:
            print("No admin found with id:", admin_id)
            return False
        print("Password updated for admin", admin_id)
        return True
    except Error as e:
        print("SQL error:", e)
        conn.rollback()
        return False
    finally:
        cur.close()
        conn.close()

def verify_admin_password(admin_id: str, plain_password: str) -> bool:
    conn = get_db_connection()
    if conn is None:
        return False
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT password FROM admins WHERE admin_id = %s", (admin_id,))
        row = cur.fetchone()
        if not row:
            print("Admin not found.")
            return False
        stored = row['password']
        # normalize stored -> bytes for check
        if isinstance(stored, bytes):
            stored_bytes = stored
        else:
            s = str(stored)
            # handle accidental "b'...'" string forms
            if s.startswith("b'") and s.endswith("'"):
                s = s[2:-1]
            stored_bytes = s.encode('utf-8')

        return bcrypt.checkpw(plain_password.encode('utf-8'), stored_bytes)
    finally:
        cur.close()
        conn.close()

if __name__ == "__main__":
    admin_id = input("Admin id to update (e.g. admin001): ").strip()
    new_pw = input("New password to set (plaintext): ").strip()

    ok = update_admin_password(admin_id, new_pw)
    if ok:
        print("Verifying login with new password...")
        if verify_admin_password(admin_id, new_pw):
            print("Verification successful — login will now accept the new password.")
        else:
            print("Verification failed — something went wrong.")
