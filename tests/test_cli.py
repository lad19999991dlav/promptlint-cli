import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from promptlint import main

CLEAN = "# Prompt\n\nSummarise the incident in three bullets.\n"
DIRTY = "# Prompt\n\n## Notes\n\n"


def write_prompt(directory, name, text):
    path = Path(directory) / name
    path.write_text(text, encoding="utf-8")
    return str(path)


class ExitCodeTest(unittest.TestCase):
    def test_clean_file_exits_zero(self):
        with TemporaryDirectory() as tmp:
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main([write_prompt(tmp, "prompt.md", CLEAN)]), 0)

    def test_findings_exit_one(self):
        with TemporaryDirectory() as tmp:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(main([write_prompt(tmp, "prompt.md", DIRTY)]), 1)

    def test_missing_file_exits_two(self):
        with TemporaryDirectory() as tmp:
            missing = str(Path(tmp) / "absent.md")
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main([missing]), 2)

    def test_bad_line_limit_exits_two(self):
        with TemporaryDirectory() as tmp:
            path = write_prompt(tmp, "prompt.md", CLEAN)
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main([path, "--max-line", "5"]), 2)


class OutputTest(unittest.TestCase):
    def test_text_output_mentions_rule(self):
        with TemporaryDirectory() as tmp:
            path = write_prompt(tmp, "prompt.md", DIRTY)
            stream = io.StringIO()
            with redirect_stdout(stream), redirect_stderr(io.StringIO()):
                main([path])
            self.assertIn("empty-section", stream.getvalue())

    def test_json_output_parses(self):
        with TemporaryDirectory() as tmp:
            path = write_prompt(tmp, "prompt.md", DIRTY)
            stream = io.StringIO()
            with redirect_stdout(stream), redirect_stderr(io.StringIO()):
                main([path, "--json"])
            payload = json.loads(stream.getvalue())
            self.assertEqual(payload[0]["rule"], "empty-section")

    def test_quiet_keeps_stdout_empty(self):
        with TemporaryDirectory() as tmp:
            path = write_prompt(tmp, "prompt.md", DIRTY)
            stream = io.StringIO()
            with redirect_stdout(stream), redirect_stderr(io.StringIO()):
                main([path, "--quiet"])
            self.assertEqual(stream.getvalue(), "")

    def test_summary_counts_files(self):
        with TemporaryDirectory() as tmp:
            first = write_prompt(tmp, "a.md", CLEAN)
            second = write_prompt(tmp, "b.md", CLEAN)
            errors = io.StringIO()
            with redirect_stdout(io.StringIO()), redirect_stderr(errors):
                code = main([first, second])
            self.assertEqual(code, 0)
            self.assertIn("0 problem(s) in 2 file(s)", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
