import unittest

from promptlint import Options, estimate_tokens, lint_text

CLEAN = "# Prompt\n\nSummarise the incident in three bullets.\n"


class EstimateTokensTest(unittest.TestCase):
    def test_blank_text_is_zero(self):
        self.assertEqual(estimate_tokens("  \n\t\n"), 0)

    def test_rounds_up(self):
        self.assertEqual(estimate_tokens("abcd"), 1)
        self.assertEqual(estimate_tokens("abcde"), 2)


class CleanDocumentTest(unittest.TestCase):
    def test_clean_prompt_has_no_findings(self):
        self.assertEqual(lint_text("prompt.md", CLEAN, Options()), [])

    def test_empty_document_has_no_findings(self):
        self.assertEqual(lint_text("prompt.md", "", Options()), [])


class EmptySectionTest(unittest.TestCase):
    def test_heading_without_body(self):
        text = "# Prompt\n\n## Notes\n\n## Rules\n\nStay short.\n"
        found = lint_text("prompt.md", text, Options())
        self.assertEqual([finding.rule for finding in found], ["empty-section"])
        self.assertEqual(found[0].line, 3)

    def test_trailing_heading(self):
        text = "# Prompt\n\nBody.\n\n## Tail\n"
        found = lint_text("prompt.md", text, Options())
        self.assertEqual([finding.rule for finding in found], ["empty-section"])
        self.assertEqual(found[0].line, 5)

    def test_parent_with_only_children_is_allowed(self):
        text = "# Prompt\n\n## Notes\n\nWrite one line.\n"
        self.assertEqual(lint_text("prompt.md", text, Options()), [])


class DuplicateHeadingTest(unittest.TestCase):
    def test_case_and_space_insensitive(self):
        text = "# Prompt\n\n## Rules\n\nBe brief.\n\n##   rules\n\nBe kind.\n"
        found = [f for f in lint_text("prompt.md", text, Options()) if f.rule == "duplicate-heading"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].line, 7)

    def test_message_points_at_first_use(self):
        text = "## Rules\n\nA.\n\n## Rules\n\nB.\n"
        found = [f for f in lint_text("prompt.md", text, Options()) if f.rule == "duplicate-heading"]
        self.assertIn("line 1", found[0].message)


class LineAndBudgetTest(unittest.TestCase):
    def test_long_line(self):
        text = "# Prompt\n\n" + "x" * 80 + "\n"
        found = lint_text("prompt.md", text, Options(max_line=60))
        self.assertEqual([finding.rule for finding in found], ["long-line"])
        self.assertEqual(found[0].line, 3)

    def test_line_at_limit_is_allowed(self):
        text = "# Prompt\n\n" + "x" * 60 + "\n"
        self.assertEqual(lint_text("prompt.md", text, Options(max_line=60)), [])

    def test_token_budget(self):
        text = "# Prompt\n\n" + ("word " * 100).strip() + "\n"
        found = lint_text("prompt.md", text, Options(max_tokens=40, max_line=1000))
        self.assertEqual([finding.rule for finding in found], ["token-budget"])
        self.assertEqual(found[0].line, 1)


class FenceTest(unittest.TestCase):
    def test_headings_inside_fence_ignored(self):
        text = "# Prompt\n\n```\n## not a heading\n```\n"
        self.assertEqual(lint_text("prompt.md", text, Options()), [])

    def test_long_lines_inside_fence_ignored(self):
        text = "# Prompt\n\n```\n" + "y" * 120 + "\n```\n"
        self.assertEqual(lint_text("prompt.md", text, Options(max_line=60)), [])


class ValidationTest(unittest.TestCase):
    def test_zero_budget_rejected(self):
        with self.assertRaises(ValueError):
            lint_text("prompt.md", CLEAN, Options(max_tokens=0))

    def test_tiny_line_limit_rejected(self):
        with self.assertRaises(ValueError):
            lint_text("prompt.md", CLEAN, Options(max_line=10))


if __name__ == "__main__":
    unittest.main()
