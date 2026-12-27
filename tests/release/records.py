"""Synthetic records for pending and approved candidates, without publishing a tag."""
import json
from pathlib import Path
import sys
import unittest
import zipfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from checks import Repository

DAY = "2026-10-01"
HOLDER = "Copyright 2026 Synthetic Fixture Foundation"
REPORT = f"docs/audits/{DAY}-release-candidate-1.0.0.md"
MEASURE = f"docs/audits/{DAY}-onboarding-measurement.md"


def apache_body():
    paths = [Path("/usr/share/common-licenses/Apache-2.0")]
    for root in (sys.prefix, sys.base_prefix):
        paths.extend(Path(root).glob("lib/python*/site-packages/pip/_vendor/packaging/LICENSE.APACHE"))
        paths.extend(Path(root).glob("lib/python*/site-packages/pip/_vendor/distro/LICENSE"))
    marker = "END OF TERMS AND CONDITIONS"
    for path in paths:
        if path.is_file():
            return path.read_text().split(marker)[0] + marker
    for wheel in Path(sys.base_prefix).glob("lib/python*/ensurepip/_bundled/pip-*.whl"):
        with zipfile.ZipFile(wheel) as archive:
            for name in archive.namelist():
                if name.endswith(("/packaging/LICENSE.APACHE", "/distro/LICENSE")):
                    return archive.read(name).decode().split(marker)[0] + marker
    raise AssertionError("Need Apache-2.0 from system common licenses or pip's bundled licenses")


def report(candidate, approved=True):
    rows = [f"Candidate commit: {candidate}", "Intended version: 1.0.0", f"Recorded on: {DAY}",
            "| Item | Status | Evidence |", "|---|---|---|"]
    blockers = []
    for number in range(1, 17):
        evidence = "synthetic result"
        status = "pass"
        if number == 16 or not approved and number in (10, 14, 15):
            status = "owner-decision-pending"
            if number != 16:
                blockers.append(f"RC-{number}")
        elif number in (14, 15):
            decision = dict(decision_ref="example", date=DAY, version="1.0.0")
            if number == 14:
                decision.update(holder_line=HOLDER)
            evidence = json.dumps(decision, sort_keys=True)
        rows.append(f"| RC-{number:02} | {status} | {evidence} |")
    rows += ["Verdict: " + ("not ready" if blockers else "ready"),
             "Blocking items: " + (", ".join(blockers) or "none")]
    return "\n".join(rows) + "\n"


def measurement(candidate):
    from release_records import FIELDS
    cells = [candidate, DAY, "Linux", "Bash", "3.12", "2.45", "Example 1", "fresh HOME, XDG, fresh clone",
             "1", "2", "3", "4", "10", "none", "met"]
    return "| Field | Value |\n|---|---|\n" + "".join(
        f"| {name} | {value} |\n" for name, value in zip(FIELDS, cells, strict=True))

class Records(Repository):
    def setUp(self):
        super().setUp()
        self.assertTrue((Path(sys.path[0]) / "release_records.py").exists(), "Release record reader missing")
        import release_records
        self.reader = release_records

    def verify(self):
        self.reader.verify(self.root)

    def approved(self):
        self.put("VERSION", "1.0.0\n")
        self.put("LICENSE", apache_body() + "\n" + HOLDER + "\n")
        candidate = self.commit("VERSION", "LICENSE")
        self.put(REPORT, report(candidate))
        self.put(MEASURE, measurement(candidate))
        self.commit(REPORT, MEASURE)
        self.verify()
        return candidate

    def test_approval_and_history(self):
        first = self.approved()
        self.put("VERSION", "1.0.1\n")
        second = self.commit("VERSION")
        self.verify()
        other = MEASURE[:-3] + "-" + second + ".md"
        self.put(other, measurement(second))
        self.put(REPORT[:-3] + "-" + second + ".md", report(second, False))
        self.commit(other, REPORT[:-3] + "-" + second + ".md")
        self.verify()
        self.put(other, measurement(first))
        self.commit(other)
        with self.assertRaises(ValueError):
            self.verify()

    def test_report_cannot_be_reassigned(self):
        self.put("VERSION", "0.9.0")
        first = self.commit("VERSION")
        self.put("docs/audits/notes.md", "later candidate")
        second = self.commit("docs/audits/notes.md")
        self.put(REPORT, report(first, False))
        self.put(MEASURE, measurement(first))
        added = self.commit(REPORT, MEASURE)
        self.verify()
        for replacement in (added, second):
            self.put(REPORT, report(replacement, False))
            self.put(MEASURE, measurement(replacement))
            self.commit(REPORT, MEASURE)
            with self.subTest(replacement=replacement), self.assertRaises(ValueError):
                self.verify()

    def test_invalid_decisions(self):
        candidate = self.approved()
        original = report(candidate)
        for old, bad in ((HOLDER, "different"), ('"1.0.0"', '"2.0.0"'), ('"example"', '""'),
                         ("Verdict: ready", "Verdict: not ready"), ("RC-11 | pass", "RC-11 | invalid"),
                         ("RC-12 | pass | synthetic result", "RC-12 | pass | "), ("RC-13", "RC-11")):
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.reader.parse_report(self.root, original.replace(old, bad))
        for old, bad in (("10", "20"), ("met", "not met"), ("Linux", " "), (DAY, "2026-02-30")):
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.reader.parse_measurement(measurement(candidate).replace(f"| {old} |", f"| {bad} |"))
        self.put("LICENSE", "other terms\n" + HOLDER)
        other = self.commit("LICENSE")
        with self.assertRaises(ValueError):
            self.reader.parse_report(self.root, report(other))
        (self.root / "LICENSE").unlink()
        other = self.commit("LICENSE")
        with self.assertRaises(ValueError):
            self.reader.parse_report(self.root, report(other))

    def test_rename_and_duplicate(self):
        candidate = self.approved()
        new = REPORT[:-3] + "-" + candidate + ".md"
        self.put(new, report(candidate))
        self.commit(new)
        with self.assertRaises(ValueError):
            self.verify()
        (self.root / REPORT).unlink()
        self.commit(REPORT)
        with self.assertRaises(ValueError):
            self.verify()

    def test_main_provenance(self):
        self.git("checkout", "-qb", "side")
        self.put("VERSION", "0.9.0")
        candidate = self.commit("VERSION")
        self.put(REPORT, report(candidate, False))
        self.put(MEASURE, measurement(candidate))
        self.commit(REPORT, MEASURE)
        with self.assertRaises(ValueError):
            self.verify()


if __name__ == "__main__":
    unittest.main()
