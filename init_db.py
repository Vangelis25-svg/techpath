import os
import sqlite3

from challenges import CHALLENGES
from lessons import LESSONS

os.makedirs("instance", exist_ok=True)

connection = sqlite3.connect("instance/techpath.db")

with open("schema.sql") as file:
    connection.executescript(file.read())

    skills = ["Python", "Web Development", "Networking & Cybersecurity", "Typing"]

for skill in skills:
    connection.execute("INSERT OR IGNORE INTO skills (name) VALUES (?)", (skill,))

columns = [row[1] for row in connection.execute("PRAGMA table_info(learning_sessions)")]

for name, kind in [("objective", "TEXT"), ("started_at", "INTEGER"), ("ended_at", "INTEGER")]:
    if name not in columns:
        connection.execute(f"ALTER TABLE learning_sessions ADD COLUMN {name} {kind}")

merged_id = connection.execute(
    "SELECT id FROM skills WHERE name = 'Networking & Cybersecurity'"
).fetchone()[0]

for old_name in ["Networking", "Cybersecurity"]:
    old = connection.execute("SELECT id FROM skills WHERE name = ?", (old_name,)).fetchone()
    if old:
        connection.execute("UPDATE learning_sessions SET skill_id = ? WHERE skill_id = ?", (merged_id, old[0]))
        connection.execute("UPDATE active_session SET skill_id = ? WHERE skill_id = ?", (merged_id, old[0]))
        connection.execute("DELETE FROM skills WHERE id = ?", (old[0],))


goal_columns = [row[1] for row in connection.execute("PRAGMA table_info(goals)")]

for name in ["skill_id", "target_minutes"]:
    if name not in goal_columns:
        connection.execute(f"ALTER TABLE goals ADD COLUMN {name} INTEGER")
        
for skill_name, level, title, objective, exercise in LESSONS:
    connection.execute(
        """
        INSERT OR IGNORE INTO lessons (skill_id, level, title, objective, exercise)
        SELECT id, ?, ?, ?, ? FROM skills WHERE name = ?
        """,
        (level, title, objective, exercise, skill_name),
    )

for skill_name, difficulty, title, instructions, check_text in CHALLENGES:
    connection.execute(
        """
        INSERT OR IGNORE INTO challenges (skill_id, difficulty, title, instructions, check_text)
        SELECT id, ?, ?, ?, ? FROM skills WHERE name = ?
        """,
        (difficulty, title, instructions, check_text, skill_name),
    )

session_columns = [row[1] for row in connection.execute("PRAGMA table_info(learning_sessions)")]

for name in ["learned", "difficult", "questions", "practical", "next_step"]:
    if name not in session_columns:
        connection.execute(f"ALTER TABLE learning_sessions ADD COLUMN {name} TEXT")

connection.commit()
connection.close()

print("Database created.")