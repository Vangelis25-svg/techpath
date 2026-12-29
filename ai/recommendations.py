"""Transparent, deterministic recommendations based on recorded TechPath activity."""
from datetime import date


def build_learning_recommendation(progress):
    """Return one next action and evidence-based insights from a progress dictionary.

    This deliberately uses simple rules rather than asking a small language model
    to make decisions from incomplete or unverified data.
    """
    active = progress.get("active_session")
    overdue = int(progress.get("overdue_assignments", 0) or 0)
    due_reviews = int(progress.get("due_reviews", 0) or 0)
    open_goals = int(progress.get("open_goals", 0) or 0)
    pending_challenges = max(
        0, int(progress.get("total_challenges", 0) or 0)
        - int(progress.get("completed_challenges", 0) or 0)
    )
    pending_lessons = max(
        0, int(progress.get("total_lessons", 0) or 0)
        - int(progress.get("completed_lessons", 0) or 0)
    )
    by_skill = progress.get("sessions_by_skill") or progress.get("by_skill") or []
    recent = progress.get("recent_sessions") or progress.get("recent") or []
    insights = []

    if active:
        topic = active.get("topic", "your current topic")
        step = {"title": "Return to your active study session",
                "reason": "You already have a study session in progress: {}.".format(topic),
                "action": "Resume or finish the session", "kind": "active"}
    elif overdue:
        step = {"title": "Address an overdue assignment",
                "reason": "There {} {} overdue assignment(s). Clear the oldest one first.".format(
                    "is" if overdue == 1 else "are", overdue),
                "action": "Open Academics", "kind": "deadline"}
    elif due_reviews:
        step = {"title": "Complete a scheduled review",
                "reason": "{} review(s) are due. A short retrieval practice session can reinforce earlier learning.".format(due_reviews),
                "action": "Open Revision", "kind": "review"}
    else:
        # A gap in recorded activity is a useful, non-judgmental prompt.
        last_date = None
        for item in recent:
            try:
                candidate = date.fromisoformat(str(item.get("session_date", ""))[:10])
                if last_date is None or candidate > last_date:
                    last_date = candidate
            except (TypeError, ValueError):
                continue
        if last_date is not None and (date.today() - last_date).days >= 3:
            gap = (date.today() - last_date).days
            step = {"title": "Restart your learning rhythm",
                    "reason": "Your latest recorded study session was {} days ago. Start with a manageable 20-minute session.".format(gap),
                    "action": "Open the session timer", "kind": "consistency"}
        else:
            step = None

    # Flag concentration only when there is enough recorded time to be meaningful.
    positive = [item for item in by_skill if int(item.get("minutes", 0) or 0) > 0]
    total_minutes = sum(int(item.get("minutes", 0) or 0) for item in positive)
    if len(by_skill) > 1 and total_minutes >= 60 and positive:
        leading = max(positive, key=lambda item: int(item.get("minutes", 0) or 0))
        share = int(leading.get("minutes", 0) or 0) * 100.0 / total_minutes
        unpractised = [item for item in by_skill if int(item.get("minutes", 0) or 0) == 0]
        if share >= 75:
            insights.append("{} accounts for {:.0f}% of your recorded study time. Consider giving another skill a short session too.".format(
                leading.get("skill", "Your most-studied skill"), share))
        if unpractised:
            insights.append("You have not yet recorded study time for: {}.".format(
                ", ".join(item.get("skill", "a skill") for item in unpractised[:3])))

    if step is None:
        if open_goals:
            step = {"title": "Make progress on a learning goal",
                    "reason": "You have {} open learning goal(s). Choose one small, measurable action.".format(open_goals),
                    "action": "Review your goals", "kind": "goal"}
        elif pending_challenges:
            step = {"title": "Attempt a learning challenge",
                    "reason": "{} challenge(s) remain incomplete. Attempt one to apply what you have learned.".format(pending_challenges),
                    "action": "Open Challenges", "kind": "challenge"}
        elif pending_lessons:
            step = {"title": "Continue a learning lesson",
                    "reason": "{} lesson(s) remain incomplete. Continue one before adding another topic.".format(pending_lessons),
                    "action": "Open Learn", "kind": "lesson"}
        else:
            step = {"title": "Start a focused study session",
                    "reason": "No urgent pending item was identified from your recorded activity.",
                    "action": "Open the session timer", "kind": "study"}

    if not recent:
        insights.append("There is not enough session history yet to identify a study rhythm.")
    return {"next_step": step, "insights": insights}
