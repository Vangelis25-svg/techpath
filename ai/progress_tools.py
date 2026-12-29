"""Read-only learning analytics for TechPath's AI Mentor."""
from datetime import date
from pathlib import Path
import sqlite3

DATABASE = Path(__file__).resolve().parents[1] / "instance" / "techpath.db"


def get_learning_progress(database=None):
    """Return verified learning, workload and next-action information."""
    db_path = Path(database) if database else DATABASE
    connection = sqlite3.connect(str(db_path))
    connection.row_factory = sqlite3.Row
    today = date.today().isoformat()
    try:
        skills = connection.execute(
            "SELECT id, name FROM skills ORDER BY name"
        ).fetchall()
        totals = connection.execute("""
            SELECT COUNT(*) AS total_sessions,
                   COALESCE(SUM(minutes), 0) AS total_study_minutes
            FROM learning_sessions
        """).fetchone()
        by_skill = connection.execute("""
            SELECT s.name AS skill, COUNT(ls.id) AS total_sessions,
                   COALESCE(SUM(ls.minutes), 0) AS total_minutes
            FROM skills s LEFT JOIN learning_sessions ls ON ls.skill_id = s.id
            GROUP BY s.id, s.name ORDER BY total_minutes DESC, s.name
        """).fetchall()
        total_minutes = totals["total_study_minutes"] or 0
        distribution = [
            {"skill": row["skill"], "sessions": row["total_sessions"],
             "minutes": row["total_minutes"],
             "percentage": round(row["total_minutes"] * 100 / total_minutes, 1)
             if total_minutes else 0}
            for row in by_skill
        ]
        recent = connection.execute("""
            SELECT s.name AS skill, ls.topic, ls.minutes, ls.session_date
            FROM learning_sessions ls JOIN skills s ON s.id = ls.skill_id
            ORDER BY ls.id DESC LIMIT 8
        """).fetchall()
        lesson_counts = connection.execute("""
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN completed_date IS NOT NULL THEN 1 ELSE 0 END) AS completed
            FROM lessons
        """).fetchone()
        challenge_counts = connection.execute("""
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) AS completed
            FROM challenges
        """).fetchone()
        assignment_counts = connection.execute("""
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN status = 'Submitted' THEN 1 ELSE 0 END) AS submitted,
                   SUM(CASE WHEN status != 'Submitted' AND due_date IS NOT NULL AND due_date < ? THEN 1 ELSE 0 END) AS overdue
            FROM assignments
        """, (today,)).fetchone()
        goals = connection.execute("""
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN done = 0 THEN 1 ELSE 0 END) AS open
            FROM goals
        """).fetchone()
        active = connection.execute("""
            SELECT a.topic, s.name AS skill
            FROM active_session a JOIN skills s ON s.id = a.skill_id
            WHERE a.id = 1
        """).fetchone()
        due_reviews = connection.execute("""
            SELECT COUNT(*) FROM learning_sessions ls
            JOIN reviews r ON r.session_id = ls.id
            WHERE 1 = 0
        """).fetchone()[0]
        # Revision scheduling is calculated from session dates and completed review intervals.
        completed_reviews = {
            (row["session_id"], row["interval_days"])
            for row in connection.execute("SELECT session_id, interval_days FROM reviews")
        }
        due_reviews = 0
        for row in connection.execute("SELECT id, session_date FROM learning_sessions"):
            try:
                studied = date.fromisoformat(row["session_date"])
            except (TypeError, ValueError):
                continue
            for interval in (1, 3, 7, 14):
                if (date.today() - studied).days >= interval and (row["id"], interval) not in completed_reviews:
                    due_reviews += 1
        return {
            "skills": [row["name"] for row in skills],
            "total_sessions": totals["total_sessions"],
            "total_study_minutes": total_minutes,
            "sessions_by_skill": [dict(row) for row in by_skill],
            "study_distribution": distribution,
            "total_lessons": lesson_counts["total"] or 0,
            "completed_lessons": lesson_counts["completed"] or 0,
            "total_challenges": challenge_counts["total"] or 0,
            "completed_challenges": challenge_counts["completed"] or 0,
            "assignments_total": assignment_counts["total"] or 0,
            "assignments_submitted": assignment_counts["submitted"] or 0,
            "overdue_assignments": assignment_counts["overdue"] or 0,
            "total_goals": goals["total"] or 0,
            "open_goals": goals["open"] or 0,
            "due_reviews": due_reviews,
            "active_session": dict(active) if active else None,
            "recent_sessions": [dict(row) for row in recent],
        }
    finally:
        connection.close()
