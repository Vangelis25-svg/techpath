import os
import sqlite3

os.makedirs("instance", exist_ok=True)

connection = sqlite3.connect("instance/techpath.db")

with open("schema.sql") as file:
    connection.executescript(file.read())

    skills = ["Python", "Web Development", "Networking", "Cybersecurity", "Typing"]

for skill in skills:
    connection.execute("INSERT OR IGNORE INTO skills (name) VALUES (?)", (skill,))

connection.commit()
connection.close()

print("Database created.")