"""Conservative, database-grounded TechPath progress agent."""
from ai.progress_tools import get_learning_progress
from ai.recommendations import build_learning_recommendation


def _next_action(data):
    recommendation = build_learning_recommendation(data)["next_step"]
    return recommendation["reason"], recommendation["action"]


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
