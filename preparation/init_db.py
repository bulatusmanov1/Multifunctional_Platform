import sqlite3

conn = sqlite3.connect("LK_project.db")
cursor = conn.cursor()

cursor.execute('''CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,
    password TEXT,
    first_name TEXT,
    last_name TEXT,
    created_at TEXT,
    last_login TEXT,
    last_logout TEXT,
    department TEXT,
    access_level TEXT,
    key TEXT
)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    created_at TEXT,
    filename TEXT,
    content TEXT,
    access_level TEXT,
    file BLOB NOT NULL
)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS keys (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key_id INTEGER,
    key TEXT,
    created_at TEXT,
    valid_until TEXT,
    access_level TEXT,
    count INTEGER
)''')

conn.commit()
conn.close()
print("Database initialized.")