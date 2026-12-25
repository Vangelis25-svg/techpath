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
CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    interval_days INTEGER NOT NULL,
    done_date TEXT NOT NULL DEFAULT (date('now')),
    UNIQUE (session_id, interval_days),
    FOREIGN KEY (session_id) REFERENCES learning_sessions (id)
);
CREATE TABLE IF NOT EXISTS scholarships (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    provider TEXT,
    deadline TEXT,
    deadline_verified INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'Researching',
    link TEXT,
    notes TEXT
);
CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT,
    name TEXT NOT NULL,
    lecturer TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS assignments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    due_date TEXT,
    status TEXT NOT NULL DEFAULT 'Not started',
    notes TEXT,
    FOREIGN KEY (course_id) REFERENCES courses (id)
);
CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Idea',
    link TEXT,
    notes TEXT
);
CREATE TABLE IF NOT EXISTS goals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    target_date TEXT,
    done INTEGER NOT NULL DEFAULT 0,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS active_session (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    skill_id INTEGER NOT NULL,
    topic TEXT NOT NULL,
    objective TEXT,
    started_at INTEGER NOT NULL,
    paused_at INTEGER,
    paused_seconds INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (skill_id) REFERENCES skills (id)
);
CREATE TABLE IF NOT EXISTS lessons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    skill_id INTEGER NOT NULL,
    level TEXT NOT NULL,
    title TEXT NOT NULL,
    objective TEXT NOT NULL,
    exercise TEXT NOT NULL,
    completed_date TEXT,
    UNIQUE (skill_id, title),
    FOREIGN KEY (skill_id) REFERENCES skills (id)
);

CREATE TABLE IF NOT EXISTS challenges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    skill_id INTEGER NOT NULL,
    difficulty TEXT NOT NULL,
    title TEXT NOT NULL,
    instructions TEXT NOT NULL,
    check_text TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Not started',
    notes TEXT,
    link TEXT,
    completed_date TEXT,
    UNIQUE (skill_id, title),
    FOREIGN KEY (skill_id) REFERENCES skills (id)
);

CREATE TABLE IF NOT EXISTS quiz_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question_key TEXT NOT NULL,
    correct INTEGER NOT NULL,
    attempted_date TEXT NOT NULL DEFAULT (date('now'))
);

CREATE TABLE IF NOT EXISTS assessments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    skill TEXT NOT NULL,
    score INTEGER NOT NULL,
    total INTEGER NOT NULL,
    taken_date TEXT NOT NULL DEFAULT (date('now'))
);
