import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from linecount.cli import main
from linecount.counter import FileCounts, count_file, count_path, normalize_extensions, totals
from linecount.store import connect, list_runs, load_run, save_run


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


class CliTest(unittest.TestCase):
    def test_json_report_skips_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.py").write_text("x = 1\n", encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main([str(root), "--ext", "py", "--json", "--no-save"])
        self.assertEqual(code, 0)
        payload = json.loads(output.getvalue())
        self.assertEqual(payload["totals"]["code"], 1)
        self.assertIsNone(payload["run_id"])


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.conn = connect(":memory:")
        self.counts = [FileCounts("a.py", 4, 1, 2), FileCounts("b.py", 2, 0, 1)]

    def tearDown(self):
        self.conn.close()

    def test_save_and_load_run(self):
        run_id = save_run(self.conn, "src", (".py",), self.counts)
        loaded = load_run(self.conn, run_id)
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded["code"], 6)
        self.assertEqual(loaded["comment"], 1)
        self.assertEqual(loaded["blank"], 3)
        self.assertEqual(len(loaded["files"]), 2)

    def test_list_runs_returns_newest_first(self):
        first = save_run(self.conn, "one", (".py",), self.counts)
        second = save_run(self.conn, "two", (".py",), self.counts)
        runs = list_runs(self.conn)
        self.assertEqual([item["id"] for item in runs], [second, first])

    def test_missing_run_is_none(self):
        self.assertIsNone(load_run(self.conn, 999))

    def test_empty_run_has_zero_totals(self):
        run_id = save_run(self.conn, "empty", (".py",), [])
        loaded = load_run(self.conn, run_id)
        self.assertIsNotNone(loaded)
        self.assertEqual((loaded["code"], loaded["comment"], loaded["blank"]), (0, 0, 0))
        self.assertEqual(loaded["files"], [])


if __name__ == "__main__":
    unittest.main()
