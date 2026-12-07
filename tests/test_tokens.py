import unittest

from promptlint import Options, estimate_tokens, lint_text

BODY = "Summarise the incident in three bullets.\n"


class EstimateBoundaryTest(unittest.TestCase):
    def test_exact_four_chars_is_one_token(self):
        self.assertEqual(estimate_tokens("abcd"), 1)

    def test_whitespace_only_is_zero(self):
        self.assertEqual(estimate_tokens("\n \t\n"), 0)

    def test_surrounding_whitespace_ignored(self):
        self.assertEqual(estimate_tokens("  abcd  "), 1)


class BudgetBoundaryTest(unittest.TestCase):
    def test_budget_equal_to_estimate_passes(self):
        text = "# Prompt\n\n" + BODY
        tokens = estimate_tokens(text)
        self.assertEqual(lint_text("prompt.md", text, Options(max_tokens=tokens)), [])

    def test_one_token_over_budget_fails(self):
        text = "# Prompt\n\n" + BODY
        tokens = estimate_tokens(text)
        found = lint_text("prompt.md", text, Options(max_tokens=tokens - 1))
        self.assertEqual([finding.rule for finding in found], ["token-budget"])


if __name__ == "__main__":
    unittest.main()
