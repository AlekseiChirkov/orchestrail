#!/usr/bin/env python3
"""Check the published pilot aggregates without access to private trial inputs."""

import itertools
from pathlib import Path
import re
import unittest

from testing_pilot import ARMS


DOCS = Path(__file__).resolve().parents[1] / "docs"
REPORT = DOCS / "analysis/2026-12-20-testing-method-pilot.md"
UNKNOWN = {"unknown", "unavailable", "unmeasured"}


def table(body, required):
    """Read Markdown records by column name, independent of column order."""
    lines = body.lower().splitlines()
    for is_table, group in itertools.groupby(lines, lambda s: s.strip().startswith("|")):
        if not is_table:
            continue
        rows = [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in group]
        header = rows[0]
        if required <= set(header):
            if len(set(header)) != len(header) or any(len(r) != len(header) for r in rows):
                raise AssertionError("Duplicate column or incomplete row")
            return [dict(zip(header, row)) for row in rows[2:]]
    raise AssertionError(f"Missing table with columns {sorted(required)}")


class PilotReport(unittest.TestCase):
    def report(self):
        self.assertTrue(REPORT.is_file(), "Missing public pilot report")
        return REPORT.read_text(encoding="utf-8")

    def test_indexed_sanitized_report(self):
        link = re.escape(str(REPORT.relative_to(DOCS)))
        index = (DOCS / "README.md").read_text(encoding="utf-8")
        self.assertTrue(re.search(r"\[[^]]+\]\(" + link + r"\)", index), "Missing report link")
        private = r"(?i)(?:file://|/users/|/home/|/tmp/|/private/|/var/folders/|~/|[a-z]:\\|\.ai/)"
        self.assertIsNone(re.search(private, self.report()), "Private path in report")

    def test_matched_controls_and_costs(self):
        body = self.report()
        counts = {"detected", "missed", "false failures", "inconclusive"}
        costs = {"arm", "accepted", "seconds", "tokens"}
        rows = table(body, counts | costs | {"risk", "healthy", "serious misses", "tests",
                                             "guarantees", "runtime (s)", "routing errors"})
        risks = {r["risk"] for r in rows}
        self.assertIn(risks, ({"financial", "operational"}, {"access", "operational"}))
        self.assertCountEqual([(r["risk"], r["arm"]) for r in rows], itertools.product(risks, ARMS))
        panels = {}
        for row in rows:
            self.assertIn(row["tokens"], UNKNOWN)
            self.assertIn(row["accepted"], {"yes", "no"})
            self.assertIn(row["healthy"], {"pass", "fail", "inconclusive", "mixed"})
            self.assertRegex(row["seconds"], r"^\d+(\.\d+)?$")
            self.assertGreater(float(row["seconds"]), 0)
            for key in counts | {"serious misses"}:
                self.assertRegex(row[key], r"^\d+$")
            self.assertLessEqual(int(row["serious misses"]), int(row["missed"]))
            size = sum(int(row[key]) for key in counts)
            self.assertGreater(size, 0)
            self.assertEqual(size, panels.setdefault(row["risk"], size))
            if row["healthy"] in {"fail", "inconclusive"}:
                self.assertEqual(int(row["detected"]), 0)
            if int(row["inconclusive"]) or int(row["false failures"]) or int(row["serious misses"]):
                self.assertEqual(row["accepted"], "no")
            for key in ("tests", "guarantees", "runtime (s)", "routing errors"):
                if row[key] in UNKNOWN and row["accepted"] == "no":
                    continue
                self.assertRegex(row[key], r"^\d+(\.\d+)?$" if key == "runtime (s)" else r"^\d+$")

        totals = table(body, costs | {"seconds per accepted", "tokens per accepted"})
        self.assertCountEqual([t["arm"] for t in totals], ARMS)
        for total in totals:
            attempts = [r for r in rows if r["arm"] == total["arm"]]
            accepted = sum(r["accepted"] == "yes" for r in attempts)
            seconds = sum(float(r["seconds"]) for r in attempts)
            self.assertEqual(total["accepted"], str(accepted))
            self.assertAlmostEqual(float(total["seconds"]), seconds, delta=0.01)
            self.assertIn(total["tokens"], UNKNOWN)
            self.assertIn(total["tokens per accepted"], UNKNOWN)
            ratio = total["seconds per accepted"]
            if accepted:
                self.assertAlmostEqual(float(ratio), seconds / accepted, delta=0.01)
            else:
                self.assertIn(ratio, UNKNOWN)

    def test_decision_and_limits(self):
        body = " ".join(self.report().lower().split())
        for pattern in (r"\binvestai\b", r"\bfull\b", r"\btea\b", r"\bbudget\b",
                        r"independent", r"froz|freez|seal", r"suspen|held|hold|recover",
                        r"observation window|follow-up|escaped defects",
                        r"incomparable|not comparable|comparability|limitations",
                        r"\bshort\b[^.]{0,90}(?:unavailable|unknown|unmeasured|not measured)",
                        r"\b(?:rollout|adoption|activation)\b.{0,25}\b(?:no|deferred|withheld|unsupported)\b"
                        r"|\bno (?:wider |broader )?(?:rollout|adoption|activation)\b"):
            self.assertTrue(re.search(pattern, body), f"Missing pilot disclosure matching {pattern}")
        claims = (r"\b(?:rollout|adoption|activation)\b\s*(?:[:=-]|is)?\s*"
                  r"(?:yes|approved|recommended|justified)\b",
                  r"\bshort(?: method| mode)? (?:saves|improves|is faster|is cheaper)\b")
        for claim in claims:
            self.assertIsNone(re.search(claim, body), "Unsupported pilot conclusion")


if __name__ == "__main__":
    unittest.main()
