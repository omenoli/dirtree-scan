import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import dirtree


class WalkTests(unittest.TestCase):
    def test_depth_and_ignore(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / '.git').mkdir()
            (root / '.git' / 'config').write_text('x', encoding='utf-8')
            (root / 'src').mkdir()
            (root / 'src' / 'app.py').write_text('print(1)', encoding='utf-8')
            entries = dirtree.walk(root, 2, ('.git',))
            names = [entry.path for entry in entries]
            self.assertIn('src/app.py', names)
            self.assertNotIn('.git/config', names)

    def test_max_size_filters_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'small.txt').write_text('abc', encoding='utf-8')
            (root / 'large.txt').write_text('abcdefghij', encoding='utf-8')
            entries = dirtree.walk(root, 1, (), max_size=5)
            names = [entry.path for entry in entries]
            self.assertEqual(names, ['small.txt'])

    def test_parse_size(self):
        self.assertEqual(dirtree.parse_size('2k'), 2048)
        self.assertEqual(dirtree.parse_size('3m'), 3 * 1024 * 1024)

    def test_render_marks_directories(self):
        entries = [
            dirtree.Entry('src', 1, 0, True),
            dirtree.Entry('src/app.py', 2, 1024, False),
        ]
        text = dirtree.render(entries)
        self.assertIn('src/', text)
        self.assertIn('app.py', text)
        self.assertIn('1.0 KB', text)


if __name__ == '__main__':
    unittest.main()
