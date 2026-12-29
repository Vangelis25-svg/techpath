"""Evidence-based learning analytics for TechPath."""
from datetime import date, timedelta
from collections import defaultdict


def build_analytics(sessions, goals_total=0, goals_done=0, assignments_total=0, assignments_submitted=0, today=None):
    today = today or date.today()
    if isinstance(today, str):
        today = date.fromisoformat(today)
    rows = []
    for item in sessions or []:
        try:
            day = date.fromisoformat(str(item.get('session_date', ''))[:10])
            minutes = int(item.get('minutes') or 0)
        except (TypeError, ValueError):
            continue
        if minutes <= 0 or day > today:
            continue
        rows.append({'date': day, 'minutes': minutes, 'skill': item.get('skill') or 'Unspecified'})
    total = sum(x['minutes'] for x in rows)
    last7 = [x for x in rows if 0 <= (today-x['date']).days < 7]
    prev7 = [x for x in rows if 7 <= (today-x['date']).days < 14]
    last30 = [x for x in rows if 0 <= (today-x['date']).days < 30]
    skill_map = defaultdict(lambda: {'skill': '', 'minutes': 0, 'sessions': 0})
    for x in rows:
        s = skill_map[x['skill']]; s['skill'] = x['skill']; s['minutes'] += x['minutes']; s['sessions'] += 1
    skills = sorted(skill_map.values(), key=lambda x: (-x['minutes'], x['skill']))
    weekly = sum(x['minutes'] for x in last7); previous = sum(x['minutes'] for x in prev7)
    change = round((weekly-previous)*100.0/previous) if previous else None
    days = len(set(x['date'] for x in last7))
    daily_activity = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        daily_activity.append({'label': day.strftime('%a'), 'date': day.isoformat(),
                               'minutes': sum(x['minutes'] for x in last7 if x['date'] == day)})
    insights = []
    if not rows:
        insights.append('Record a study session to begin building your analytics.')
    else:
        if skills: insights.append('Most study time went to {}.'.format(skills[0]['skill']))
        if days < 3: insights.append('You studied on {} of the last 7 days. Consider setting a realistic rhythm.'.format(days))
        if change is not None: insights.append('Study time is {}{} compared with the previous 7 days.'.format(abs(change), '% higher' if change >= 0 else '% lower'))
        if len(skills) > 1 and skills[0]['minutes'] > sum(s['minutes'] for s in skills[1:])*2:
            insights.append('Your study time is concentrated in one skill. Review whether that matches your priorities.')
    return {'total_sessions': len(rows), 'total_minutes': total, 'active_days_7': days,
      'average_minutes': round(total/len(rows), 1) if rows else 0,
      'weekly_minutes': weekly, 'previous_week_minutes': previous, 'weekly_change': change,
      'monthly_minutes': sum(x['minutes'] for x in last30), 'skills': skills,
      'daily_activity': daily_activity,
      'goals_total': goals_total or 0, 'goals_done': goals_done or 0,
      'assignments_total': assignments_total or 0, 'assignments_submitted': assignments_submitted or 0,
      'insights': insights}
