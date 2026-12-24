import os
import sqlite3

os.makedirs("instance", exist_ok=True)

connection = sqlite3.connect("instance/techpath.db")

with open("schema.sql") as file:
    connection.executescript(file.read())

    skills = ["Python", "Web Development", "Networking", "Cybersecurity", "Typing"]

for skill in skills:
    connection.execute("INSERT OR IGNORE INTO skills (name) VALUES (?)", (skill,))

columns = [row[1] for row in connection.execute("PRAGMA table_info(learning_sessions)")]

for name, kind in [("objective", "TEXT"), ("started_at", "INTEGER"), ("ended_at", "INTEGER")]:
    if name not in columns:
        connection.execute(f"ALTER TABLE learning_sessions ADD COLUMN {name} {kind}")
connection.commit()
connection.close()

print("Database created.")