"""Run the delivery session and validator inventory regressions in isolation."""

from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ValidationFixtures(unittest.TestCase):
    def check_fixture(self, script: str, *args: str) -> None:
        result = subprocess.run(
            [sys.executable, "-B", f"tests/{script}", *args],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_bound_session_checks_spec(self) -> None:
        self.check_fixture("model-plan.py", "CheckpointTests.test_bound_session_requires_matching_spec")

    def test_reviewed_commands_pass_source_guard(self) -> None:
        self.check_fixture("fixtures/validator-runtime/source_guard.py", "--root", str(ROOT))

    def test_inventory_accepts_only_reviewed_changes(self) -> None:
        self.check_fixture(
            "validator-runtime-oracle.py",
            "OracleContract.test_amendment_pins_unrelated_fields_order_and_resource_changes",
        )


if __name__ == "__main__":
    unittest.main()
