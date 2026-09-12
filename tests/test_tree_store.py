import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dirtree import Entry
import tree_store


class StoreTests(unittest.TestCase):
    def test_save_load_and_summarize(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / 'scan.sqlite3'
            entries = [
                Entry('src', 1, 0, True),
                Entry('src/app.py', 2, 1200, False),
                Entry('README.md', 1, 400, False),
            ]
            scan_id = tree_store.save_scan(db_path, Path('/tmp/project'), entries)
            connection = tree_store.connect(db_path)
            self.assertEqual(tree_store.latest_scan(connection), scan_id)
            rows = tree_store.load_entries(connection, scan_id)
            self.assertEqual(len(rows), 3)
            summary = tree_store.summarize(connection, scan_id)
            self.assertEqual(summary['files'], 2)
            self.assertEqual(summary['directories'], 1)
            self.assertEqual(summary['bytes'], 1600)
            connection.close()

    def test_latest_scan_on_empty_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / 'empty.sqlite3'
            connection = tree_store.connect(db_path)
            self.assertIsNone(tree_store.latest_scan(connection))
            connection.close()


if __name__ == '__main__':
    unittest.main()
