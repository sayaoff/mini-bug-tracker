import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bug_storage import BugStorage

VALID_BUG = {
    "title": "Не работает кнопка входа",
    "description": "При нажатии кнопки ничего не происходит",
    "steps": "1. Открыть страницу входа\n2. Нажать «Войти»",
    "expected_result": "Открывается личный кабинет",
    "actual_result": "Ничего не происходит",
    "severity": "High",
}


class BugStorageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.storage = BugStorage(str(Path(self.directory.name) / "bugs.json"))

    def tearDown(self) -> None:
        self.directory.cleanup()

    def test_create_bug(self):
        bug = self.storage.create(VALID_BUG)

        self.assertEqual(bug["id"], 1)
        self.assertEqual(bug["title"], "Не работает кнопка входа")
        self.assertEqual(bug["severity"], "High")
        self.assertEqual(bug["status"], "Open")
        self.assertIn("created_at", bug)

    def test_ids_increase(self):
        first = self.storage.create(VALID_BUG)
        second = self.storage.create(VALID_BUG)

        self.assertEqual(second["id"], first["id"] + 1)

    def test_empty_title_raises_error(self):
        with self.assertRaises(ValueError):
            self.storage.create({"title": "   "})

    def test_unknown_severity_raises_error(self):
        with self.assertRaises(ValueError):
            self.storage.create({"title": "Баг", "severity": "Ultra"})

    def test_update_status(self):
        bug = self.storage.create(VALID_BUG)
        updated = self.storage.update(bug["id"], {"status": "Fixed"})

        self.assertEqual(updated["status"], "Fixed")

    def test_update_unknown_status_raises_error(self):
        bug = self.storage.create(VALID_BUG)

        with self.assertRaises(ValueError):
            self.storage.update(bug["id"], {"status": "Almost fixed"})

    def test_update_missing_bug_raises_error(self):
        with self.assertRaises(KeyError):
            self.storage.update(999, {"status": "Closed"})

    def test_delete_bug(self):
        bug = self.storage.create(VALID_BUG)
        self.storage.delete(bug["id"])

        self.assertEqual(self.storage.get_all(), [])

    def test_delete_missing_bug_raises_error(self):
        with self.assertRaises(KeyError):
            self.storage.delete(42)

    def test_data_is_saved_to_file(self):
        self.storage.create(VALID_BUG)
        reloaded = BugStorage(str(self.storage.path))

        self.assertEqual(len(reloaded.get_all()), 1)

    def test_count_by_status(self):
        first = self.storage.create(VALID_BUG)
        self.storage.create(VALID_BUG)
        self.storage.update(first["id"], {"status": "Closed"})

        stats = self.storage.count_by_status()

        self.assertEqual(stats["Open"], 1)
        self.assertEqual(stats["Closed"], 1)

    def test_newest_bug_is_first(self):
        self.storage.create(VALID_BUG)
        second = self.storage.create(VALID_BUG)

        self.assertEqual(self.storage.get_all()[0]["id"], second["id"])


if __name__ == "__main__":
    unittest.main()
