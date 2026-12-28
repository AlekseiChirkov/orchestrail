"""Regression probes for process identity in validator test cleanup."""
from __future__ import annotations

import os
from pathlib import Path
import signal
import subprocess
from typing import Callable


def check_survivors(root: Path, cleanup: Callable[[Path], list[int]]) -> list[str]:
    """Use only private, unreaped children, so their PIDs cannot be reused during the check."""
    children: list[subprocess.Popen[bytes]] = []
    try:
        for _ in range(3):
            children.append(subprocess.Popen(["sleep", "30"]))
        owned, reused, unknown = children
        stamp = subprocess.check_output(["ps", "-o", "lstart=", "-p", str(owned.pid)],
                                        env=dict(os.environ, LC_ALL="C"), timeout=5)
        (root / f"{owned.pid}.start").write_bytes(stamp)
        (root / f"{reused.pid}.start").write_text("Thu Jan 1 00:00:00 1970\n")
        records = root / "held.pids"
        records.write_text(" ".join(str(child.pid) for child in children))
        for child in children:
            (root / str(child.pid)).write_text(str(child.pid))
        reported = cleanup(records)
        problems = []
        if set(reported) != {child.pid for child in children}:
            problems.append(f"expected all fixture survivors, got {reported}")
        try:
            if owned.wait(timeout=2) != -signal.SIGKILL:
                problems.append("matching process was not killed")
        except subprocess.TimeoutExpired:
            problems.append("matching process survived fixture cleanup")
        for child in (reused, unknown):
            try:
                child.wait(timeout=0.1)
                problems.append(f"cleanup signalled a process without matching identity: {child.pid}")
            except subprocess.TimeoutExpired:
                pass
        return problems
    finally:
        for child in children:
            child.kill()
            child.wait()
