#!/usr/bin/env python3
"""Run offline public readiness checks with isolated homes. Exit nonzero on any missing evidence."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import release_check
import release_public
import release_records


def main():
    with tempfile.TemporaryDirectory(prefix="readiness-", dir="/tmp") as directory:
        env = release_check.environment(Path(directory).resolve())
        os.environ.clear()
        os.environ.update(env)
        release_public.verify()
        release_records.verify(ROOT)
        for path in ("tests/release/public.py", "tests/release/records.py", "tests/release/checks.py",
                     "scripts/check-example.py", "scripts/check-dry-run.py"):
            subprocess.run([sys.executable, "-IB", path], cwd=ROOT, check=True)
    print("Public readiness checks passed")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
