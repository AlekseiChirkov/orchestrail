"""Regression cases for CI and public document checks."""
import sys
from pathlib import Path
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))


class Public(unittest.TestCase):
    def setUp(self):
        self.assertTrue((ROOT / "scripts/release_public.py").is_file(), "Missing document checks")
        import release_public
        self.reader = release_public

    def test_workflow_mutations(self):
        source = (ROOT / ".github/workflows/offline-checks.yml").read_text()
        for old, new in (("main", "feature"), ("!=", "=="), ("--check", "--write")):
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.reader.workflow(source.replace(old, new))

    def test_feature_mutations(self):
        text = (ROOT / "docs/OPTIONAL-FEATURES.md").read_text()
        for old, new in (("Disable", "Skip"), ("resume", "restart"), ("| delivered |", "| planned |"),
                         ("Prompt logging records approximate steps", ""),
                         ("Prompt logging records approximate steps", "not applicable")):
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.reader.features(text.replace(old, new))

    def test_active_owner_with_implementation_requires_partial(self):
        text = (ROOT / "docs/OPTIONAL-FEATURES.md").read_text()
        archived = next((ROOT / ".ai/specs/completed").glob("021-*.md"))
        active = archived.parent.parent / archived.name
        fixture = text.replace(str(archived.relative_to(ROOT)), str(active.relative_to(ROOT)))
        fixture = fixture.replace("| Generated references | delivered |", "| Generated references | partial |")
        present = self.reader.present
        with patch.object(self.reader, "present", lambda path: path == active or present(path)):
            self.reader.features(fixture)
            for wrong in ("planned", "delivered"):
                with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                    self.reader.features(fixture.replace("| partial |", f"| {wrong} |"))

    def test_labels(self):
        self.reader.costs("```shell\n$5\n```\n`$5`\n`measured` $5")
        for line in ("$5", "12 USD", "`cost` $ 4"):
            with self.assertRaises(ValueError):
                self.reader.costs(line)

    def test_translation_identity(self):
        for path in (ROOT / "docs/analysis").glob("*.ru.md"):
            text = path.read_text()
            for old in (str(path.relative_to(ROOT)), "(blob "):
                with self.assertRaises(ValueError):
                    self.reader.translation(path, text.replace(old, "other"))


if __name__ == "__main__":
    unittest.main()
