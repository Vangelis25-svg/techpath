import unittest
from datetime import date, timedelta
from ai.learning_intelligence import build_learning_profile


class LearningProfileTests(unittest.TestCase):
    def test_empty_history_is_cautious(self):
        profile = build_learning_profile([], today=date(2026, 12, 29))
        self.assertEqual(profile["total_sessions"], 0)
        self.assertEqual(profile["activity_label"], "Not enough recorded activity")
        self.assertIn("Early snapshot", profile["confidence"])

    def test_average_session_duration_uses_recorded_minutes(self):
        rows = [
            {"skill": "Python", "topic": "loops", "minutes": 20, "session_date": "2026-12-28"},
            {"skill": "Python", "topic": "functions", "minutes": 40, "session_date": "2026-12-29"},
        ]
        profile = build_learning_profile(rows, today=date(2026, 12, 29))
        self.assertEqual(profile["average_session_minutes"], 30.0)
        self.assertEqual(profile["total_minutes"], 60)

    def test_weekly_activity_is_counted_in_last_seven_days(self):
        rows = [
            {"skill": "Python", "minutes": 25, "session_date": "2026-12-29"},
            {"skill": "Networking", "minutes": 30, "session_date": "2026-12-23"},
            {"skill": "Python", "minutes": 45, "session_date": "2026-12-20"},
        ]
        profile = build_learning_profile(rows, today=date(2026, 12, 29))
        self.assertEqual(profile["sessions_last_7_days"], 2)
        self.assertEqual(profile["minutes_last_7_days"], 55)

    def test_future_and_invalid_records_are_ignored(self):
        rows = [
            {"skill": "Python", "minutes": 30, "session_date": "2026-12-30"},
            {"skill": "Python", "minutes": 20, "session_date": "not-a-date"},
            {"skill": "Python", "minutes": 0, "session_date": "2026-12-29"},
        ]
        profile = build_learning_profile(rows, today=date(2026, 12, 29))
        self.assertEqual(profile["total_sessions"], 0)

    def test_leading_skill_is_based_on_minutes(self):
        rows = [
            {"skill": "Python", "minutes": 30, "session_date": "2026-12-28"},
            {"skill": "Networking", "minutes": 60, "session_date": "2026-12-27"},
        ]
        profile = build_learning_profile(rows, today=date(2026, 12, 29))
        self.assertEqual(profile["leading_skill"], "Networking")

    def test_activity_profile_does_not_claim_mastery(self):
        rows = [{"skill": "Python", "minutes": 40, "session_date": "2026-12-29"}]
        profile = build_learning_profile(rows, today=date(2026, 12, 29))
        combined = " ".join(profile["insights"]).lower()
        self.assertNotIn("mastered", combined)
        self.assertNotIn("expert", combined)
        self.assertIn("recorded", combined)


if __name__ == "__main__":
    unittest.main()
