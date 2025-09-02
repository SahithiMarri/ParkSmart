import sqlite3

with open('parking_app_schema.sql') as f:
    schema = f.read()

conn = sqlite3.connect('parking_app.db')
conn.executescript(schema)
conn.commit()
conn.close()

print("Database initialized successfully.")
