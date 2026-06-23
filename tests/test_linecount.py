import tempfile
import unittest
from pathlib import Path

from linecount.counter import count_file, count_path, normalize_extensions, totals


class NormalizeExtensionsTest(unittest.TestCase):
    def test_adds_dots_and_deduplicates(self):
        self.assertEqual(normalize_extensions(["py,sh", ".py", "PY"]), (".py", ".sh"))

    def test_skips_empty_items(self):
        self.assertEqual(normalize_extensions(["", " py "]), (".py",))


class CountFileTest(unittest.TestCase):
    def test_counts_python_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.py"
            path.write_text("# comment\n\nx = 1\nprint(x)  # inline\n", encoding="utf-8")
            counts = count_file(path)
        self.assertEqual((counts.code, counts.comment, counts.blank), (2, 1, 1))


class CountPathTest(unittest.TestCase):
    def test_filters_by_extension(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.py").write_text("x = 1\n", encoding="utf-8")
            (root / "b.sh").write_text("echo hi\n", encoding="utf-8")
            (root / "c.txt").write_text("ignored\n", encoding="utf-8")
            counts = count_path(root, (".py",))
        self.assertEqual([item.path for item in counts], [str(root / "a.py")])
        self.assertEqual(totals(counts)["total"], 1)


if __name__ == "__main__":
    unittest.main()
