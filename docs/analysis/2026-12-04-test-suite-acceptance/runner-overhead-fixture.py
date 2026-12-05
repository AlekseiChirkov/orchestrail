"""Build a git checkout holding the delivery runner and 20 synthetic units that exit at once.

Usage: python3 nfr05_fixture.py <delivery checkout> <new fixture directory>
One unit must be the validator (the definition requires exactly one); the other 19 are check
units. Every unit is `bash <script>` that exits 0 at once; the validator first creates its
empty results file.
"""
import json, shutil, subprocess, sys
from pathlib import Path

source, root = Path(sys.argv[1]), Path(sys.argv[2])
root.mkdir(parents=True)
for relative in ("scripts/run-tests.sh", "scripts/run-tests.py", "scripts/run_tests_unit.py"):
    (root / relative).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source / relative, root / relative)
header = json.loads((source / "scripts/test-set.json").read_text(encoding="utf-8"))

def unit(unit_id: str, kind: str, path: str) -> dict:
    # The validator writes its (empty) results file, which the runner requires of it.
    body = ': > "$ORCHESTRAIL_TEST_RESULTS"\n' if kind == "validator" else ""
    (root / path).write_text("#!/bin/bash\n" + body + "exit 0\n", encoding="utf-8")
    return {"id": unit_id, "kind": kind, "source": path, "argv": ["bash", path], "requires": [],
            "success_exit_codes": [0], "slots": 1, "exclusive": False, "resources": [],
            "memory_mib": 64, "expected_seconds": 1, "timeout_seconds": 600, "shards": 1,
            "isolation": {"home": "inherit"}, "provisional": False}

units = [unit("validator", "validator", "scripts/validate-contracts.sh")]
units += [unit(f"instant-{n:02d}", "check", f"scripts/check-instant-{n:02d}.sh") for n in range(1, 20)]
definition = {key: header[key] for key in ("schema_version", "ceiling_seconds", "warning_seconds",
                                          "reference_host", "quiet_host")}
definition.update({"units": units, "excluded": []})
(root / "scripts/test-set.json").write_text(json.dumps(definition, indent=2) + "\n", encoding="utf-8")
environment = {"GIT_AUTHOR_NAME": "fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
               "GIT_COMMITTER_NAME": "fixture", "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
               "PATH": "/usr/bin:/bin", "HOME": str(root)}
for arguments in (["init", "-q"], ["add", "-A"], ["commit", "-q", "--no-gpg-sign", "-m", "fixture"]):
    subprocess.run(["git", *arguments], cwd=root, env=environment, check=True)
print(f"units={len(units)}")
