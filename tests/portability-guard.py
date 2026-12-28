"""Check the static portability scanner for shipped shell code.

Usage: portability-guard.py <scenario>; scenarios are listed in SCENARIOS. Each scenario
builds a disposable root, runs scripts/portability-scan.py from this checkout against it,
prints one line per broken expectation and exits 1, or exits 0 when all hold.
"""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Callable, NamedTuple

ROOT = Path(__file__).resolve().parents[1]
SCANNER = ROOT / "scripts" / "portability-scan.py"
RUN_LIMIT_SECONDS = 60.0

# Each line holds one banned form at command position; the value is the reported form.
BANNED_LINES: list[tuple[str, str]] = [
    ("stat -c %s f", "stat -c"),
    ("stat --format=%s f", "stat --format"),
    ("timeout 5 b", "timeout"),
    ("setsid b", "setsid"),
    ("nproc", "nproc"),
    ("find . -name x -printf '%p\\n'", "find -printf"),
    ("sed -i s/a/b/ f", "sed -i"),
    ("sed -i -e s/a/b/ f", "sed -i"),
    ("sed --in-place s/a/b/ f", "sed --in-place"),
    ("date -d yesterday", "date -d"),
    ('x="$(stat -c %s f)"', "stat -c"),
    ("env -u X nproc", "nproc"),
    ("a | timeout 5 b", "timeout"),
    ("sed -i '' s/a/b/ f", "sed -i"),
]

ALLOWED_LINES = [
    "echo 'timeout 5 git add -A'",
    "# uses stat -c on Linux",
    "sed -i.bak s/a/b/ f",
    "nproc # portability: allow detected",
]

# (line text, forms reported on that line in order of occurrence)
EDGE_LINES: list[tuple[str, list[str]]] = [
    ("cat <<EOF", []),
    ("timeout 5 x", []),
    ("EOF", []),
    ("cat <<-'END'", []),
    ("\tnproc", []),
    ("\tEND", []),
    ("nproc", ["nproc"]),
    ("python3 -c '", []),
    ("timeout = 5", []),
    ("'", []),
    ('echo "$(echo "$(setsid b)")"', ["setsid"]),
    ("y=`nproc`", ["nproc"]),
    ("env -i A=1 --unset=B timeout 5 b", ["timeout"]),
    ("nproc; setsid b", ["nproc", "setsid"]),
    ('echo nproc timeout "stat -c" date -d x', []),
    ("FOO=1 BAR=2 nproc", ["nproc"]),
    ("! timeout 5 b", ["timeout"]),
    ("nice -n 5 nohup timeout 5 b", ["timeout"]),
    ("printf '%s\\0' f | xargs -0 -n 1 stat -c %s", ["stat -c"]),
    ("command exec setsid b", ["setsid"]),
    ("if timeout 5 b; then nproc; fi", ["timeout", "nproc"]),
    ("a && date -d x || setsid b & nproc", ["date -d", "setsid", "nproc"]),
    ("( nproc ) && { setsid b; }", ["nproc", "setsid"]),
    ("echo hi # nproc", []),
]

# Each case is scanned on its own root; `<<` only opens a here-document at command level.
HEREDOC_CASES: dict[str, list[tuple[str, list[str]]]] = {
    "array subscript shift": [
        ("a[x<<2]=1", []),
        ("nproc", ["nproc"]),
        ("cat <<EOF", []),
        ("nproc", []),
        ("EOF", []),
    ],
    "unmatched bracket before assignment": [
        ("echo x[ ; nproc; y[1]=hi", ["nproc"]),
        ("cat <<EOF", []),
        ("nproc", []),
        ("EOF", []),
        ("setsid b", ["setsid"]),
    ],
    "nested subscript and command": [
        ("a[b[1]<<$(nproc)]=1", ["nproc"]),
        ("setsid b", ["setsid"]),
    ],
    "literal brackets around a pipeline": [
        ("echo x[ | nproc | echo ]=foo", ["nproc"]),
        ("a[x|y<<2]=1 nproc", ["nproc"]),
    ],
    "legacy arithmetic shift": [
        ("y=$[ x << 2 ]", []),
        ("nproc", ["nproc"]),
        ("cat <<EOF", []),
        ("nproc", []),
        ("EOF", []),
    ],
    "arithmetic shift": [
        ("(( y = x << 2 ))", []),
        ("echo $(( x << 1 ))", []),
        ("nproc", ["nproc"]),
    ],
    "here document after arithmetic": [
        ("(( y = 1 << 2 )); cat <<EOF", []),
        ("nproc", []),
        ("EOF", []),
        ("setsid b", ["setsid"]),
    ],
    "tab-stripped here document": [
        ("cat <<-END", []),
        ("\ttimeout 5 x", []),
        ("\tEND", []),
        ("nproc", ["nproc"]),
    ],
    "here string": [
        ("cat <<<EOF", []),
        ("timeout 5 b", ["timeout"]),
        ("EOF", []),
    ],
}


class ScanRun(NamedTuple):
    """Observed outcome of one scanner run."""

    status: int
    stdout: str
    stderr: str


def run_scan(args: list[str]) -> ScanRun:
    completed = subprocess.run([sys.executable, "-I", str(SCANNER), *args], cwd=ROOT,
                               stdin=subprocess.DEVNULL, capture_output=True, text=True,
                               errors="replace", timeout=RUN_LIMIT_SECONDS)
    return ScanRun(completed.returncode, completed.stdout, completed.stderr)


def write_lines(path: Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(line + "\n" for line in lines))


def compare(label: str, run: ScanRun, expected: tuple[int, list[str]]) -> list[str]:
    status, lines = expected
    problems: list[str] = []
    if run.status != status:
        problems.append(f"{label}: exit {run.status}, expected {status}; stderr {run.stderr.strip()[-300:]!r}")
    if run.stdout.splitlines() != lines:
        problems.append(f"{label}: stdout {run.stdout.splitlines()!r}, expected {lines!r}")
    return problems


def scenario_banned(root: Path) -> list[str]:
    write_lines(root / "hooks" / "fixture.sh", [text for text, _ in BANNED_LINES])
    expected = [f"hooks/fixture.sh:{number}: {form}"
                for number, (_, form) in enumerate(BANNED_LINES, start=1)]
    return compare("banned forms", run_scan(["--root", str(root)]), (1, expected))


def scenario_allowed(root: Path) -> list[str]:
    write_lines(root / "scripts" / "fixture.sh", ALLOWED_LINES)
    # Test code and the validator are outside the portability scope.
    write_lines(root / "scripts" / "validate-contracts.sh", ["timeout 5 b", "nproc"])
    write_lines(root / "tests" / "fixture.sh", ["timeout 5 b", "nproc"])
    write_lines(root / "hooks" / "nested" / "fixture.sh", ["setsid b"])
    write_lines(root / "hooks" / "fixture.txt", ["setsid b"])
    return compare("allowed forms", run_scan(["--root", str(root)]), (0, []))


def line_expectations(relative: str, lines: list[tuple[str, list[str]]]) -> list[str]:
    expected: list[str] = []
    for number, (_, forms) in enumerate(lines, start=1):
        expected.extend(f"{relative}:{number}: {form}" for form in forms)
    return expected


def heredoc_problems(root: Path) -> list[str]:
    problems: list[str] = []
    for number, (label, lines) in enumerate(HEREDOC_CASES.items(), start=1):
        case_root = root / f"heredoc case {number}"
        write_lines(case_root / "hooks" / "fixture.sh", [text for text, _ in lines])
        expected = line_expectations("hooks/fixture.sh", lines)
        problems += compare(label, run_scan(["--root", str(case_root)]), (1 if expected else 0, expected))
    return problems


def scenario_edges(root: Path) -> list[str]:
    write_lines(root / "hooks" / "edge.sh", [text for text, _ in EDGE_LINES])
    (root / "hooks" / "crlf.sh").write_bytes(b"echo ok\r\nnproc\r\n")
    (root / "hooks" / "empty.sh").write_bytes(b"")
    write_lines(root / "scripts" / "later.sh", ["setsid b"])
    expected = ["hooks/crlf.sh:2: nproc", *line_expectations("hooks/edge.sh", EDGE_LINES),
                "scripts/later.sh:1: setsid"]
    return compare("edge cases", run_scan(["--root", str(root)]), (1, expected)) + heredoc_problems(root)


def usage_problems(label: str, run: ScanRun, needle: str = "usage") -> list[str]:
    problems: list[str] = []
    if run.status != 2:
        problems.append(f"{label}: exit {run.status}, expected 2")
    if run.stdout:
        problems.append(f"{label}: printed {run.stdout.strip()[:200]!r} on stdout")
    if not run.stderr.strip() or needle not in run.stderr.lower():
        problems.append(f"{label}: no {needle or 'diagnostic'} message on stderr; got {run.stderr.strip()[-300:]!r}")
    return problems


def scenario_usage(root: Path) -> list[str]:
    problems = usage_problems("missing root", run_scan(["--root", str(root / "missing")]))
    problems += usage_problems("no arguments", run_scan([]))
    if os.geteuid() != 0:
        unreadable = root / "unreadable"
        write_lines(unreadable / "hooks" / "fixture.sh", ["nproc"])
        unreadable.chmod(0)
        try:
            problems += usage_problems("unreadable root", run_scan(["--root", str(unreadable)]), "")
        finally:
            unreadable.chmod(0o755)
    return problems


SCENARIOS: dict[str, Callable[[Path], list[str]]] = {
    "banned": scenario_banned,
    "allowed": scenario_allowed,
    "edges": scenario_edges,
    "usage": scenario_usage,
}


def main(argv: list[str]) -> int:
    if len(argv) != 1 or argv[0] not in SCENARIOS:
        print(f"usage: portability-guard.py {{{','.join(SCENARIOS)}}}", file=sys.stderr)
        return 2
    root = Path(os.path.realpath(tempfile.mkdtemp(prefix="portability guard ")))
    try:
        problems = SCENARIOS[argv[0]](root)
    finally:
        for path in [root, *root.rglob("*")]:
            if path.is_dir() and not path.is_symlink():
                path.chmod(0o755)
        shutil.rmtree(root, ignore_errors=True)
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
