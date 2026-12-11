#!/usr/bin/env python3
"""Run the registered offline CodeGraph navigation fixtures as one validator group."""

from pathlib import Path
import runpy
from types import ModuleType
import unittest


ROOT = Path(__file__).resolve().parents[1]


def fixture(relative_path):
    module = ModuleType(Path(relative_path).stem)
    module.__dict__.update(runpy.run_path(str(ROOT / relative_path), run_name=module.__name__))
    return module


def load_tests(loader, suite, pattern):
    suite.addTests(loader.loadTestsFromModule(fixture("scripts/check-codegraph-release.py")))
    suite.addTests(loader.loadTestsFromModule(fixture("scripts/check-codegraph-release-safety.py")))
    suite.addTests(loader.loadTestsFromModule(fixture("scripts/check-codegraph-scope.py")))
    suite.addTests(loader.loadTestsFromModule(fixture("tests/codegraph-scope-regressions.py")))
    suite.addTests(loader.loadTestsFromModule(fixture("scripts/check-codegraph-cache.py")))
    suite.addTests(loader.loadTestsFromModule(fixture("tests/codegraph-cache-regressions.py")))
    suite.addTests(loader.loadTestsFromModule(fixture("scripts/check-codegraph-navigation.py")))
    return suite


if __name__ == "__main__":
    unittest.main(verbosity=2)
