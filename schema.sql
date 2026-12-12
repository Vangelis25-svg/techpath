CREATE TABLE IF NOT EXISTS skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS learning_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    skill_id INTEGER NOT NULL,
    topic TEXT NOT NULL,
    minutes INTEGER NOT NULL,
    notes TEXT,
    session_date TEXT NOT NULL DEFAULT (date('now')),
    FOREIGN KEY (skill_id) REFERENCES skills (id)
);