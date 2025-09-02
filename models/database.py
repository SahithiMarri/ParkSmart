import sqlite3
import os
from datetime import datetime

def create_database():
    """Create the database and all required tables"""
    
    # Remove existing database if it exists (for fresh start)
    if os.path.exists('parking_app.db'):
        os.remove('parking_app.db')
    
    conn = sqlite3.connect('parking_app.db')
    cursor = conn.cursor()
    
    # Create Users table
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
    
    # Create Parking Lots table
    cursor.execute('''
        CREATE TABLE parking_lots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price_per_hour REAL NOT NULL,
            address TEXT NOT NULL,
            pincode TEXT NOT NULL,
            max_spots INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create Parking Spots table
    cursor.execute('''
        CREATE TABLE parking_spots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lot_id INTEGER NOT NULL,
            spot_number INTEGER NOT NULL,
            status TEXT DEFAULT 'A',
            FOREIGN KEY (lot_id) REFERENCES parking_lots (id) ON DELETE CASCADE
        )
    ''')
    
    # Create Reservations table
    cursor.execute('''
        CREATE TABLE reservations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            spot_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            parking_in_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            parking_out_time TIMESTAMP NULL,
            cost REAL DEFAULT 0,
            status TEXT DEFAULT 'active',
            FOREIGN KEY (spot_id) REFERENCES parking_spots (id),
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Insert default admin user
    cursor.execute('''
        INSERT INTO users (username, email, password, role)
        VALUES ('admin', 'admin@parking.com', 'adminpass', 'admin')
    ''')
    
    # Create some sample parking lots for demo
    sample_lots = [
        ('City Center Mall', 25.0, '123 Main Street', '12345', 10),
        ('Downtown Plaza', 30.0, '456 Business Ave', '67890', 15),
        ('Airport Parking', 40.0, '789 Terminal Road', '54321', 20)
    ]
    
    for lot in sample_lots:
        cursor.execute('''
            INSERT INTO parking_lots (name, price_per_hour, address, pincode, max_spots)
            VALUES (?, ?, ?, ?, ?)
        ''', lot)
        
        lot_id = cursor.lastrowid
        
        # Create parking spots for this lot
        for spot_num in range(1, lot[4] + 1):
            cursor.execute('''
                INSERT INTO parking_spots (lot_id, spot_number, status)
                VALUES (?, ?, 'A')
            ''', (lot_id, spot_num))
    
    conn.commit()
    conn.close()
    print("Database created successfully with sample data!")

if __name__ == '__main__':
    create_database()