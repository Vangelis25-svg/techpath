"""Deterministic weekly study planning from TechPath's recorded data."""
from datetime import date


def build_adaptive_plan(skills, sessions, goals, assignments, reviews, sessions_per_week=4, session_minutes=35, today=None):
    today = today or date.today()
    if isinstance(today, str):
        today = date.fromisoformat(today)
    sessions_per_week = max(1, min(7, int(sessions_per_week)))
    session_minutes = max(10, min(180, int(session_minutes)))

    recent = {}
    for row in sessions or []:
        try:
            day = date.fromisoformat(str(row.get('session_date', ''))[:10])
            if (today - day).days <= 30 and (today - day).days >= 0:
                name = row.get('skill') or 'General study'
                recent[name] = recent.get(name, 0) + int(row.get('minutes', 0) or 0)
        except (ValueError, TypeError):
            continue

    skill_names = [s.get('name') for s in skills if s.get('name')]
    skill_names.sort(key=lambda name: (recent.get(name, 0), name.lower()))
    tasks = []
    for item in assignments or []:
        tasks.append({'priority': 0, 'title': 'Assignment: ' + item['title'],
                      'detail': '{} | due {}'.format(item.get('course_name') or 'Course', item.get('due_date') or 'date not set'),
                      'kind': 'assignment', 'url': '/academics'})
    for item in reviews or []:
        tasks.append({'priority': 1, 'title': 'Review: ' + item['topic'],
                      'detail': 'A scheduled review is due.', 'kind': 'review', 'url': '/revise'})
    for item in goals or []:
        tasks.append({'priority': 2, 'title': 'Goal: ' + item['title'],
                      'detail': item.get('notes') or 'Make a small measurable step toward this goal.',
                      'kind': 'goal', 'url': '/goals'})
    for name in skill_names:
        tasks.append({'priority': 3, 'title': 'Study ' + name,
                      'detail': 'Build balanced practice. Recorded study time in the last 30 days: {} min.'.format(recent.get(name, 0)),
                      'kind': 'skill', 'url': '/timer'})
    if not tasks:
        tasks.append({'priority': 4, 'title': 'Choose a topic and start learning',
                      'detail': 'TechPath needs a few recorded sessions and goals to personalise future plans.',
                      'kind': 'starter', 'url': '/timer'})

    # Interleave tasks so a deadline does not consume every planned slot.
    tasks.sort(key=lambda x: (x['priority'], x['title'].lower()))
    plan = []
    used = set()
    for index in range(sessions_per_week):
        task = None
        for candidate in tasks:
            key = (candidate['kind'], candidate['title'])
            if key not in used:
                task = candidate
                used.add(key)
                break
        if task is None:
            task = {'title': 'Consolidate this week’s learning', 'detail': 'Practise, revise, or complete a small challenge.', 'kind': 'practice', 'url': '/challenges'}
        plan.append({'slot': index + 1, 'minutes': session_minutes, **task})

    total = sessions_per_week * session_minutes
    return {'sessions_per_week': sessions_per_week, 'session_minutes': session_minutes,
            'weekly_target_minutes': total, 'plan': plan,
            'evidence_note': 'Plan priorities use your open assignments, due reviews, goals, and recorded skill activity. It is a flexible sequence, not a fixed timetable.'}
