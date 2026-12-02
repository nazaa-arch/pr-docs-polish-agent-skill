import tempfile
import unittest
from pathlib import Path

from pr_polish.cli import main as cli_main
from pr_polish.linter import analyze_draft, format_for_slack


class PrPolishTests(unittest.TestCase):
    def test_redacts_secrets_and_marks_unsafe(self) -> None:
        draft = "## Summary\nUses key sk-testsecret1234567890abcdef.\n## Testing\n- pytest"
        report = analyze_draft(draft)
        self.assertFalse(report.safe_to_publish)
        self.assertIn("[REDACTED_SECRET]", report.polished_markdown)
        self.assertEqual(report.stats["critical_count"], 1)

    def test_strips_ai_slop_and_preserves_clean_prose(self) -> None:
        draft = (
            "## Summary\nWe delve into how this seamlessly integrates auth.\n\n"
            "## Testing\n- python -m unittest discover -s tests -v\n"
        )
        report = analyze_draft(draft)
        self.assertTrue(report.safe_to_publish)
        self.assertNotIn("delve into", report.polished_markdown.lower())
        self.assertNotIn("seamlessly", report.polished_markdown.lower())
        self.assertIn("examine", report.polished_markdown.lower())

    def test_flags_missing_sections_and_placeholder_links(self) -> None:
        draft = "Check [the spec](TODO) later."
        report = analyze_draft(draft, mode="pr")
        categories = {f.category for f in report.findings}
        self.assertIn("structure", categories)
        self.assertIn("links", categories)
        self.assertFalse(report.safe_to_publish)

    def test_slack_mrkdwn_conversion(self) -> None:
        md = "## Summary\n- **Fast** check via [GitHub](https://github.com)"
        slack = format_for_slack(md)
        self.assertIn("*Summary*", slack)
        self.assertIn("*Fast*", slack)
        self.assertIn("<https://github.com|GitHub>", slack)
        self.assertIn("• ", slack)

    def test_cli_strict_exit_code(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            draft_path = Path(tmpdir) / "draft.md"
            draft_path.write_text("## Summary\nToken ghp_1234567890abcdefghij12345\n## Testing\nok", encoding="utf-8")
            rc = cli_main(["check", str(draft_path), "--strict"])
            self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
