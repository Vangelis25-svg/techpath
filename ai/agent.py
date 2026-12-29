"""Conservative, database-grounded TechPath progress agent."""
from ai.progress_tools import get_learning_progress


def _next_action(data):
    if data["active_session"]:
        active = data["active_session"]
        return (f"Return to your active session: {active['topic']} ({active['skill']}).",
                "Open the session timer.")
    if data["overdue_assignments"]:
        return (f"You have {data['overdue_assignments']} overdue assignment(s).",
                "Open Academics and work on the earliest deadline.")
    if data["due_reviews"]:
        return (f"You have {data['due_reviews']} scheduled review(s) due.",
                "Open Revision and complete one review.")
    if data["open_goals"]:
        return (f"You have {data['open_goals']} open learning goal(s).",
                "Choose one goal and make a small amount of progress.")
    if data["total_challenges"] > data["completed_challenges"]:
        remaining = data["total_challenges"] - data["completed_challenges"]
        return (f"You have {remaining} challenge(s) not yet completed.",
                "Choose one challenge and attempt it.")
    if data["total_lessons"] > data["completed_lessons"]:
        remaining = data["total_lessons"] - data["completed_lessons"]
        return (f"You have {remaining} lesson(s) not yet completed.",
                "Continue one lesson in Learn.")
    return ("No urgent pending item was identified from the records.",
            "Start a focused study session and record what you learn.")


def format_progress_report(data):
    """Create a factual report without asking a small language model to invent facts."""
    reason, action = _next_action(data)
    lines = [
        "## TechPath learning overview",
        f"- Study sessions recorded: {data['total_sessions']}",
        f"- Study time recorded: {data['total_study_minutes']} minutes",
        f"- Lessons completed: {data['completed_lessons']} of {data['total_lessons']}",
        f"- Challenges completed: {data['completed_challenges']} of {data['total_challenges']}",
        f"- Assignments submitted: {data['assignments_submitted']} of {data['assignments_total']}",
        f"- Overdue assignments: {data['overdue_assignments']}",
        f"- Open goals: {data['open_goals']} of {data['total_goals']}",
        f"- Reviews due: {data['due_reviews']}",
        "",
        "## Study distribution",
    ]
    if data["study_distribution"]:
        for item in data["study_distribution"]:
            lines.append(f"- {item['skill']}: {item['minutes']} minutes across {item['sessions']} sessions ({item['percentage']}%).")
    else:
        lines.append("- No study sessions have been recorded yet.")
    lines.extend(["", "## Recent sessions"])
    if data["recent_sessions"]:
        for item in data["recent_sessions"]:
            lines.append(f"- {item['skill']}: {item['topic']} ({item['minutes']} min, {item['session_date']}).")
    else:
        lines.append("- No recent sessions recorded.")
    lines.extend(["", "## Recommended next action", reason, action,
                  "", "These recommendations reflect recorded activity, not a measurement of mastery."])
    return "\n".join(lines)


def run_agent(user_message):
    """Answer progress-management questions using verified database facts."""
    progress = get_learning_progress()
    return format_progress_report(progress)
