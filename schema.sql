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
CREATE TABLE IF NOT EXISTS typing_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    wpm INTEGER NOT NULL,
    accuracy INTEGER NOT NULL,
    minutes INTEGER NOT NULL,
    session_date TEXT NOT NULL DEFAULT (date('now'))
);
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);