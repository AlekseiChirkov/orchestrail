"""Check that the entry points run every child under one physical temporary directory.

Usage: physical-tmpdir.py <scenario>; scenarios are listed in SCENARIOS. Each scenario
prints one line per broken expectation and exits 1, or exits 0 when all hold.

The validator and scripts/run-tests.sh are started from this checkout; their first
child is observed through a recording program placed first on PATH, and the run is
stopped there, so no nested full run happens. scripts/sync.sh is copied into a
disposable source tree whose preflight and staged export record their environments.
No live harness is installed.
"""
from __future__ import annotations

import os
from pathlib import Path
import queue
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
RESULT_PREFIXES = ("[PASS]", "[FAIL]", "[SKIP]")
RUN_LIMIT_SECONDS = 300.0
REFUSAL = "ERROR: TMPDIR is not a usable directory: {}"
# Nested runs must not report into the caller's result stream or timing output.
CALLER_ONLY = ("ORCHESTRAIL_TEST_RESULTS", "ORCHESTRAIL_TEST_TIMINGS", "ORCHESTRAIL_HOME")


class EntryRun:
    """Observed outcome of one entry point run."""

    def __init__(self, status: int | None, stdout: list[str], stderr: str, stopped: bool) -> None:
        self.status = status
        self.stdout = stdout
        self.stderr = stderr
        self.stopped = stopped

    def result_lines(self) -> list[str]:
        lines = self.stdout + self.stderr.splitlines()
        return [line for line in lines if line.startswith(("[PASS]", "[FAIL]"))]


def base_env(tmpdir: str | None, path_prefix: Path | None = None) -> dict[str, str]:
    env = {key: value for key, value in os.environ.items() if key not in CALLER_ONLY}
    env.pop("TMPDIR", None)
    if tmpdir is not None:
        env["TMPDIR"] = tmpdir
    if path_prefix is not None:
        env["PATH"] = f"{path_prefix}{os.pathsep}{env.get('PATH', '')}"
    return env


def stop_group(process: subprocess.Popen[str]) -> None:
    for sig, grace in ((signal.SIGTERM, 5.0), (signal.SIGKILL, 5.0)):
        try:
            os.killpg(process.pid, sig)
        except ProcessLookupError:
            return
        try:
            process.wait(timeout=grace)
            return
        except subprocess.TimeoutExpired:
            continue


def run_entry(argv: list[str], env: dict[str, str], cwd: Path,
              stop_when: Callable[[], bool] = lambda: False, stop_on_result: bool = True) -> EntryRun:
    """Run argv until it exits, prints a result line when stop_on_result, or stop_when() holds."""
    process = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               text=True, errors="replace", start_new_session=True)
    lines: queue.Queue[str | None] = queue.Queue()
    errors: list[str] = []

    def read_stdout() -> None:
        assert process.stdout is not None
        for line in process.stdout:
            lines.put(line.rstrip("\n"))
        lines.put(None)

    def read_stderr() -> None:
        assert process.stderr is not None
        errors.append(process.stderr.read())

    readers = [threading.Thread(target=read_stdout, daemon=True),
               threading.Thread(target=read_stderr, daemon=True)]
    for reader in readers:
        reader.start()
    stdout: list[str] = []
    stopped = False
    deadline = time.monotonic() + RUN_LIMIT_SECONDS
    closed = False
    while True:
        if stop_when():
            stopped = True
            break
        if time.monotonic() > deadline:
            stdout.append(f"run limit of {RUN_LIMIT_SECONDS:.0f} s reached")
            stopped = True
            break
        try:
            line = lines.get(timeout=0.2)
        except queue.Empty:
            if closed and process.poll() is not None:
                break
            continue
        if line is None:
            closed = True
            continue
        stdout.append(line)
        if stop_on_result and line.startswith(RESULT_PREFIXES):
            stopped = True
            break
    if stopped:
        stop_group(process)
    else:
        process.wait()
    for reader in readers:
        reader.join(timeout=5)
    while True:
        try:
            line = lines.get_nowait()
        except queue.Empty:
            break
        if line is not None:
            stdout.append(line)
    return EntryRun(None if stopped else process.returncode, stdout, "".join(errors), stopped)


def write_program(path: Path, text: str) -> None:
    path.write_text(text)
    path.chmod(0o755)


def recording_mktemp(directory: Path, log: Path) -> None:
    real = shutil.which("mktemp")
    if real is None:
        raise SystemExit("mktemp is not available")
    write_program(directory / "mktemp", "#!/bin/bash\n"
                  f"created=\"$({shlex.quote(real)} \"$@\")\" || exit $?\n"
                  f"printf '%s\\t%s\\n' \"${{TMPDIR-<unset>}}\" \"$created\" >> {shlex.quote(str(log))}\n"
                  "printf '%s\\n' \"$created\"\n")


def recording_python(directory: Path, log: Path) -> None:
    """Record the environment of the test-set engine instead of running it."""
    write_program(directory / "python3", "#!/bin/bash\n"
                  "for argument in \"$@\"; do\n"
                  "  case \"$argument\" in\n"
                  f"    */run-tests.py) printf '%s\\n' \"${{TMPDIR-<unset>}}\" >> {shlex.quote(str(log))}; exit 0 ;;\n"
                  "  esac\n"
                  "done\n"
                  f"exec {shlex.quote(sys.executable)} \"$@\"\n")


def sync_tree(root: Path, log: Path) -> Path:
    """Record preflight and adapter discovery in a disposable source package."""
    tree = root / "source tree"
    for name in ("workflows", "rules", "principles", "docs"):
        (tree / name).mkdir(parents=True)
    for name in ("harness", "templates", "hooks"):
        shutil.copytree(ROOT / name, tree / name)
    shutil.copyfile(ROOT / "docs/name-map.json", tree / "docs/name-map.json")
    navigation = "rules/contract-codegraph-navigation.md"
    shutil.copyfile(ROOT / navigation, tree / navigation)
    shutil.copytree(ROOT / "scripts", tree / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    quoted = shlex.quote(str(log))
    write_program(tree / "scripts/validate-contracts.sh", "#!/bin/bash\n"
                  f"printf 'validator\\t%s\\n' \"${{TMPDIR-<unset>}}\" >> {quoted}\n"
                  "echo '[PASS] recorded preflight'\n")
    write_program(tree / "scripts/measure-context.sh", "#!/bin/bash\nexit 0\n")
    for name in ("check-phase-finalize.py", "check-finalization-safety.py",
                 "check-finalization-workflow.py"):
        write_program(tree / "scripts" / name, "raise SystemExit(0)\n")
    write_program(tree / "scripts/gen-docs.py", "raise SystemExit(0)\n")
    # Instrument only the imported deployment API inside the staging environment.
    with (tree / "scripts/deploy-skills.py").open("a") as module:
        module.write("\n".join([
            "", "_discover = deployment_set",
            "def deployment_set(*args, **kwargs):",
            "    if kwargs.get('stage'):",
            f"        with open({str(log)!r}, 'a') as log:",
            "            log.write('deploy\\t%s\\t%s\\n' % (os.environ.get('TMPDIR', '<unset>'),",
            "                                              os.environ.get('XDG_CONFIG_HOME', '<unset>')))",
            "    return _discover(*args, **kwargs)", "",
        ]))
    return tree


def run_sync(root: Path, tmpdir: str | None, label: str) -> tuple[EntryRun, list[list[str]]]:
    root = root.resolve()
    log = root / f"sync {label}.log"
    tree = sync_tree(root / f"sync {label}", log)
    stage = root / f"sync {label}" / "stage"
    stage.mkdir()
    env = base_env(tmpdir)
    home = stage.parent / "home"
    home.mkdir()
    env.update(HOME=str(home), XDG_CONFIG_HOME=str(root / f"sync {label}" / "config"),
               XDG_STATE_HOME=str(root / f"sync {label}" / "state"))
    # The recording tree is bounded, so its preflight result line does not stop the run.
    run = run_entry(["bash", str(tree / "scripts/sync.sh"), "--stage", str(stage)], env, tree,
                    stop_on_result=False)
    records = [line.split("\t") for line in log.read_text().splitlines()] if log.exists() else []
    return run, records


def run_tests_entry(root: Path, tmpdir: str | None, label: str) -> tuple[EntryRun, list[str]]:
    shims = root / f"run-tests {label} programs"
    shims.mkdir()
    log = root / f"run-tests {label}.log"
    recording_python(shims, log)
    run = run_entry(["bash", str(ROOT / "scripts/run-tests.sh")], base_env(tmpdir, shims), ROOT)
    return run, log.read_text().splitlines() if log.exists() else []


def linked_directory(root: Path) -> tuple[Path, Path]:
    physical = root / "physical temp"
    physical.mkdir()
    link = root / "linked temp"
    link.symlink_to(physical)
    return link, Path(os.path.realpath(physical))


def scenario_validator_fixture(root: Path) -> list[str]:
    link, physical = linked_directory(root)
    shims = root / "validator programs"
    shims.mkdir()
    log = root / "validator mktemp.log"
    recording_mktemp(shims, log)
    run = run_entry(["bash", str(ROOT / "scripts/validate-contracts.sh")],
                    base_env(f"{link}/", shims), ROOT,
                    stop_when=lambda: log.exists() and log.stat().st_size > 0, stop_on_result=False)
    if not log.exists() or not log.read_text().strip():
        return [f"validator created no fixture under TMPDIR (status {run.status})"]
    problems = []
    seen, created = log.read_text().splitlines()[0].split("\t", 1)
    if seen != str(physical):
        problems.append(f"validator child saw TMPDIR {seen!r}, expected {str(physical)!r}")
    if "//" in created:
        problems.append(f"validator fixture path contains '//': {created!r}")
    if not created.startswith(f"{physical}/") or os.path.realpath(os.path.dirname(created)) != os.path.dirname(created):
        problems.append(f"validator fixture path is not physical: {created!r}")
    return problems


def scenario_children_normalized(root: Path) -> list[str]:
    link, physical = linked_directory(root)
    problems = []
    for label, value in (("trailing", f"{link}/"), ("doubled", f"{root}//{link.name}//")):
        run, seen = run_tests_entry(root, value, label)
        if seen != [str(physical)]:
            problems.append(f"scripts/run-tests.sh with TMPDIR {value!r}: child saw {seen!r}, "
                            f"expected {[str(physical)]!r} (status {run.status})")
        run, records = run_sync(root, value, label)
        observed = [record[1] for record in records]
        if not records or any(item != str(physical) for item in observed):
            problems.append(f"scripts/sync.sh with TMPDIR {value!r}: children saw {observed!r}, "
                            f"expected {str(physical)!r} (status {run.status})")
    return problems


def scenario_unset_stage(root: Path) -> list[str]:
    resolved = os.path.realpath("/tmp")
    problems = []
    run, records = run_sync(root, None, "unset")
    if run.status != 0:
        problems.append(f"scripts/sync.sh --stage with TMPDIR unset exited {run.status}: {run.stderr.strip()!r}")
    validator = [record[1] for record in records if record[0] == "validator"]
    deploy = [record for record in records if record[0] == "deploy"]
    if validator != [resolved]:
        problems.append(f"sync preflight saw TMPDIR {validator!r}, expected {[resolved]!r}")
    # The installer discovers adapters before locking and again under the lock.
    if not deploy or any(record[1] != resolved for record in deploy):
        problems.append(f"sync deployment saw TMPDIR {[record[1] for record in deploy]!r}, expected {resolved!r}")
    for _, _, config in deploy:
        if not config.startswith(f"{resolved}/"):
            problems.append(f"staged XDG_CONFIG_HOME {config!r} does not begin with {resolved}/")
    run, seen = run_tests_entry(root, "", "empty")
    if seen != [resolved]:
        problems.append(f"scripts/run-tests.sh with empty TMPDIR: child saw {seen!r}, expected {[resolved]!r}")
    return problems


def scenario_unusable(root: Path) -> list[str]:
    values = ["/nonexistent"]
    # Permission bits restrict nothing for root, so only the missing directory applies there.
    if os.geteuid() != 0:
        readonly = root / "read only"
        readonly.mkdir()
        readonly.chmod(0o555)
        values.append(str(readonly))
    problems = []
    for index, value in enumerate(values):
        shims = root / f"validator programs {index}"
        shims.mkdir()
        runs = {
            "scripts/validate-contracts.sh": (2, run_entry(
                ["bash", str(ROOT / "scripts/validate-contracts.sh")], base_env(value, shims), ROOT)),
            "scripts/run-tests.sh": (3, run_tests_entry(root, value, f"unusable {index}")[0]),
            "scripts/sync.sh": (1, run_sync(root, value, f"unusable {index}")[0]),
        }
        for entry, (expected, run) in runs.items():
            if REFUSAL.format(value) not in run.stderr.splitlines():
                problems.append(f"{entry} with TMPDIR {value!r}: missing refusal on stderr; got {run.stderr.strip()[-300:]!r}")
            if run.result_lines():
                problems.append(f"{entry} with TMPDIR {value!r}: printed result line {run.result_lines()[0]!r}")
            if run.status != expected:
                problems.append(f"{entry} with TMPDIR {value!r}: exit {run.status}, expected {expected}")
    return problems


SCENARIOS: dict[str, Callable[[Path], list[str]]] = {
    "validator-fixture": scenario_validator_fixture,
    "children-normalized": scenario_children_normalized,
    "unset-stage": scenario_unset_stage,
    "unusable": scenario_unusable,
}


def main(argv: list[str]) -> int:
    if len(argv) != 1 or argv[0] not in SCENARIOS:
        print(f"usage: physical-tmpdir.py {{{','.join(SCENARIOS)}}}", file=sys.stderr)
        return 2
    root = Path(os.path.realpath(tempfile.mkdtemp(prefix="physical tmpdir ")))
    try:
        problems = SCENARIOS[argv[0]](root)
    finally:
        for path in root.rglob("*"):
            if path.is_dir() and not path.is_symlink():
                path.chmod(0o755)
        shutil.rmtree(root, ignore_errors=True)
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
