import unittest
from datetime import date, timedelta

from ai.recommendations import build_learning_recommendation


class RecommendationTests(unittest.TestCase):
    def base(self, **changes):
        data = {
            "active_session": None, "overdue_assignments": 0, "due_reviews": 0,
            "open_goals": 0, "total_challenges": 0, "completed_challenges": 0,
            "total_lessons": 0, "completed_lessons": 0,
            "by_skill": [], "recent": [],
        }
        data.update(changes)
        return data

    def test_active_session_has_highest_priority(self):
        result = build_learning_recommendation(self.base(
            active_session={"topic": "Python loops"}, overdue_assignments=2,
            due_reviews=3))
        self.assertEqual(result["next_step"]["kind"], "active")

    def test_overdue_assignment_precedes_review(self):
        result = build_learning_recommendation(self.base(
            overdue_assignments=1, due_reviews=2))
        self.assertEqual(result["next_step"]["kind"], "deadline")

    def test_due_review_is_recommended(self):
        result = build_learning_recommendation(self.base(due_reviews=2))
        self.assertEqual(result["next_step"]["kind"], "review")

    def test_study_gap_prompts_restart(self):
        old = (date.today() - timedelta(days=4)).isoformat()
        result = build_learning_recommendation(self.base(
            recent=[{"session_date": old}]))
        self.assertEqual(result["next_step"]["kind"], "consistency")

    def test_concentrated_study_time_creates_insight(self):
        result = build_learning_recommendation(self.base(
            by_skill=[{"skill": "Python", "minutes": 100},
                      {"skill": "Networking", "minutes": 10}]))
        self.assertTrue(any("Python" in item and "%" in item
                            for item in result["insights"]))

    def test_open_goal_is_used_when_no_higher_priority(self):
        result = build_learning_recommendation(self.base(open_goals=1))
        self.assertEqual(result["next_step"]["kind"], "goal")


if __name__ == "__main__":
    unittest.main()
