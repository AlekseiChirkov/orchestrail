"""Schedule one due refresh and retain an interruption marker until publication."""
from __future__ import annotations

from datetime import date, datetime, timezone
import fcntl
import hashlib
import os
from pathlib import Path
import runpy
import signal
import subprocess
import sys
from typing import BinaryIO

CATALOG = runpy.run_path(str(Path(__file__).with_name("model-catalog.py")))
PENDING = b"Orchestrail catalog refresh incomplete\n"
REASONS = {"startup", "catalog changed", "source or validation", "publication"}


def _marker(path: Path) -> Path:
    return path.with_name(f".{path.name}.refresh-pending")


def _reason(marker: Path) -> str | None:
    if marker.is_symlink() or not marker.is_file():
        return None
    with marker.open("rb") as stream:
        if stream.read(len(PENDING)) != PENDING:
            return None
        reason = stream.read(64).decode("ascii", errors="replace")
    return reason if reason in REASONS else "interrupted or timed out"


def _launch(path: Path, descriptor: int, catalog: dict) -> None:
    original = path.read_bytes()
    if CATALOG["validate_catalog"](original.decode(), _today()) != catalog:
        raise ValueError("Catalog changed")
    marker = _marker(path)
    digest = hashlib.sha256(original).hexdigest()
    if _reason(marker):
        marker.unlink()
    # A killed or failed write must never reserve the marker name with partial bytes.
    CATALOG["_publish_catalog"](marker, PENDING, replace=False, errors=[])
    # Transfer only the directory lock. It remains held through exec and is
    # automatically released even if the worker is killed before publication.
    subprocess.Popen([sys.executable, "-IB", str(Path(__file__).resolve()), "--allow-network",
                      str(descriptor), str(path), digest],
                     env={}, cwd="/", start_new_session=True, close_fds=True, pass_fds=(descriptor,),
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def schedule(path: Path, report: dict, permitted: bool) -> None:
    """Preserve the lookup snapshot and report scheduling separately from selection."""
    report["background_refresh"] = "unavailable"
    if not path.parent.is_dir():
        return
    try:
        with CATALOG["catalog_lock"](path, blocking=False) as descriptor:
            if reason := _reason(_marker(path)):
                report["previous_refresh_error"] = reason
            if not report["selection_available"] or path.is_symlink() or not path.is_file():
                return
            if report["age_days"] < 14:
                report["background_refresh"] = "fresh"
            elif not permitted:
                report["background_refresh"] = "offline"
            else:
                _launch(path, descriptor, report["catalog"])
                report["background_refresh"] = "scheduled"
    except BlockingIOError:
        report["background_refresh"] = "busy"
    except (OSError, ValueError, subprocess.SubprocessError):
        report["background_refresh"] = "failed"


def _today() -> date:
    return datetime.now(timezone.utc).date()


def _refresh(path: Path, digest: str) -> str | None:
    if path.is_symlink() or not path.is_file():
        return "catalog changed"
    original = path.read_bytes()
    if hashlib.sha256(original).hexdigest() != digest:
        return "catalog changed"
    today = _today()
    installed = CATALOG["validate_catalog"](original.decode(), today)
    stamp = date.fromisoformat(installed["refreshed"])
    if (today - stamp).days >= 14:
        sources = runpy.run_path(str(Path(__file__).with_name("catalog_sources.py")))
        candidate = sources["build_candidate"](today, stamp)
        sources["validate_candidate"](candidate, _today(), stamp)
        try:
            CATALOG["_publish_catalog"](path, candidate.encode(), replace=True, errors=[], expected=original)
        except ValueError:
            return "catalog changed"
        except OSError:
            return "publication"
    return None


def _worker(path: Path, descriptor: int, digest: str) -> int:
    if not os.path.samestat(os.fstat(descriptor), path.parent.stat()):
        raise ValueError("Wrong directory lock")
    fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    marker = _marker(path)
    if not _reason(marker):
        return 1
    # Keep the original marker open so a concurrent rename cannot redirect diagnostics.
    fd = os.open(marker, os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "ab") as stream:
        return _attempt(path, marker, digest, stream)


def _attempt(path: Path, marker: Path, digest: str, stream: BinaryIO) -> int:
    try:
        failure = _refresh(path, digest)
    except ImportError:
        failure = "startup"
    except (OSError, ValueError):
        failure = "source or validation"
    if failure:
        stream.write(failure.encode())
        return 1
    if os.path.samestat(marker.lstat(), os.fstat(stream.fileno())):
        marker.unlink()
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 5 or sys.argv[1] != "--allow-network":
        raise SystemExit(2)
    signal.signal(signal.SIGALRM, signal.SIG_DFL)
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGALRM})
    signal.alarm(45)
    try:
        raise SystemExit(_worker(Path(sys.argv[3]), int(sys.argv[2]), sys.argv[4]))
    except (OSError, ValueError, ImportError):
        raise SystemExit(1)
