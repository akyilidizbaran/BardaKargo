import sys
import os
sys.path.append(os.getcwd())
from app.db import execute
from werkzeug.security import generate_password_hash

def create_admin():
    print("Creating admin user...")
    try:
        hashed = generate_password_hash("admin123")
        execute("INSERT INTO auth_users (username, password_hash, role) VALUES ('admin', %s, 'ADMIN')", (hashed,))
        print("Admin created: admin / admin123")
    except Exception as e:
        print(f"Error (maybe exists): {e}")

if __name__ == "__main__":
    create_admin()
