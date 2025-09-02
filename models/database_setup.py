import sqlite3
import os

def create_database():
    if os.path.exists("parking_app.db"):
        os.remove("parking_app.db")

    conn = sqlite3.connect("parking_app.db")
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        INSERT INTO users (username, email, password, role)
        VALUES ('admin', 'admin@parking.com', 'adminpass', 'admin')
    ''')

    conn.commit()
    conn.close()
    print("✅ Database initialized with admin user!")

if __name__ == '__main__':
    create_database()
