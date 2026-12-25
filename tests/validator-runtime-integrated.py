#!/usr/bin/env python3
"""Reject drift in the integrated identity and warning registrations."""
import importlib.util
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('oracle_contract', ROOT / 'tests/validator-runtime-oracle.py')
contract = importlib.util.module_from_spec(spec)
spec.loader.exec_module(contract)


class IntegratedContracts(unittest.TestCase):
    def test_source_guard_wrapper_emits_no_success_text(self) -> None:
        source = (ROOT / 'scripts/validate-contracts.sh').read_text()
        match = re.search(r'^test_nested_validator_source_guard\(\) \{\n.*?^\}',
                          source, flags=re.M | re.S)
        self.assertIsNotNone(match)
        # The validator runs the real scan and suites in this wrapper itself, and any text they
        # print makes that check fail. Here a stand-in interpreter shows the wrapper's own part:
        # it hides the scan's success text, starts every suite and passes a failure on.
        script = ('python3() {\n  printf \'%s\\n\' "${2##*/}" >> "$2.calls"\n'
                  '  [ "${2##*/}" != source_guard.py ] || echo "nested validator source guard: pass"\n'
                  '  [ "${2##*/}" != "$FAILING" ]\n}\n'
                  'REPO_ROOT=$1 FAILING=$2\n' + match.group() + '\ntest_nested_validator_source_guard\n')
        started = ['source_guard.py'] + re.findall(r'tests/(validator-runtime-[a-z-]+\.py)', match.group())
        self.assertGreater(len(started), 1)
        for failing in ('', *started):
            with self.subTest(failing=failing), tempfile.TemporaryDirectory(prefix='validator-wrapper-') as temp:
                (Path(temp) / 'tests/fixtures/validator-runtime').mkdir(parents=True)
                wrapper_path = Path(temp) / 'wrapper.sh'
                wrapper_path.write_text(script)
                result = subprocess.run(['bash', str(wrapper_path), temp, failing], cwd=temp,
                                        capture_output=True, text=True, timeout=90)
                calls = {path.name.removesuffix('.calls') for path in Path(temp).rglob('*.calls')}
                expected = started[:started.index(failing) + 1] if failing else started
                self.assertEqual(result.returncode, 1 if failing else 0, result.stderr)
                self.assertEqual(result.stdout, '')
                self.assertEqual(calls, set(expected))

    def test_registration_and_wrapper_mutations_are_rejected(self) -> None:
        source = (ROOT / 'scripts/validate-contracts.sh').read_text()
        inventory_path = ROOT / 'tests/fixtures/validator-runtime/source-inventory.json.gz'
        frozen = contract.load_frozen_inventory(inventory_path)
        amendment = contract.load_pinned_amendment(inventory_path)
        start = source.index('check "test_validator_runtime_identity"')
        end = source.index('\n# ── End public identity smoke checks', start)
        identity = source[start:end]
        warning = 'check "test_validator_runtime_warning" \\\n  "$(test_validator_runtime_warning && echo pass || echo \'warning fixture contracts must pass\')"\n'
        self.assertEqual(source.count(warning), 1)
        candidates = (
            source[:start] + identity.replace('echo pass', 'echo altered', 1) + source[end:],
            source.replace(identity, '', 1),
            source.replace(warning, '', 1),
            source.replace(warning, warning + warning, 1),
            re.sub(r'^test_validator_runtime_warning\(\) \{\n.*?^\}',
                   'test_validator_runtime_warning() { :; }', source, count=1, flags=re.M | re.S),
        )
        with tempfile.TemporaryDirectory(prefix='validator-integrated-') as temp:
            path = Path(temp) / 'validate-contracts.sh'
            path.write_text(source)
            self.assertTrue(contract.ORACLE.matches_structure(
                frozen, contract.amended_source_inventory(path, amendment, include_resources=False)))
            for index, candidate in enumerate(candidates):
                with self.subTest(mutation=index):
                    path.write_text(candidate)
                    try:
                        actual = contract.amended_source_inventory(path, amendment, include_resources=False)
                        accepted = contract.ORACLE.matches_structure(frozen, actual)
                    except ValueError:
                        accepted = False
                    self.assertFalse(accepted)


if __name__ == '__main__':
    unittest.main()
