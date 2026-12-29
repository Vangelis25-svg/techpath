import sqlite3
import tempfile
import unittest
from pathlib import Path

from ai.progress_tools import get_learning_progress
from ai.agent import format_progress_report


class ProgressToolsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "techpath.db"
        connection = sqlite3.connect(self.db)
        schema = Path(__file__).resolve().parents[1] / "schema.sql"
        connection.executescript(schema.read_text(encoding="utf-8"))
        connection.execute("INSERT INTO skills (name) VALUES ('Python')")
        connection.execute("INSERT INTO learning_sessions (skill_id, topic, minutes) VALUES (1, 'Loops', 25)")
        connection.commit()
        connection.close()

    def tearDown(self):
        self.temp.cleanup()

    def test_progress_uses_database_values(self):
        data = get_learning_progress(self.db)
        self.assertEqual(data["total_sessions"], 1)
        self.assertEqual(data["total_study_minutes"], 25)
        self.assertEqual(data["sessions_by_skill"][0]["skill"], "Python")
        self.assertEqual(data["study_distribution"][0]["percentage"], 100.0)

    def test_report_does_not_claim_mastery(self):
        report = format_progress_report(get_learning_progress(self.db))
        self.assertIn("Study sessions recorded: 1", report)
        self.assertIn("not a measurement of mastery", report)


if __name__ == "__main__":
    unittest.main()
