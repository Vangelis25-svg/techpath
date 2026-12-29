import unittest
from datetime import date, timedelta
from ai.adaptive_plan import build_adaptive_plan


class AdaptivePlanTests(unittest.TestCase):
    def test_uses_requested_weekly_target(self):
        result = build_adaptive_plan([], [], [], [], [], 4, 35)
        self.assertEqual(result['weekly_target_minutes'], 140)
        self.assertEqual(len(result['plan']), 4)

    def test_deadline_is_prioritised(self):
        result = build_adaptive_plan([], [], [], [{'title': 'Networks paper', 'course_name': 'ICT', 'due_date': '2027-01-02'}], [], 2, 30)
        self.assertEqual(result['plan'][0]['kind'], 'assignment')

    def test_lowest_recently_studied_skill_is_suggested_first(self):
        sessions = [{'skill': 'Python', 'minutes': 90, 'session_date': date.today().isoformat()},
                    {'skill': 'Networking', 'minutes': 10, 'session_date': date.today().isoformat()}]
        result = build_adaptive_plan([{'name': 'Python'}, {'name': 'Networking'}], sessions, [], [], [], 2, 35)
        self.assertEqual(result['plan'][0]['title'], 'Study Networking')

    def test_invalid_session_preferences_are_bounded(self):
        result = build_adaptive_plan([], [], [], [], [], 99, 1)
        self.assertEqual(result['sessions_per_week'], 7)
        self.assertEqual(result['session_minutes'], 10)

    def test_goals_and_reviews_are_included(self):
        result = build_adaptive_plan([], [], [{'title': 'Learn SQL'}], [], [{'topic': 'Subnetting'}], 2, 35)
        self.assertEqual(result['plan'][0]['kind'], 'review')
        self.assertEqual(result['plan'][1]['kind'], 'goal')


if __name__ == '__main__':
    unittest.main()
