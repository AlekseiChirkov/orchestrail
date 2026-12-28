"""Regression probes for process identity in validator test cleanup."""
from __future__ import annotations

import os
from pathlib import Path
import signal
import subprocess
import time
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


# Save the identity before publishing the PID to the parent fixture.
RECORD_START = r"""
record_start() {
  LC_ALL=C ps -o lstart= -p "$1" > "$2/$1.start" 2>/dev/null || : > "$2/$1.start"
}
"""


def identities(directory: Path, pids: list[int]) -> dict[int, bytes]:
    recorded = {}
    for pid in pids:
        if pid <= 0:
            raise ValueError("expected a positive fixture PID")
        try:
            recorded[pid] = (directory / f"{pid}.start").read_bytes().strip()
        except OSError:
            recorded[pid] = b""
    return recorded


def running(pid: int) -> bool:
    """Treat a zombie as ended and an unreadable live process as a survivor."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:
        result = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        return True
    return not result.stdout.strip().startswith(b"Z")


def cleanup(recorded: dict[int, bytes], grace: float) -> list[int]:
    deadline = time.monotonic() + grace
    while time.monotonic() < deadline and any(running(pid) for pid in recorded):
        time.sleep(0.05)
    remaining = [pid for pid in recorded if running(pid)]
    for pid in remaining:
        if not recorded[pid]:
            continue
        try:
            current = subprocess.check_output(["ps", "-o", "lstart=", "-p", str(pid)],
                                              env=dict(os.environ, LC_ALL="C"),
                                              stderr=subprocess.DEVNULL, timeout=5)
            if current.strip() == recorded[pid]:
                os.kill(pid, signal.SIGKILL)
        except (OSError, subprocess.SubprocessError):
            # Still report the survivor when the process exits or becomes unreadable.
            pass
    return remaining
