#!/usr/bin/env python3
"""Check the worked example against two committed builds and test rejection cases."""

from __future__ import annotations

import copy
import json
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "scripts"))
from example_reference import ancestor, compare, git, manifest, summary, verify


def rejection_tests(example: Path, output: Path) -> None:
    """Reuse the disposable recorded build without writing to the public files."""
    checks = TestCase()
    data = json.loads((example / "provenance.json").read_bytes())
    for field, replacement in (("authored", True), ("built_path", "workspace/wrong")):
        changed = copy.deepcopy(data)
        copied = next(item for item in changed["files"] if not item["authored"])
        copied[field] = replacement
        with checks.assertRaisesRegex(ValueError, "files"):
            compare(data, changed)
    with checks.assertRaisesRegex(ValueError, "version"):
        compare(data, dict(data, version="changed"))
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        altered = shutil.copytree(example, root / "flat-task")
        spec = altered / "spec.md"
        spec.write_bytes(spec.read_bytes() + b" ")
        with checks.assertRaisesRegex(ValueError, "reference bytes"):
            manifest(altered, output, data["date_base"])
        spec.write_text("settings.local.json")
        with checks.assertRaisesRegex(ValueError, "private data"):
            verify(altered)

        # The reference workspace history and the source history are disjoint.
        source = output.parent / "source"
        other = git("rev-parse", "HEAD", cwd=output / "workspace")
        alternates = source / ".git/objects/info/alternates"
        with alternates.open("a") as stream:
            stream.write(str(output / "workspace/.git/objects") + "\n")
        with checks.assertRaisesRegex(ValueError, "merge-base"):
            ancestor(other, data["source_commit"], source)

        logs = root / "run-log/runs"
        logs.mkdir(parents=True)
        stream_path = logs / "sample.jsonl"
        stream_path.write_text('{"event":"run-start"}\n'
                               '{"event":"step","step":"check","outcome":"ok","tests":0}\n'
                               '{"event":"run-end"}\n')
        checks.assertIn("| check | — | ok | 0 |", summary(root).decode())
        stream_path.write_text('{"event":"run-start"}\n{}\n{"event":"run-end"}\n')
        with checks.assertRaisesRegex(ValueError, "malformed event"):
            summary(root)
        (logs / "duplicate.jsonl").touch()
        with checks.assertRaisesRegex(ValueError, "JSONL stream"):
            summary(root)


if __name__ == "__main__":
    try:
        verify(ROOT / "docs/examples/flat-task", rejection_tests)
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"example verification failed: {error}")
    print("Worked example matches both committed reference builds. Rejection tests passed.")
