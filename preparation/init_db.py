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
    key TEXT,
    salary REAL DEFAULT 0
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

cursor.execute('''CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    number TEXT,
    name TEXT NOT NULL,
    annotation TEXT,
    description TEXT,
    created_at TEXT,
    started_at TEXT,
    finished_at TEXT,
    status TEXT DEFAULT 'active',
    max_team_size INTEGER DEFAULT 8,
    budget_max REAL DEFAULT 0,
    creator_id INTEGER
)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    category TEXT
)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS project_skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER,
    skill_id INTEGER,
    required_level INTEGER,
    weight REAL DEFAULT 1.0,
    required_count INTEGER DEFAULT 1
)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS user_skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    skill_id INTEGER,
    claimed_level INTEGER DEFAULT 0,
    verified_level INTEGER DEFAULT 0,
    UNIQUE(user_id, skill_id)
)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS project_members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER,
    user_id INTEGER,
    role TEXT,
    joined_at TEXT,
    left_at TEXT,
    exit_reason TEXT,
    status TEXT DEFAULT 'busy'
)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER,
    assignee_id INTEGER,
    creator_id INTEGER,
    title TEXT NOT NULL,
    description TEXT,
    status TEXT DEFAULT 'open',
    created_at TEXT,
    deadline TEXT,
    completed_at TEXT
)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS task_comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER,
    user_id INTEGER,
    content TEXT,
    created_at TEXT
)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS evaluations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER,
    evaluator_id INTEGER,
    evaluated_id INTEGER,
    rating REAL,
    comment TEXT,
    eval_type TEXT DEFAULT 'peer',
    created_at TEXT
)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS project_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER,
    user_id INTEGER,
    change_type TEXT,
    description TEXT,
    created_at TEXT
)''')

conn.commit()
conn.close()
print("Database initialized.")