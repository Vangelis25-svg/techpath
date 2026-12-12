import sqlite3
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)
def get_db_connection():
    connection = sqlite3.connect("instance/techpath.db")
    connection.row_factory = sqlite3.Row
    return connection

@app.route("/")
def home():
    connection = get_db_connection()
    skills = connection.execute("SELECT * FROM skills").fetchall()
    sessions = connection.execute(
        """
        SELECT learning_sessions.session_date, skills.name AS skill_name,
               learning_sessions.topic, learning_sessions.minutes
        FROM learning_sessions
        JOIN skills ON learning_sessions.skill_id = skills.id
        ORDER BY learning_sessions.id DESC
        LIMIT 5
        """
    ).fetchall()
    stats = connection.execute(
        "SELECT COUNT(*) AS total_sessions, COALESCE(SUM(minutes), 0) AS total_minutes FROM learning_sessions"
    ).fetchone()
    connection.close()
    return render_template("home.html", name="Issaka", skills=skills, sessions=sessions, stats=stats)
@app.route("/log", methods=["GET", "POST"])
def log_session():
    connection = get_db_connection()

    if request.method == "POST":
        skill_id = request.form["skill_id"]
        topic = request.form["topic"]
        minutes = request.form["minutes"]
        notes = request.form["notes"]

        connection.execute(
            "INSERT INTO learning_sessions (skill_id, topic, minutes, notes) VALUES (?, ?, ?, ?)",
            (skill_id, topic, minutes, notes),
        )
        connection.commit()
        connection.close()
    return redirect(url_for("home", saved=1))

    skills = connection.execute("SELECT * FROM skills").fetchall()
    connection.close()
    return render_template("log.html", skills=skills)
@app.route("/timer")
def timer():
    connection = get_db_connection()
    skills = connection.execute("SELECT * FROM skills").fetchall()
    connection.close()
    return render_template("timer.html", skills=skills)

@app.route("/about")
def about():
    return "TechPath tracks my learning."

@app.route("/hello")
def hello():
    return "Hello, Issaka!"

if __name__ == "__main__":
    app.run(debug=True)