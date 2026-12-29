"""Evidence-based learning profile and trend analysis for TechPath."""
from datetime import date, timedelta


def build_learning_profile(sessions, today=None):
    """Summarise recorded study behaviour without inferring mastery or ability.

    sessions: iterable of mappings with skill, topic, minutes, session_date.
    """
    today = today or date.today()
    if isinstance(today, str):
        today = date.fromisoformat(today)
    valid = []
    for item in sessions or []:
        try:
            studied = date.fromisoformat(str(item.get("session_date", ""))[:10])
            minutes = int(item.get("minutes", 0) or 0)
        except (TypeError, ValueError):
            continue
        if minutes <= 0 or studied > today:
            continue
        valid.append({
            "skill": item.get("skill") or "Unspecified skill",
            "topic": item.get("topic") or "",
            "minutes": minutes,
            "session_date": studied
        })

    total_sessions = len(valid)
    total_minutes = sum(row["minutes"] for row in valid)
    active_days = len(set(row["session_date"] for row in valid))
    average = round(float(total_minutes) / total_sessions, 1) if total_sessions else 0

    last_7 = [r for r in valid if (today - r["session_date"]).days < 7]
    previous_7 = [r for r in valid if 7 <= (today - r["session_date"]).days < 14]
    last_30 = [r for r in valid if (today - r["session_date"]).days < 30]
    previous_30 = [r for r in valid if 30 <= (today - r["session_date"]).days < 60]

    skill_totals = {}
    for row in valid:
        item = skill_totals.setdefault(row["skill"], {"skill": row["skill"], "sessions": 0, "minutes": 0})
        item["sessions"] += 1
        item["minutes"] += row["minutes"]
    skills = sorted(skill_totals.values(), key=lambda x: (-x["minutes"], x["skill"]))
    leading_skill = skills[0]["skill"] if skills else None

    recent_days = sorted(set(r["session_date"] for r in valid if (today - r["session_date"]).days < 7))
    weekly_minutes = sum(r["minutes"] for r in last_7)
    previous_week_minutes = sum(r["minutes"] for r in previous_7)
    monthly_minutes = sum(r["minutes"] for r in last_30)
    previous_month_minutes = sum(r["minutes"] for r in previous_30)

    if not valid:
        activity_label = "Not enough recorded activity"
    elif active_days >= 4 and (today - max(r["session_date"] for r in valid)).days <= 2:
        activity_label = "Recently active"
    elif (today - max(r["session_date"] for r in valid)).days >= 7:
        activity_label = "Study activity has paused"
    else:
        activity_label = "Building a study rhythm"

    if len(valid) < 5:
        confidence = "Early snapshot"
    elif len(valid) < 15:
        confidence = "Developing picture"
    else:
        confidence = "Based on a broader activity history"

    return {
        "total_sessions": total_sessions,
        "total_minutes": total_minutes,
        "active_days_all_time": active_days,
        "average_session_minutes": average,
        "sessions_last_7_days": len(last_7),
        "minutes_last_7_days": weekly_minutes,
        "minutes_previous_7_days": previous_week_minutes,
        "sessions_last_30_days": len(last_30),
        "minutes_last_30_days": monthly_minutes,
        "minutes_previous_30_days": previous_month_minutes,
        "active_days_last_7_days": len(recent_days),
        "leading_skill": leading_skill,
        "skills": skills,
        "activity_label": activity_label,
        "confidence": confidence,
        "insights": _make_insights(valid, skills, weekly_minutes, previous_week_minutes,
                                   monthly_minutes, previous_month_minutes, today)
    }


def _make_insights(valid, skills, weekly, previous_week, monthly, previous_month, today):
    insights = []
    if not valid:
        return ["Record a study session to start building your learning profile."]
    if skills:
        insights.append("Your most-studied skill by recorded time is {}.".format(skills[0]["skill"]))
    if len(valid) >= 3:
        average = sum(r["minutes"] for r in valid) / float(len(valid))
        insights.append("Your average recorded study session is {:.0f} minutes.".format(average))
    if weekly == 0:
        insights.append("No study sessions are recorded in the last 7 days.")
    elif previous_week > 0:
        change = (weekly - previous_week) * 100.0 / previous_week
        if change >= 20:
            insights.append("Recorded study time this week is {:.0f}% higher than the previous 7 days.".format(change))
        elif change <= -20:
            insights.append("Recorded study time this week is {:.0f}% lower than the previous 7 days.".format(abs(change)))
        else:
            insights.append("Recorded study time is broadly similar across the last two 7-day periods.")
    if monthly == 0 and previous_month > 0:
        insights.append("There is no recorded study time in the last 30 days, compared with activity in the preceding 30 days.")
    return insights
