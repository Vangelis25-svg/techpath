from multiprocessing.dummy import connection
import time
from datetime import date, timedelta
import os
import random
import secrets
import sqlite3
from ai.recommendations import build_learning_recommendation
from ai.learning_intelligence import build_learning_profile
from ai.adaptive_plan import build_adaptive_plan
from ai.analytics import build_analytics
from flask import Flask, render_template, request, redirect, url_for, session, send_file, jsonify
from werkzeug.security import check_password_hash
from quiz_bank import QUESTIONS

app = Flask(__name__)
app.secret_key = os.environ.get("TECHPATH_SECRET", "dev-only-change-me")
PASSWORD_HASH = os.environ.get("TECHPATH_PASSWORD_HASH")
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_HTTPONLY"] = True


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    return session["csrf_token"]


app.jinja_env.globals["csrf_token"] = csrf_token


@app.before_request
def check_csrf():
    if request.method != "POST":
        return
    sent = request.form.get("csrf_token", "") or request.headers.get("X-CSRF-Token", "")
    expected = session.get("csrf_token", "")
    if not expected or not secrets.compare_digest(sent.encode(), expected.encode()):
        return "This form expired. Go back, refresh the page and try again.", 400


@app.before_request
def require_login():
    if not PASSWORD_HASH:
        return
    if request.endpoint in ("login", "static"):
        return
    if not session.get("logged_in"):
        return redirect(url_for("login"))
def get_db_connection():
    connection = sqlite3.connect("instance/techpath.db")
    connection.row_factory = sqlite3.Row
    return connection
LEVELS = [
    (0, "Newbie Node"),
    (100, "Packet Sniffer"),
    (300, "Script Runner"),
    (600, "Code Weaver"),
    (1000, "Network Ninja"),
    (1500, "Cyber Guardian"),
    (2500, "Tech Master"),
]


# One session can earn at most this much XP, so a forgotten timer doesn't count in full.
MAX_XP_PER_SESSION = 90
XP_PER_REVIEW = 5
XP_PER_CHALLENGE = 20


def get_xp(connection):
    study = connection.execute(
        "SELECT COALESCE(SUM(MIN(minutes, ?)), 0) FROM learning_sessions",
        (MAX_XP_PER_SESSION,),
    ).fetchone()[0]
    reviews = connection.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
    challenges = connection.execute(
        "SELECT COUNT(*) FROM challenges WHERE status = 'Completed'"
    ).fetchone()[0]
    return study + reviews * XP_PER_REVIEW + challenges * XP_PER_CHALLENGE


def get_badges(connection):
    def one(query):
        return connection.execute(query).fetchone()[0]

    sessions = one("SELECT COUNT(*) FROM learning_sessions")
    minutes = one("SELECT COALESCE(SUM(minutes), 0) FROM learning_sessions")
    best_week = one(
        """
        SELECT COALESCE(MAX(days), 0) FROM (
            SELECT COUNT(DISTINCT session_date) AS days
            FROM learning_sessions
            GROUP BY date(session_date, '-6 days', 'weekday 1')
        )
        """
    )
    reviews = one("SELECT COUNT(*) FROM reviews")
    typing = one("SELECT COUNT(*) FROM typing_sessions")

    # (icon, name, what to do, current value, target)
    badges = [
        ("🌱", "First step", "Save 1 session", sessions, 1),
        ("🔥", "Consistent", "Study 4 days in one week", best_week, 4),
        ("🎯", "Ten sessions", "Save 10 sessions", sessions, 10),
        ("⏳", "Five hours", "Study 300 minutes", minutes, 300),
        ("🧠", "Reviser", "Complete 5 revisions", reviews, 5),
        ("⌨️", "Typist", "Log a typing test", typing, 1),
    ]
    return [
        {"icon": icon, "name": name, "goal": goal,
         "progress": min(value, target), "target": target,
         "earned": value >= target}
        for icon, name, goal, value, target in badges
    ]


def get_level(total_xp):
    level_index = 0
    for i, (needed, title) in enumerate(LEVELS):
        if total_xp >= needed:
            level_index = i

    current_needed, title = LEVELS[level_index]

    if level_index + 1 < len(LEVELS):
        next_needed = LEVELS[level_index + 1][0]
        progress = (total_xp - current_needed) / (next_needed - current_needed) * 100
    else:
        next_needed = None
        progress = 100

    return {
        "level": level_index + 1,
        "title": title,
        "xp": total_xp,
        "next_needed": next_needed,
        "progress": round(progress),
    }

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
    level = get_level(get_xp(connection))
    badges = get_badges(connection)
    today = date.today()
    week_start = today - timedelta(days=today.weekday())

    rows = connection.execute(
        "SELECT DISTINCT session_date FROM learning_sessions WHERE session_date >= ?",
        (week_start.isoformat(),),
    ).fetchall()
    studied_days = {row["session_date"] for row in rows}

    week = []
    for i in range(7):
        day = week_start + timedelta(days=i)
        week.append({
            "label": day.strftime("%a"),
            "done": day.isoformat() in studied_days,
            "today": day == today,
        })

    days_done = len(studied_days)
    studied_today = today.isoformat() in studied_days
    weekly_minutes = connection.execute(
        """
        SELECT skills.id AS id, skills.name AS name,
               COALESCE(SUM(learning_sessions.minutes), 0) AS minutes
        FROM skills
        LEFT JOIN learning_sessions
               ON learning_sessions.skill_id = skills.id
              AND learning_sessions.session_date >= ?
        GROUP BY skills.id
        ORDER BY minutes ASC, skills.id ASC
        """,
        (week_start.isoformat(),),
    ).fetchall()
    suggestion = weekly_minutes[0] if weekly_minutes else None
    mission = None
    if suggestion:
        last = connection.execute(
            """
            SELECT topic, next_step FROM learning_sessions
            WHERE skill_id = ? ORDER BY id DESC LIMIT 1
            """,
            (suggestion["id"],),
        ).fetchone()
        if last:
            topic = last["next_step"] or last["topic"]
        else:
            topic = suggestion["name"] + " basics"
        mission = {
            "skill_id": suggestion["id"],
            "skill": suggestion["name"],
            "topic": topic,
            "objective": "Recall what you know, then practise one new thing",
            "minutes": 25,
        }
    best_typing = connection.execute(
        "SELECT MAX(wpm) AS best FROM typing_sessions"
    ).fetchone()
    skill_minutes = connection.execute(
        """
        SELECT skills.name AS name,
               COALESCE(SUM(learning_sessions.minutes), 0) AS minutes
        FROM skills
        LEFT JOIN learning_sessions ON learning_sessions.skill_id = skills.id
        GROUP BY skills.id
        """
    ).fetchall()

    chart_labels = [row["name"] for row in skill_minutes]
    chart_values = [row["minutes"] for row in skill_minutes]
    
    goal_row = connection.execute(
        "SELECT value FROM settings WHERE key = 'weekly_goal'"
    ).fetchone()
    weekly_goal = int(goal_row["value"]) if goal_row else 150
    weekly_total = sum(row["minutes"] for row in weekly_minutes)
    goal_percent = min(100, round(weekly_total / weekly_goal * 100))

    done_rows = connection.execute(
        "SELECT session_id, interval_days FROM reviews"
    ).fetchall()
    done = {(r["session_id"], r["interval_days"]) for r in done_rows}

    recent = connection.execute(
        """
        SELECT learning_sessions.id, learning_sessions.session_date,
               learning_sessions.topic, skills.name AS skill_name
        FROM learning_sessions
        JOIN skills ON learning_sessions.skill_id = skills.id
        WHERE learning_sessions.session_date >= ?
        """,
        ((today - timedelta(days=30)).isoformat(),),
    ).fetchall()

    due_reviews = []
    for s in recent:
        studied = date.fromisoformat(s["session_date"])
        for interval in (1, 3, 7, 14):
            due_date = studied + timedelta(days=interval)
            if due_date <= today and (s["id"], interval) not in done:
                due_reviews.append({
                    "session_id": s["id"],
                    "interval": interval,
                    "topic": s["topic"],
                    "skill": s["skill_name"],
                    "days_late": (today - due_date).days,
                })
    due_reviews.sort(key=lambda r: -r["days_late"])
    due_reviews = due_reviews[:5]

    due_soon = connection.execute(
        """
        SELECT assignments.title, assignments.due_date, courses.name AS course_name
        FROM assignments
        JOIN courses ON assignments.course_id = courses.id
        WHERE assignments.status != 'Submitted'
          AND assignments.due_date IS NOT NULL
          AND assignments.due_date <= ?
        ORDER BY assignments.due_date ASC
        LIMIT 5
        """,
        ((today + timedelta(days=7)).isoformat(),),
    ).fetchall()

    scholarship_soon = connection.execute(
        """
        SELECT name, deadline, deadline_verified
        FROM scholarships
        WHERE deadline IS NOT NULL
          AND status NOT IN ('Submitted', 'Closed')
          AND deadline >= ? AND deadline <= ?
        ORDER BY deadline ASC
        LIMIT 5
        """,
        (today.isoformat(), (today + timedelta(days=14)).isoformat()),
    ).fetchall()

    # Dashboard command-centre summaries. These use recorded database facts only.
    pending_lessons = connection.execute(
        "SELECT COUNT(*) AS total FROM lessons WHERE completed_date IS NULL"
    ).fetchone()["total"]
    pending_challenges = connection.execute(
        "SELECT COUNT(*) AS total FROM challenges WHERE status != 'Completed'"
    ).fetchone()["total"]
    pending_assignments = connection.execute(
        "SELECT COUNT(*) AS total FROM assignments WHERE status != 'Submitted'"
    ).fetchone()["total"]
    active_session = connection.execute(
        "SELECT topic, skill_id FROM active_session WHERE id = 1"
    ).fetchone()
    open_goals = connection.execute(
        "SELECT COUNT(*) AS total FROM goals WHERE done = 0"
    ).fetchone()["total"]

    # Choose one practical next action using transparent priority rules.
    next_step = {
        "title": "Start a focused study session",
        "reason": "No urgent pending item was found. A short session will keep your learning moving.",
        "action": "Start studying",
        "url": url_for("timer"),
        "kind": "study",
    }
    if active_session:
        next_step = {
            "title": "Return to your active study session",
            "reason": f"Your session on {active_session['topic']} is still active. Resume or finish it before starting another.",
            "action": "Open session timer",
            "url": url_for("timer"),
            "kind": "active",
        }
    elif due_reviews:
        review = due_reviews[0]
        next_step = {
            "title": f"Review {review['topic']}",
            "reason": f"A scheduled review for {review['skill']} is due. Reviewing now helps reinforce what you studied.",
            "action": "Open revision",
            "url": url_for("revise"),
            "kind": "review",
        }
    elif due_soon:
        assignment = due_soon[0]
        next_step = {
            "title": f"Work on {assignment['title']}",
            "reason": f"This assignment for {assignment['course_name']} is due {assignment['due_date']}.",
            "action": "View academics",
            "url": url_for("academics"),
            "kind": "deadline",
        }
    elif pending_challenges:
        next_step = {
            "title": "Make progress on a challenge",
            "reason": f"You have {pending_challenges} challenge(s) not yet completed. Pick one and make a small start.",
            "action": "View challenges",
            "url": url_for("challenges"),
            "kind": "challenge",
        }
    elif pending_lessons:
        next_step = {
            "title": "Continue a learning lesson",
            "reason": f"You have {pending_lessons} lesson(s) not yet completed.",
            "action": "View lessons",
            "url": url_for("learn"),
            "kind": "lesson",
        }
    elif not studied_today:
        next_step = {
            "title": "Log today's first study session",
            "reason": "No study session has been recorded today. Even a short session counts.",
            "action": "Start a session",
            "url": url_for("timer"),
            "kind": "study",
        }

    dashboard_counts = {
        "pending_lessons": pending_lessons,
        "pending_challenges": pending_challenges,
        "pending_assignments": pending_assignments,
        "open_goals": open_goals,
        "due_reviews": len(due_reviews),
    }

    connection.close()
    return render_template(
        "home.html",
        name="Issaka",
        skills=skills,
        sessions=sessions,
        stats=stats,
        week=week,
        days_done=days_done,
        chart_labels=chart_labels,
        chart_values=chart_values,
        level=level,
        suggestion=suggestion,
        mission=mission,
        badges=badges,
        best_typing=best_typing,
        weekly_goal=weekly_goal,
        weekly_total=weekly_total,
        goal_percent=goal_percent,
        studied_today=studied_today,
        due_reviews=due_reviews,
        due_soon=due_soon,
        scholarship_soon=scholarship_soon,
        next_step=next_step,
        dashboard_counts=dashboard_counts,
    )
   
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
        
        return redirect(url_for("home", saved=1, xp=min(int(minutes), MAX_XP_PER_SESSION)))

    skills = connection.execute("SELECT * FROM skills").fetchall()
    
    connection.close()
    return render_template("log.html", skills=skills)

@app.route("/timer")
def timer():
    connection = get_db_connection()
    skills = connection.execute("SELECT * FROM skills").fetchall()
    active = connection.execute(
        """
        SELECT active_session.*, skills.name AS skill_name
        FROM active_session
        JOIN skills ON active_session.skill_id = skills.id
        """
    ).fetchone()
    connection.close()

    elapsed = 0
    if active:
        end = active["paused_at"] or int(time.time())
        elapsed = end - active["started_at"] - active["paused_seconds"]

    return render_template(
        "timer.html", skills=skills, active=active, elapsed=elapsed
    )
@app.route("/timer/pause", methods=["POST"])
def pause_timer():
    connection = get_db_connection()
    connection.execute(
        "UPDATE active_session SET paused_at = ? WHERE paused_at IS NULL",
        (int(time.time()),),
    )
    connection.commit()
    connection.close()
    return redirect(url_for("timer"))


@app.route("/timer/resume", methods=["POST"])
def resume_timer():
    connection = get_db_connection()
    connection.execute(
        """
        UPDATE active_session
        SET paused_seconds = paused_seconds + (? - paused_at),
            paused_at = NULL
        WHERE paused_at IS NOT NULL
        """,
        (int(time.time()),),
    )
    connection.commit()
    connection.close()

    return redirect(url_for("timer"))
@app.route("/timer/stop", methods=["POST"])
def stop_timer():
    connection = get_db_connection()
    connection.execute("BEGIN IMMEDIATE")
    active = connection.execute("SELECT * FROM active_session").fetchone()

    if active is None:
        connection.close()
        return redirect(url_for("timer"))

    end = active["paused_at"] or int(time.time())
    elapsed = end - active["started_at"] - active["paused_seconds"]
    minutes = max(1, round(elapsed / 60))

    connection.execute(
        """
        INSERT INTO learning_sessions
            (skill_id, topic, minutes, notes, objective, started_at, ended_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            active["skill_id"],
            active["topic"],
            minutes,
            request.form.get("notes", ""),
            active["objective"],
            active["started_at"],
            end,
        ),
    )

    connection.execute("DELETE FROM active_session")
    connection.commit()
    connection.close()
    return redirect(url_for("home", saved=1, xp=min(minutes, MAX_XP_PER_SESSION)))

@app.route("/timer/start", methods=["POST"])
def start_timer():
    topic = request.form["topic"].strip()
    if not topic:
        return redirect(url_for("timer"))

    connection = get_db_connection()
    connection.execute(
        """
        INSERT OR IGNORE INTO active_session
            (id, skill_id, topic, objective, started_at)
        VALUES (1, ?, ?, ?, ?)
        """,
        (
            request.form["skill_id"],
            topic,
            request.form.get("objective", ""),
            int(time.time()),
        ),
    )
    connection.commit()
    connection.close()
    return redirect(url_for("timer"))

@app.route("/history")
def history():
    connection = get_db_connection()
    sessions = connection.execute(
        """
        SELECT learning_sessions.id, learning_sessions.session_date,
               skills.name AS skill_name, learning_sessions.topic,
               learning_sessions.minutes, learning_sessions.notes
        FROM learning_sessions
        JOIN skills ON learning_sessions.skill_id = skills.id
        ORDER BY learning_sessions.id DESC
        """
    ).fetchall()
    connection.close()
    return render_template("history.html", sessions=sessions)
@app.context_processor
def inject_running_timer():
    if PASSWORD_HASH and not session.get("logged_in"):
        return {}

    connection = get_db_connection()
    running = connection.execute(
        """
        SELECT active_session.*, skills.name AS skill_name
        FROM active_session
        JOIN skills ON active_session.skill_id = skills.id
        """
    ).fetchone()
    connection.close()

    running_elapsed = 0
    if running:
        end = running["paused_at"] or int(time.time())
        running_elapsed = end - running["started_at"] - running["paused_seconds"]

    return {"running": running, "running_elapsed": running_elapsed}
@app.route("/delete/<int:session_id>", methods=["POST"])
def delete_session(session_id):
    connection = get_db_connection()
    connection.execute("DELETE FROM learning_sessions WHERE id = ?", (session_id,))
    connection.commit()
    connection.close()
    return redirect(url_for("history"))

@app.route("/typing", methods=["GET", "POST"])
def typing_page():
    connection = get_db_connection()

    if request.method == "POST":
        wpm = request.form["wpm"]
        accuracy = request.form["accuracy"]
        minutes = request.form["minutes"]

        connection.execute(
            "INSERT INTO typing_sessions (wpm, accuracy, minutes) VALUES (?, ?, ?)",
            (wpm, accuracy, minutes),
        )
        connection.commit()
        connection.close()
        return redirect(url_for("typing_page"))

    tests = connection.execute(
        "SELECT * FROM typing_sessions ORDER BY id DESC LIMIT 10"
    ).fetchall()
    best = connection.execute(
        "SELECT MAX(wpm) AS best_wpm FROM typing_sessions"
    ).fetchone()
    chart_rows = connection.execute(
        "SELECT session_date, wpm, accuracy FROM typing_sessions ORDER BY id"
    ).fetchall()
    chart_labels = [row["session_date"] for row in chart_rows]
    chart_wpm = [row["wpm"] for row in chart_rows]
    chart_accuracy = [row["accuracy"] for row in chart_rows]
    connection.close()
    return render_template(
        "typing.html",
        tests=tests,
        best=best,
        chart_labels=chart_labels,
        chart_wpm=chart_wpm,
        chart_accuracy=chart_accuracy,
    )

@app.route("/about")
def about():
    return "TechPath tracks my learning."

@app.route("/hello")
def hello():
    return "Hello, Issaka!"
@app.route("/edit/<int:session_id>", methods=["GET", "POST"])
def edit_session(session_id):
    connection = get_db_connection()

    if request.method == "POST":
        connection.execute(
            """
            UPDATE learning_sessions
            SET skill_id = ?, topic = ?, minutes = ?, notes = ?
            WHERE id = ?
            """,
            (
                request.form["skill_id"],
                request.form["topic"],
                int(request.form["minutes"]),
                request.form["notes"],
                session_id,
            ),
        )
        connection.commit()
        connection.close()
        return redirect(url_for("history"))

    entry = connection.execute(
        "SELECT * FROM learning_sessions WHERE id = ?", (session_id,)
    ).fetchone()
    skills = connection.execute("SELECT * FROM skills").fetchall()
    connection.close()

    if entry is None:
        return redirect(url_for("history"))

    return render_template("edit.html", entry=entry, skills=skills)
@app.route("/goal", methods=["POST"])
def set_goal():
    goal = max(1, int(request.form["goal"]))

    connection = get_db_connection()
    connection.execute(
        "INSERT OR REPLACE INTO settings (key, value) VALUES ('weekly_goal', ?)",
        (str(goal),),
    )
    connection.commit()
    connection.close()
    return redirect(url_for("home"))
REFLECTION_FIELDS = [
    ("learned", "What I learned"),
    ("difficult", "What I found difficult"),
    ("questions", "Questions I still have"),
    ("practical", "Practical work I did"),
    ("next_step", "What I will study next"),
]


@app.route("/journal")
def journal():
    connection = get_db_connection()
    rows = connection.execute(
        """
        SELECT learning_sessions.session_date, skills.name AS skill_name,
               learning_sessions.topic, learning_sessions.minutes,
               learning_sessions.id, learning_sessions.objective,
               learning_sessions.notes, learning_sessions.learned,
               learning_sessions.difficult, learning_sessions.questions,
               learning_sessions.practical, learning_sessions.next_step
        FROM learning_sessions
        JOIN skills ON learning_sessions.skill_id = skills.id
        ORDER BY learning_sessions.session_date DESC, learning_sessions.id DESC
        """
    ).fetchall()
    connection.close()

    days = {}
    for row in rows:
        day = days.setdefault(
            row["session_date"],
            {"date": row["session_date"], "total": 0, "entries": []},
        )
        day["total"] += row["minutes"]
        day["entries"].append(row)

    return render_template(
        "journal.html", days=list(days.values()), fields=REFLECTION_FIELDS
    )


@app.route("/journal/<int:session_id>", methods=["POST"])
def save_reflection(session_id):
    # Column names come from our own list, never from the form.
    columns = ", ".join(f"{name} = ?" for name, _ in REFLECTION_FIELDS)
    values = [request.form.get(name, "").strip() for name, _ in REFLECTION_FIELDS]

    connection = get_db_connection()
    connection.execute(
        f"UPDATE learning_sessions SET {columns} WHERE id = ?",
        (*values, session_id),
    )
    connection.commit()
    connection.close()
    return redirect(url_for("journal", _anchor=f"s{session_id}"))

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        if PASSWORD_HASH and check_password_hash(PASSWORD_HASH, request.form["password"]):
            session["logged_in"] = True
            return redirect(url_for("home"))
        error = "Wrong password."
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/review", methods=["POST"])
def mark_review():
    connection = get_db_connection()
    connection.execute(
        "INSERT OR IGNORE INTO reviews (session_id, interval_days) VALUES (?, ?)",
        (request.form["session_id"], request.form["interval"]),
    )
    connection.commit()
    connection.close()
    return redirect(url_for("home"))
@app.route("/backup")
def backup():
    filename = "techpath-" + date.today().isoformat() + ".db"
    return send_file("instance/techpath.db", as_attachment=True, download_name=filename)

@app.route("/scholarships", methods=["GET", "POST"])
def scholarships():
    connection = get_db_connection()

    if request.method == "POST":
        connection.execute(
            """
            INSERT INTO scholarships
                (name, provider, deadline, deadline_verified, status, link, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                request.form["name"],
                request.form["provider"],
                request.form["deadline"] or None,
                1 if request.form.get("verified") else 0,
                request.form["status"],
                request.form["link"],
                request.form["notes"],
            ),
        )
        connection.commit()
        connection.close()
        return redirect(url_for("scholarships"))

    items = connection.execute(
        "SELECT * FROM scholarships ORDER BY deadline IS NULL, deadline ASC, id DESC"
    ).fetchall()
    connection.close()
    return render_template("scholarships.html", items=items)

@app.route("/academics", methods=["GET", "POST"])
def academics():
    connection = get_db_connection()

    if request.method == "POST":
        if request.form["form_type"] == "course":
            connection.execute(
                "INSERT INTO courses (code, name, lecturer, notes) VALUES (?, ?, ?, ?)",
                (
                    request.form["code"],
                    request.form["name"],
                    request.form["lecturer"],
                    request.form["notes"],
                ),
            )
        elif request.form["form_type"] == "assignment":
            connection.execute(
                "INSERT INTO assignments (course_id, title, due_date, status, notes) VALUES (?, ?, ?, ?, ?)",
                (
                    request.form["course_id"],
                    request.form["title"],
                    request.form["due_date"] or None,
                    request.form["status"],
                    request.form["notes"],
                ),
            )   
        connection.commit()
        connection.close()
        return redirect(url_for("academics"))

    courses = connection.execute(
        "SELECT * FROM courses ORDER BY name"
    ).fetchall()
    assignments = connection.execute(
        """
        SELECT assignments.*, courses.name AS course_name
        FROM assignments
        JOIN courses ON assignments.course_id = courses.id
        ORDER BY assignments.due_date IS NULL, assignments.due_date ASC
        """
    ).fetchall()
    connection.close()
    return render_template("academics.html", courses=courses, assignments=assignments)

@app.route("/projects", methods=["GET", "POST"])
def projects():
    connection = get_db_connection()

    if request.method == "POST":
        connection.execute(
            "INSERT INTO projects (name, status, link, notes) VALUES (?, ?, ?, ?)",
            (
                request.form["name"],
                request.form["status"],
                request.form["link"],
                request.form["notes"],
            ),
        )
        connection.commit()
        connection.close()
        return redirect(url_for("projects"))

    items = connection.execute(
        "SELECT * FROM projects ORDER BY id DESC"
    ).fetchall()
    connection.close()
    return render_template("projects.html", items=items)
@app.route("/goals", methods=["GET", "POST"])
def goals():
    connection = get_db_connection()

    if request.method == "POST":
        skill_id = request.form.get("skill_id", type=int)
        target_minutes = request.form.get("target_minutes", type=int)
        if not skill_id or not target_minutes or target_minutes < 1:
            skill_id = target_minutes = None

        connection.execute(
            """
            INSERT INTO goals (title, target_date, notes, skill_id, target_minutes)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                request.form["title"],
                request.form["target_date"] or None,
                request.form["notes"],
                skill_id,
                target_minutes,
            ),
        )
        connection.commit()
        connection.close()
        return redirect(url_for("goals"))

    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    rows = connection.execute(
        """
        SELECT goals.*, skills.name AS skill_name,
               (SELECT COALESCE(SUM(minutes), 0)
                FROM learning_sessions
                WHERE learning_sessions.skill_id = goals.skill_id
                  AND session_date >= ?) AS week_minutes
        FROM goals
        LEFT JOIN skills ON goals.skill_id = skills.id
        ORDER BY goals.done ASC, goals.id DESC
        """,
        (week_start.isoformat(),),
    ).fetchall()
    skills = connection.execute("SELECT * FROM skills").fetchall()
    connection.close()

    items = []
    for row in rows:
        goal = dict(row)
        if goal["target_minutes"]:
            goal["achieved"] = goal["week_minutes"] >= goal["target_minutes"]
        else:
            goal["achieved"] = bool(goal["done"])
        items.append(goal)

    done_count = sum(1 for g in items if g["achieved"])
    return render_template(
        "goals.html", items=items, skills=skills, done_count=done_count
    )


@app.route("/goals/<int:goal_id>/toggle", methods=["POST"])
def toggle_goal(goal_id):
    connection = get_db_connection()
    connection.execute("UPDATE goals SET done = 1 - done WHERE id = ?", (goal_id,))
    connection.commit()
    connection.close()
    return redirect(url_for("goals"))


@app.route("/goals/<int:goal_id>/update", methods=["POST"])
def update_goal(goal_id):
    title = request.form["title"].strip()
    target_minutes = request.form.get("target_minutes", type=int)
    connection = get_db_connection()
    if title:
        connection.execute("UPDATE goals SET title = ? WHERE id = ?", (title, goal_id))
    if target_minutes and target_minutes > 0:
        connection.execute(
            "UPDATE goals SET target_minutes = ? WHERE id = ?", (target_minutes, goal_id)
        )
    connection.commit()
    connection.close()
    return redirect(url_for("goals"))


@app.route("/goals/<int:goal_id>/delete", methods=["POST"])
def delete_goal(goal_id):
    connection = get_db_connection()
    connection.execute("DELETE FROM goals WHERE id = ?", (goal_id,))
    connection.commit()
    connection.close()
    return redirect(url_for("goals"))

@app.route("/plan", methods=["GET", "POST"])
def adaptive_plan():
    connection = get_db_connection()
    if request.method == "POST":
        sessions_per_week = request.form.get("sessions_per_week", type=int) or 4
        session_minutes = request.form.get("session_minutes", type=int) or 35
        sessions_per_week = max(1, min(7, sessions_per_week))
        session_minutes = max(10, min(180, session_minutes))
        connection.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", ("plan_sessions_per_week", str(sessions_per_week)))
        connection.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", ("plan_session_minutes", str(session_minutes)))
        connection.commit()
        connection.close()
        return redirect(url_for("adaptive_plan"))

    settings = {row["key"]: row["value"] for row in connection.execute("SELECT key, value FROM settings WHERE key IN ('plan_sessions_per_week', 'plan_session_minutes')").fetchall()}
    sessions_per_week = int(settings.get("plan_sessions_per_week", 4))
    session_minutes = int(settings.get("plan_session_minutes", 35))
    skills = [dict(row) for row in connection.execute("SELECT id, name FROM skills ORDER BY name").fetchall()]
    sessions = [dict(row) for row in connection.execute("""SELECT skills.name AS skill, learning_sessions.topic, learning_sessions.minutes, learning_sessions.session_date
        FROM learning_sessions JOIN skills ON skills.id = learning_sessions.skill_id
        WHERE learning_sessions.session_date >= date('now', '-30 days') ORDER BY learning_sessions.session_date DESC""").fetchall()]
    goals = [dict(row) for row in connection.execute("SELECT title, notes, target_date FROM goals WHERE done = 0 ORDER BY target_date IS NULL, target_date").fetchall()]
    assignments = [dict(row) for row in connection.execute("""SELECT assignments.title, assignments.due_date, courses.name AS course_name FROM assignments
        JOIN courses ON courses.id = assignments.course_id WHERE assignments.status != 'Submitted'
        ORDER BY assignments.due_date IS NULL, assignments.due_date LIMIT 20""").fetchall()]
    reviews = [dict(row) for row in connection.execute("""SELECT learning_sessions.topic FROM reviews JOIN learning_sessions ON learning_sessions.id = reviews.session_id
        WHERE date(learning_sessions.session_date, '+' || reviews.interval_days || ' days') <= date('now') ORDER BY learning_sessions.session_date LIMIT 20""").fetchall()]
    connection.close()
    plan = build_adaptive_plan(skills, sessions, goals, assignments, reviews, sessions_per_week, session_minutes)
    return render_template("plan.html", plan=plan)


@app.route("/analytics")
def analytics():
    connection = get_db_connection()
    sessions = [dict(row) for row in connection.execute("""
        SELECT skills.name AS skill, learning_sessions.minutes, learning_sessions.session_date
        FROM learning_sessions JOIN skills ON skills.id = learning_sessions.skill_id
        ORDER BY learning_sessions.session_date
    """).fetchall()]
    goals = connection.execute("SELECT COUNT(*) AS total, COALESCE(SUM(CASE WHEN done = 1 THEN 1 ELSE 0 END), 0) AS done FROM goals").fetchone()
    assignments = connection.execute("SELECT COUNT(*) AS total, COALESCE(SUM(CASE WHEN status = 'Submitted' THEN 1 ELSE 0 END), 0) AS submitted FROM assignments").fetchone()
    connection.close()
    data = build_analytics(sessions, goals["total"], goals["done"], assignments["total"], assignments["submitted"])
    return render_template("analytics.html", data=data)


@app.route("/progress")
def progress():
    connection = get_db_connection()
    today = date.today()

    totals = connection.execute(
        "SELECT COUNT(*) AS sessions, COALESCE(SUM(minutes), 0) AS minutes FROM learning_sessions"
    ).fetchone()
    by_skill = connection.execute(
        """
        SELECT skills.name AS name,
               COUNT(learning_sessions.id) AS sessions,
               COALESCE(SUM(learning_sessions.minutes), 0) AS minutes
        FROM skills
        LEFT JOIN learning_sessions ON learning_sessions.skill_id = skills.id
        GROUP BY skills.id
        ORDER BY minutes DESC
        """
    ).fetchall()
    day_rows = connection.execute(
        """
        SELECT session_date, SUM(minutes) AS minutes
        FROM learning_sessions
        GROUP BY session_date
        ORDER BY session_date
        """
    ).fetchall()
    reviews = connection.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
    projects = connection.execute(
        "SELECT status, COUNT(*) AS total FROM projects GROUP BY status"
    ).fetchall()
    typing = connection.execute(
        "SELECT wpm, accuracy FROM typing_sessions ORDER BY id"
    ).fetchall()
    connection.close()

    minutes_on = {date.fromisoformat(r["session_date"]): r["minutes"] for r in day_rows}

    # Streaks: days in a row with at least one session.
    longest = run = 0
    previous = None
    for day in sorted(minutes_on):
        run = run + 1 if previous and day - previous == timedelta(days=1) else 1
        longest = max(longest, run)
        previous = day

    current = 0
    day = today if today in minutes_on else today - timedelta(days=1)
    while day in minutes_on:
        current += 1
        day -= timedelta(days=1)

    # Heatmap: the last 12 weeks, starting on a Monday.
    start = today - timedelta(days=today.weekday(), weeks=11)
    heatmap = []
    for i in range((today - start).days + 1):
        day = start + timedelta(days=i)
        minutes = minutes_on.get(day, 0)
        shade = 0 if minutes == 0 else 1 if minutes < 30 else 2 if minutes < 60 else 3
        heatmap.append({"date": day.isoformat(), "minutes": minutes, "shade": shade})

    # Minutes in each of the last 6 months, oldest first.
    months = []
    for back in range(5, -1, -1):
        index = today.year * 12 + today.month - 1 - back
        year, month = index // 12, index % 12 + 1
        total = sum(m for d, m in minutes_on.items() if d.year == year and d.month == month)
        months.append({"label": date(year, month, 1).strftime("%b %Y"), "minutes": total})

    return render_template(
        "progress.html",
        totals=totals,
        by_skill=by_skill,
        active_days=len(minutes_on),
        current_streak=current,
        longest_streak=longest,
        heatmap=heatmap,
        months=months,
        reviews=reviews,
        projects=projects,
        typing=typing,
    )


@app.route("/learn")
def learn():
    connection = get_db_connection()
    rows = connection.execute(
        """
        SELECT lessons.*, skills.name AS skill_name
        FROM lessons
        JOIN skills ON lessons.skill_id = skills.id
        ORDER BY skills.id, lessons.id
        """
    ).fetchall()
    connection.close()

    tracks = {}
    for row in rows:
        track = tracks.setdefault(
            row["skill_name"],
            {"name": row["skill_name"], "done": 0, "total": 0, "levels": {}},
        )
        track["total"] += 1
        track["done"] += 1 if row["completed_date"] else 0
        track["levels"].setdefault(row["level"], []).append(row)

    return render_template("learn.html", tracks=list(tracks.values()))


@app.route("/learn/<int:lesson_id>/toggle", methods=["POST"])
def toggle_lesson(lesson_id):
    connection = get_db_connection()
    connection.execute(
        """
        UPDATE lessons
        SET completed_date = CASE WHEN completed_date IS NULL THEN date('now') END
        WHERE id = ?
        """,
        (lesson_id,),
    )
    connection.commit()
    connection.close()
    return redirect(url_for("learn"))


@app.route("/challenges")
def challenges():
    connection = get_db_connection()
    items = connection.execute(
        """
        SELECT challenges.*, skills.name AS skill_name
        FROM challenges
        JOIN skills ON challenges.skill_id = skills.id
        ORDER BY skills.id, challenges.id
        """
    ).fetchall()
    connection.close()
    done_count = sum(1 for c in items if c["status"] == "Completed")
    return render_template("challenges.html", items=items, done_count=done_count)


@app.route("/challenges/<int:challenge_id>", methods=["POST"])
def update_challenge(challenge_id):
    status = request.form["status"]
    link = request.form["link"].strip()
    if status not in ("Not started", "In progress", "Completed"):
        status = "Not started"
    if link and not link.startswith(("https://", "http://")):
        link = "https://" + link

    connection = get_db_connection()
    connection.execute(
        """
        UPDATE challenges
        SET status = ?, notes = ?, link = ?,
            completed_date = CASE WHEN ? = 'Completed'
                                  THEN COALESCE(completed_date, date('now')) END
        WHERE id = ?
        """,
        (status, request.form["notes"], link, status, challenge_id),
    )
    connection.commit()
    connection.close()
    return redirect(url_for("challenges"))


# Days to wait before asking again, by number of correct answers in a row.
QUIZ_GAPS = [1, 3, 7, 14]


def question_options(question):
    options = list(question[4:7])
    random.Random(question[0]).shuffle(options)
    return options


@app.route("/revise")
def revise():
    connection = get_db_connection()
    attempts = connection.execute(
        "SELECT question_key, correct, attempted_date FROM quiz_attempts ORDER BY id"
    ).fetchall()
    studied = connection.execute(
        """
        SELECT skills.name AS skill, lessons.title AS title
        FROM lessons
        JOIN skills ON lessons.skill_id = skills.id
        WHERE lessons.completed_date IS NOT NULL
           OR EXISTS (SELECT 1 FROM learning_sessions
                      WHERE learning_sessions.skill_id = lessons.skill_id
                        AND learning_sessions.topic = lessons.title)
        """
    ).fetchall()
    connection.close()
    studied = {(r["skill"], r["title"]) for r in studied}

    history = {}
    for a in attempts:
        history.setdefault(a["question_key"], []).append(a)

    # Lower rank is asked sooner: missed, due, studied but new, then other new.
    waiting = []
    for number, q in enumerate(QUESTIONS):
        past = history.get(q[0])
        if not past:
            rank = 2 if (q[1], q[2]) in studied else 3
        elif not past[-1]["correct"]:
            if past[-1]["attempted_date"] == date.today().isoformat():
                rank = 4
            else:
                rank = 0
        else:
            streak = 0
            for a in reversed(past):
                if not a["correct"]:
                    break
                streak += 1
            gap = QUIZ_GAPS[min(streak, len(QUIZ_GAPS)) - 1]
            last = date.fromisoformat(past[-1]["attempted_date"])
            if (date.today() - last).days < gap:
                continue
            rank = 1
        waiting.append((rank, number, q))
    question = min(waiting)[2] if waiting else None

    scores = {}
    for q in QUESTIONS:
        for a in history.get(q[0], []):
            score = scores.setdefault(q[1], {"skill": q[1], "right": 0, "total": 0})
            score["total"] += 1
            score["right"] += a["correct"]

    weak = [q for q in QUESTIONS if q[0] in history and not history[q[0]][-1]["correct"]]

    answered = next((q for q in QUESTIONS if q[0] == request.args.get("answered")), None)
    return render_template(
        "revise.html",
        question=question,
        options=question_options(question) if question else [],
        answered=answered,
        was_right=request.args.get("right") == "1",
        scores=list(scores.values()),
        weak=weak,
    )


@app.route("/revise/answer", methods=["POST"])
def answer_question():
    question = next((q for q in QUESTIONS if q[0] == request.form["key"]), None)
    if question is None:
        return redirect(url_for("revise"))

    right = int(request.form.get("choice") == question[4])
    connection = get_db_connection()
    connection.execute(
        "INSERT INTO quiz_attempts (question_key, correct) VALUES (?, ?)",
        (question[0], right),
    )
    connection.commit()
    connection.close()
    return redirect(url_for("revise", answered=question[0], right=right))


def get_learning_summary(connection):
    recent = connection.execute(
        """
        SELECT skills.name AS skill, s.topic, s.minutes, s.difficult, s.questions
        FROM learning_sessions AS s
        JOIN skills ON s.skill_id = skills.id
        ORDER BY s.id DESC
        LIMIT 8
        """
    ).fetchall()

    latest = {}
    for row in connection.execute("SELECT question_key, correct FROM quiz_attempts ORDER BY id"):
        latest[row["question_key"]] = row["correct"]
    weak = [f"{q[1]}: {q[2]}" for q in QUESTIONS if latest.get(q[0]) == 0]

    week_start = date.today() - timedelta(days=date.today().weekday())
    quietest = connection.execute(
        """
        SELECT skills.name AS name, COALESCE(SUM(s.minutes), 0) AS minutes
        FROM skills
        LEFT JOIN learning_sessions AS s
               ON s.skill_id = skills.id AND s.session_date >= ?
        GROUP BY skills.id
        ORDER BY minutes, skills.id
        LIMIT 1
        """,
        (week_start.isoformat(),),
    ).fetchone()

    results = connection.execute(
        "SELECT skill, score, total, taken_date FROM assessments ORDER BY id DESC LIMIT 4"
    ).fetchall()
    done = connection.execute(
        "SELECT title FROM challenges WHERE status = 'Completed'"
    ).fetchall()
    goals = connection.execute("SELECT title FROM goals WHERE done = 0").fetchall()

    return {
        "recent": recent,
        "weak": weak,
        "quietest": quietest,
        "results": results,
        "challenges": [r["title"] for r in done],
        "goals": [r["title"] for r in goals],
    }


@app.route("/mentor")
def mentor():
    connection = get_db_connection()
    summary = get_learning_summary(connection)
    connection.close()

    # Recommendations come only from recorded activity.
    advice = []
    for topic in summary["weak"][:3]:
        advice.append(f"Revisit {topic}. You missed its last quiz question.")
    if summary["quietest"] and summary["recent"]:
        q = summary["quietest"]
        advice.append(f"{q['name']} has the least time this week ({q['minutes']} min).")
    for row in summary["recent"]:
        if row["questions"]:
            advice.append(f"Answer your open question on {row['topic']}: {row['questions']}")
            break

    lines = [
        "I am a beginner. Teach one idea at a time and let me try before giving answers.",
        "",
        "My recent study sessions:",
    ]
    for row in summary["recent"]:
        line = f"- {row['skill']}: {row['topic']} ({row['minutes']} min)"
        if row["difficult"]:
            line += f". Found difficult: {row['difficult']}"
        if row["questions"]:
            line += f". Question: {row['questions']}"
        lines.append(line)
    if not summary["recent"]:
        lines.append("- none yet")
    if summary["weak"]:
        lines.append("Quiz topics I got wrong: " + "; ".join(summary["weak"]))
    for r in summary["results"]:
        lines.append(f"Assessment: {r['skill']} {r['score']}/{r['total']} on {r['taken_date']}")
    if summary["challenges"]:
        lines.append("Challenges completed: " + ", ".join(summary["challenges"]))
    if summary["goals"]:
        lines.append("My goals: " + ", ".join(summary["goals"]))

    connection = get_db_connection()
    skills = [row["name"] for row in connection.execute(
        "SELECT name FROM skills ORDER BY name"
    ).fetchall()]
    connection.close()
    return render_template(
        "mentor.html", advice=advice, context="\n".join(lines), skills=skills,
        assessment_skills=sorted({q[1] for q in QUESTIONS}), csrf=csrf_token()
    )


@app.route("/api/mentor/start", methods=["POST"])
def mentor_start():
    from ai.tutor import create_lesson

    data = request.get_json(silent=True) or {}
    skill = (data.get("skill") or "").strip()
    topic = (data.get("topic") or "").strip()
    if not skill or not topic:
        return jsonify(ok=False, error="Choose a skill and enter a topic."), 400

    connection = get_db_connection()
    skill_row = connection.execute(
        "SELECT id FROM skills WHERE name = ?", (skill,)
    ).fetchone()
    connection.close()
    if not skill_row:
        return jsonify(ok=False, error="That skill was not found in your TechPath records."), 404

    try:
        lesson = create_lesson(f"{skill}: {topic}")
    except Exception as error:
        app.logger.exception("AI lesson generation failed")
        return jsonify(ok=False, error=str(error)), 503

    session["mentor_lesson"] = lesson
    session["mentor_skill_id"] = skill_row["id"]
    session["mentor_skill"] = skill
    session["mentor_topic"] = topic
    session["mentor_started"] = time.time()
    session["mentor_accepted"] = False
    return jsonify(ok=True, lesson={
        "concept": lesson["concept"], "explanation": lesson["explanation"],
        "example": lesson["example"], "question": lesson["question"]
    })


@app.route("/api/mentor/answer", methods=["POST"])
def mentor_answer():
    from ai.tutor import evaluate_answer

    lesson = session.get("mentor_lesson")
    if not lesson:
        return jsonify(ok=False, error="Start a lesson before submitting an answer."), 400
    if session.get("mentor_accepted"):
        return jsonify(ok=False, error="This lesson is complete. Start another lesson."), 400
    data = request.get_json(silent=True) or {}
    answer = (data.get("answer") or "").strip()
    if not answer:
        return jsonify(ok=False, error="Write an answer first."), 400

    try:
        result = evaluate_answer(lesson, answer)
    except Exception as error:
        app.logger.exception("AI answer evaluation failed")
        return jsonify(ok=False, error=str(error)), 503

    if result.get("accepted"):
        session["mentor_accepted"] = True
        elapsed = max(1, int((time.time() - session.get("mentor_started", time.time())) / 60))
        connection = get_db_connection()
        connection.execute(
            "INSERT INTO learning_sessions (skill_id, topic, minutes, notes) VALUES (?, ?, ?, ?)",
            (session.get("mentor_skill_id"), session.get("mentor_topic", lesson.get("concept", "AI Tutor")),
             elapsed, "Completed AI Mentor lesson: " + lesson.get("concept", ""))
        )
        connection.commit()
        connection.close()

    return jsonify(ok=True, evaluation={
        "result": result.get("result", "UNCERTAIN"),
        "feedback": result.get("feedback", "Try again."),
        "evidence": result.get("evidence", ""),
        "hint": result.get("hint", ""),
        "accepted": bool(result.get("accepted"))
    })


@app.route("/api/mentor/reset", methods=["POST"])
def mentor_reset():
    for key in ("mentor_lesson", "mentor_skill_id", "mentor_skill", "mentor_topic",
                "mentor_started", "mentor_accepted"):
        session.pop(key, None)
    return jsonify(ok=True)


@app.route("/api/mentor/manage", methods=["POST"])
def mentor_manage():
    """Deterministic study-management actions for the TechPath AI Mentor."""
    data = request.get_json(silent=True) or {}
    action = (data.get("action") or "").strip().lower()
    connection = get_db_connection()
    try:
        if action == "overview":
            total = connection.execute(
                "SELECT COUNT(*) AS sessions, COALESCE(SUM(minutes), 0) AS minutes FROM learning_sessions"
            ).fetchone()
            by_skill = connection.execute("""
                SELECT skills.name AS skill, COUNT(learning_sessions.id) AS sessions,
                       COALESCE(SUM(learning_sessions.minutes), 0) AS minutes
                FROM skills LEFT JOIN learning_sessions ON learning_sessions.skill_id = skills.id
                GROUP BY skills.id, skills.name ORDER BY minutes DESC, skills.name
            """).fetchall()
            recent = connection.execute("""
                SELECT skills.name AS skill, learning_sessions.topic, learning_sessions.minutes,
                       learning_sessions.session_date
                FROM learning_sessions JOIN skills ON skills.id = learning_sessions.skill_id
                ORDER BY learning_sessions.id DESC LIMIT 5
            """).fetchall()
            goals = connection.execute("SELECT title, done, target_date FROM goals ORDER BY done, id DESC LIMIT 10").fetchall()
            pending_lessons = connection.execute(
                "SELECT COUNT(*) FROM lessons WHERE completed_date IS NULL"
            ).fetchone()[0]
            pending_challenges = connection.execute(
                "SELECT COUNT(*) FROM challenges WHERE status != 'Completed'"
            ).fetchone()[0]
            pending_assignments = connection.execute(
                "SELECT COUNT(*) FROM assignments WHERE status != 'Submitted'"
            ).fetchone()[0]
            overdue_assignments = connection.execute(
                "SELECT COUNT(*) FROM assignments WHERE status != 'Submitted' AND due_date IS NOT NULL AND due_date < date('now')"
            ).fetchone()[0]
            open_goals = connection.execute(
                "SELECT COUNT(*) FROM goals WHERE done = 0"
            ).fetchone()[0]
            active = connection.execute(
                "SELECT topic FROM active_session WHERE id = 1"
            ).fetchone()
            reviewed = {(row["session_id"], row["interval_days"])
                        for row in connection.execute("SELECT session_id, interval_days FROM reviews")}
            due_review_count = 0
            for studied_row in connection.execute("SELECT id, session_date FROM learning_sessions"):
                try:
                    studied_date = date.fromisoformat(studied_row["session_date"][:10])
                except (TypeError, ValueError):
                    continue
                for interval in (1, 3, 7, 14):
                    if (date.today() - studied_date).days >= interval and (studied_row["id"], interval) not in reviewed:
                        due_review_count += 1
            profile_sessions = connection.execute("""
                SELECT skills.name AS skill, learning_sessions.topic,
                       learning_sessions.minutes, learning_sessions.session_date
                FROM learning_sessions
                JOIN skills ON skills.id = learning_sessions.skill_id
                ORDER BY learning_sessions.session_date DESC, learning_sessions.id DESC
            """).fetchall()
            learning_profile = build_learning_profile([dict(row) for row in profile_sessions])

            recommendation_data = {
                "active_session": dict(active) if active else None,
                "overdue_assignments": overdue_assignments,
                "due_reviews": due_review_count,
                "open_goals": open_goals,
                "total_challenges": pending_challenges,
                "completed_challenges": 0,
                "total_lessons": pending_lessons,
                "completed_lessons": 0,
                "by_skill": [dict(row) for row in by_skill],
                "recent": [dict(row) for row in recent],
            }
            recommendation = build_learning_recommendation(recommendation_data)
            next_step = recommendation["next_step"]
            return jsonify(ok=True, overview={
                "sessions": total["sessions"], "minutes": total["minutes"],
                "by_skill": [dict(row) for row in by_skill],
                "recent": [dict(row) for row in recent],
                "goals": [dict(row) for row in goals],
                "counts": {"pending_lessons": pending_lessons, "pending_challenges": pending_challenges,
                           "pending_assignments": pending_assignments, "overdue_assignments": overdue_assignments,
                           "open_goals": open_goals},
                "next_step": next_step,
                "insights": recommendation["insights"],
                "learning_profile": learning_profile
            })

        if action == "log_session":
            skill = (data.get("skill") or "").strip()
            topic = (data.get("topic") or "").strip()
            notes = (data.get("notes") or "").strip()
            try:
                minutes = int(data.get("minutes", 0))
            except (TypeError, ValueError):
                minutes = 0
            if not skill or not topic or not 1 <= minutes <= 1440:
                return jsonify(ok=False, error="Choose a skill, enter a topic, and enter study time from 1 to 1440 minutes."), 400
            skill_row = connection.execute("SELECT id FROM skills WHERE name = ?", (skill,)).fetchone()
            if not skill_row:
                return jsonify(ok=False, error="That skill is not in your TechPath skill list."), 404
            connection.execute(
                "INSERT INTO learning_sessions (skill_id, topic, minutes, notes) VALUES (?, ?, ?, ?)",
                (skill_row["id"], topic, minutes, notes)
            )
            connection.commit()
            return jsonify(ok=True, message=f"Saved {minutes} minutes of {skill} study: {topic}.")

        if action == "goals":
            goals = connection.execute("SELECT id, title, target_date, done, notes FROM goals ORDER BY done, id DESC").fetchall()
            return jsonify(ok=True, goals=[dict(row) for row in goals])

        if action == "create_goal":
            title = (data.get("title") or "").strip()
            target_date = (data.get("target_date") or "").strip() or None
            if not title:
                return jsonify(ok=False, error="Enter a goal title."), 400
            connection.execute("INSERT INTO goals (title, target_date) VALUES (?, ?)", (title, target_date))
            connection.commit()
            return jsonify(ok=True, message="Goal saved to TechPath.")

        return jsonify(ok=False, error="Choose a supported study-management action."), 400
    finally:
        connection.close()


@app.route("/assess", methods=["GET", "POST"])
def assess():
    skill = request.values.get("skill", "")
    questions = [q for q in QUESTIONS if q[1] == skill]
    if not questions:
        return redirect(url_for("mentor"))

    score = None
    missed = []
    if request.method == "POST":
        for q in questions:
            if request.form.get(q[0]) != q[4]:
                missed.append(q)
        score = len(questions) - len(missed)
        connection = get_db_connection()
        connection.execute(
            "INSERT INTO assessments (skill, score, total) VALUES (?, ?, ?)",
            (skill, score, len(questions)),
        )
        connection.commit()
        connection.close()

    return render_template(
        "assess.html",
        skill=skill,
        questions=[(q, question_options(q)) for q in questions],
        score=score,
        missed=missed,
    )


@app.route("/report")
def report():
    connection = get_db_connection()
    today = date.today()
    week_start = today - timedelta(days=today.weekday())

    # The last 4 weeks, oldest first. The final one is this week.
    weeks = []
    for weeks_ago in (3, 2, 1, 0):
        start = week_start - timedelta(weeks=weeks_ago)
        end = start + timedelta(days=6)
        row = connection.execute(
            """
            SELECT COUNT(*) AS sessions,
                   COALESCE(SUM(minutes), 0) AS minutes,
                   COUNT(DISTINCT session_date) AS days
            FROM learning_sessions
            WHERE session_date BETWEEN ? AND ?
            """,
            (start.isoformat(), end.isoformat()),
        ).fetchone()
        weeks.append({
            "start": start.isoformat(),
            "end": end.isoformat(),
            "sessions": row["sessions"],
            "minutes": row["minutes"],
            "days": row["days"],
        })

    totals = weeks[-1]
    difference = totals["minutes"] - weeks[-2]["minutes"]

    by_skill = connection.execute(
        """
        SELECT skills.name AS name,
               COALESCE(SUM(learning_sessions.minutes), 0) AS minutes
        FROM skills
        LEFT JOIN learning_sessions
               ON learning_sessions.skill_id = skills.id
              AND learning_sessions.session_date BETWEEN ? AND ?
        GROUP BY skills.id
        ORDER BY minutes DESC
        """,
        (totals["start"], totals["end"]),
    ).fetchall()

    best_typing = connection.execute(
        "SELECT MAX(wpm) AS best FROM typing_sessions WHERE session_date BETWEEN ? AND ?",
        (totals["start"], totals["end"]),
    ).fetchone()

    # Weekly goals count as done when this week's minutes reach the target.
    goal_counts = connection.execute(
        """
        SELECT COUNT(*) AS total,
               COALESCE(SUM(
                   CASE
                       WHEN target_minutes IS NULL THEN done
                       ELSE (SELECT COALESCE(SUM(minutes), 0)
                             FROM learning_sessions
                             WHERE learning_sessions.skill_id = goals.skill_id
                               AND session_date BETWEEN ? AND ?) >= target_minutes
                   END
               ), 0) AS done
        FROM goals
        """,
        (totals["start"], totals["end"]),
    ).fetchone()
    connection.close()

    top_skill = None
    advice = "No sessions yet this week. Start with 10 minutes."
    if totals["minutes"] > 0:
        top_skill = by_skill[0]["name"]
        share = round(by_skill[0]["minutes"] / totals["minutes"] * 100)
        advice = f"You spent {share}% of your study time on {top_skill} this week."
        if share >= 60:
            advice += f" Consider giving some time to {by_skill[-1]['name']}."

    return render_template(
        "report.html",
        weeks=weeks,
        totals=totals,
        difference=difference,
        by_skill=by_skill,
        top_skill=top_skill,
        advice=advice,
        best_typing=best_typing,
        goal_counts=goal_counts,
    )
if __name__ == "__main__":
    app.run(debug=True)