#!/usr/bin/env python3
"""Apply advisory operations without opening a delivery lease."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from delivery_state import Blocked, git, working_repository
from testing_policy import declaration
from types import SimpleNamespace
from testing_advisory import execute

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--task", type=Path)
    mode.add_argument("--policy", action="store_true")
    parser.add_argument("--calibration", choices=("yes", "no"))
    args = parser.parse_args()
    try:
        if args.policy:
            if args.calibration:
                parser.error("--calibration needs --task")
            try:
                root, _ = working_repository(args.root)
                head = git(root, "rev-parse", "--verify", "HEAD")
            except Blocked:
                if any((parent / ".git").exists() for parent in (args.root, *args.root.resolve().parents)):
                    # An unborn branch has a symbolic HEAD but no matching local ref.
                    root, _ = working_repository(args.root)
                    ref = git(root, "symbolic-ref", "HEAD")
                    if not ref.startswith("refs/heads/") or git(root, "for-each-ref", ref):
                        raise
                result = "off"
            else:
                result = "v1" if declaration(SimpleNamespace(root=root), head) else "off"
        else:
            result = execute(args, json.load(sys.stdin))
        print(json.dumps(dict(ok=True, result=result)))
    except (Blocked, OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(json.dumps(dict(ok=False, error=str(error))))
        sys.exit(1)
