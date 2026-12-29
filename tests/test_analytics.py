import unittest
from datetime import date
from ai.analytics import build_analytics

class AnalyticsTests(unittest.TestCase):
    def test_aggregates_sessions_and_skills(self):
        result = build_analytics([
            {'skill':'Python','minutes':30,'session_date':'2026-12-29'},
            {'skill':'Networking','minutes':20,'session_date':'2026-12-28'}], today=date(2026,12,29))
        self.assertEqual(result['total_minutes'], 50)
        self.assertEqual(result['total_sessions'], 2)
        self.assertEqual(result['active_days_7'], 2)
        self.assertEqual(result['skills'][0]['skill'], 'Python')

    def test_ignores_invalid_future_and_zero_sessions(self):
        result = build_analytics([
            {'skill':'Python','minutes':0,'session_date':'2026-12-29'},
            {'skill':'Python','minutes':25,'session_date':'2027-01-01'},
            {'skill':'Python','minutes':15,'session_date':'bad'}], today=date(2026,12,29))
        self.assertEqual(result['total_sessions'], 0)
        self.assertEqual(result['total_minutes'], 0)

    def test_week_comparison_and_completion_counts(self):
        result = build_analytics([
            {'skill':'Python','minutes':60,'session_date':'2026-12-29'},
            {'skill':'Python','minutes':30,'session_date':'2026-12-20'}],
            goals_total=4, goals_done=2, assignments_total=3, assignments_submitted=1,
            today=date(2026,12,29))
        self.assertEqual(result['weekly_change'], 100)
        self.assertEqual(result['goals_done'], 2)
        self.assertEqual(result['assignments_submitted'], 1)

if __name__ == '__main__': unittest.main()
