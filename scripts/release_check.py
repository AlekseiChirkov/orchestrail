"""Collect offline checks in disposable repositories with no inherited provider settings."""
import os
from pathlib import Path
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile

COMMANDS = {
    2: ["bash scripts/validate-contracts.sh"],
    3: ["python3 -I scripts/gen-docs.py --check --root ."],
    4: ["python3 -I scripts/check-install.py"],
    5: ["python3 -I scripts/check-public-readiness.py"],
    6: ["bash scripts/check-spec-draft.sh", "python3 -I scripts/check-gen-docs.py",
        "python3 -I scripts/lint-instructions.py", "python3 -I scripts/check-lint-instructions.py",
        "python3 -I scripts/check-deploy-skills.py"],
    7: ["python3 -I tests/golden-runs.py"],
    8: ["bash scripts/validate-contracts.sh --hygiene-only --denylist <redacted>"],
}
# Git can otherwise resolve the hostname over DNS when writing temporary reflogs.
GIT = ["git", "--no-replace-objects", "-c", "user.name=Offline verification",
       "-c", "user.email=offline@example.invalid", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null",
       "-c", "core.untrackedCache=false", "-c", "gc.auto=0", "-c", "maintenance.auto=false"]
GIT_ERRORS = OSError, subprocess.CalledProcessError


def environment(scratch):
    tools = scratch / "bin"
    tools.mkdir()
    for name in ("git", "bash", "jq", "flock", "python3"):
        command = sys.executable if name == "python3" else shutil.which(name)
        if not command:
            continue
        target = tools / name
        if name == "git":
            # Some fixtures clear their environment. Git otherwise attempts a DNS
            # lookup for the reflog address, even for a purely local checkout.
            # EMAIL is a fallback only. Explicit fixture identities take priority.
            target.write_text('#!/bin/sh\nexport EMAIL="${EMAIL:-offline@example.invalid}"\n'
                              f'exec {shlex.quote(str(Path(command).absolute()))} "$@"\n')
            target.chmod(0o700)
        else:
            target.symlink_to(Path(command).absolute())
    env = dict(PATH=f"{tools}:/usr/bin:/bin", TZ="UTC", LC_ALL="C", PYTHONDONTWRITEBYTECODE="1",
               GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_OPTIONAL_LOCKS="0",
               GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="file", GIT_NO_LAZY_FETCH="1",
               GIT_NO_REPLACE_OBJECTS="1", GIT_ATTR_NOSYSTEM="1")
    for name in ("HOME", "XDG_CONFIG_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME", "TMPDIR"):
        (scratch / name).mkdir()
        env[name] = str(scratch / name)
    return env


def patterns():
    if len(sys.argv) == 3:
        return Path(sys.argv[2]).absolute()
    if "ORCHESTRAIL_HYGIENE_DENYLIST" in os.environ:
        value = os.environ["ORCHESTRAIL_HYGIENE_DENYLIST"]
        return Path(value).absolute() if value else None
    root = os.environ.get("XDG_CONFIG_HOME")
    if not root and os.environ.get("HOME"):
        root = Path(os.environ["HOME"]) / ".config"
    return Path(root).absolute() / "orchestrail/hygiene-patterns.txt" if root else None


def git(root, *args, **kwargs):
    return subprocess.check_output([*GIT, *args], cwd=root, stderr=subprocess.DEVNULL,
                                   **kwargs).decode("utf-8", "replace").strip()


def clean_tree(root, candidate):
    # Inspect each initialized submodule before status can invoke its configured filters.
    keys = git(root, "config", "--name-only", "--list").splitlines()
    if any(key.startswith(("filter.", "diff.external")) for key in keys):
        return False
    if Path(git(root, "rev-parse", "--show-toplevel")) != root:
        return False
    if git(root, "rev-parse", "--verify", "HEAD^{commit}") != candidate:
        return False
    for entry in git(root, "ls-files", "--stage", "-z").split("\0"):
        if entry.startswith("160000 "):
            info, name = entry.split("\t", 1)
            child = root / name
            if child.resolve() != child:
                return False
            if (child / ".git").exists() and not clean_tree(child, info.split()[1]):
                return False
    # Nested worktree contents were checked separately. Git still compares gitlink IDs.
    return not git(root, "status", "--porcelain=v1", "--untracked-files=all", "--ignore-submodules=dirty")


def clean(candidate):
    try:
        return clean_tree(Path.cwd(), candidate)
    except GIT_ERRORS:
        return False


def transfer(scratch, candidate):
    remote, local = "refs/remotes/origin/main", "refs/heads/main"
    names = (remote, local, "refs/tags/v1.0.0")
    listing = git(".", "for-each-ref", "--format=%(refname) %(objectname)", *names)
    # Git also lists descendants of a matching prefix. Accept only exact refs.
    refs = {name: tip for name, tip in (line.split() for line in listing.splitlines()) if name in names}
    if remote in refs:
        refs.setdefault(local, refs[remote])
    pack = scratch / "history.pack"
    with pack.open("wb") as stream:
        subprocess.run([*GIT, "pack-objects", "--stdout", "--revs"],
                       input=("\n".join([candidate, *refs.values()]) + "\n").encode(),
                       stdout=stream, stderr=subprocess.DEVNULL, check=True)
    return pack, refs


def checkout(root, candidate, pack, refs):
    root.mkdir()
    git(root, "init", "--template=", "-q", "-b", "verification")
    with pack.open("rb") as stream:
        git(root, "index-pack", "--stdin", stdin=stream)
    for name, tip in refs.items():
        git(root, "update-ref", name, tip)
    git(root, "checkout", "-q", "--detach", candidate)
    if git(root, "status", "--porcelain=v1", "--untracked-files=all"):
        raise OSError("snapshot mismatch")


def execute(root, args):
    with subprocess.Popen(args, cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL, start_new_session=True) as proc:
        try:
            return proc.wait()
        except BaseException:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGKILL)
            raise


def assess(number, root, denylist):
    if number == 7 and not (root / "tests/golden-runs.py").is_file():
        return "not-verified", "tests/golden-runs.py absent"
    if number == 8 and not (denylist and denylist.is_file() and os.access(denylist, os.R_OK)):
        return "not-verified", "pattern file unreadable"
    evidence = []
    status = "pass"
    for cmd in COMMANDS[number]:
        args = cmd.split()
        if number == 8:
            args[-1] = str(denylist)
        try:
            code = execute(root, args)
        except OSError:
            code = 127
        evidence.append(f"{cmd} (exit {code})")
        if code:
            status = "not-verified" if number == 7 and code == 3 else "fail"
    return status, ", ".join(evidence)


def collect(scratch, denylist):
    try:
        candidate = git(".", "rev-parse", "--verify", "HEAD^{commit}")
        if Path(git(".", "rev-parse", "--show-toplevel")) != Path.cwd():
            raise OSError
    except GIT_ERRORS:
        print("Usage: bash scripts/release-check.sh [--denylist FILE] at Git root", file=sys.stderr)
        return 2
    initial = clean(candidate)
    rows = {}
    try:
        pack, refs = transfer(scratch, candidate)
        for number in COMMANDS:
            root = scratch / str(number)
            try:
                checkout(root, candidate, pack, refs)
                rows[number] = assess(number, root, denylist)
            except GIT_ERRORS:
                rows[number] = ("not-verified", "snapshot unavailable")
            finally:
                shutil.rmtree(root, ignore_errors=True)
    except GIT_ERRORS:
        rows.update(dict.fromkeys(COMMANDS, ("not-verified", "snapshot unavailable")))
    rows[1] = ("pass" if clean(candidate) and initial else "fail", candidate)
    print("| Item | Status | Evidence |\n|---|---|---|")
    for number in range(1, 17):
        if number in (9, 11, 12, 13):
            row = "not-verified", "manual item; record in the candidate report"
        else:
            row = rows.get(number, ("owner-decision-pending", "owner item"))
        print(f"| RC-{number:02} | {row[0]} | {row[1]} |")
    return int(any(status != "pass" for status, _ in rows.values()))


def interrupt(signum, frame):
    raise SystemExit(128 + signum)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, interrupt)
    signal.signal(signal.SIGHUP, interrupt)
    denylist = patterns()
    with tempfile.TemporaryDirectory(prefix="release-", dir="/tmp") as directory:
        scratch = Path(directory).resolve()
        env = environment(scratch)
        os.environ.clear()
        os.environ.update(env)
        sys.exit(collect(scratch, denylist))
