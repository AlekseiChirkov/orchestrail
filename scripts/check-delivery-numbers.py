#!/usr/bin/env python3
"""Reserve numbers for specifications, decisions and bugfixes between real processes, and find collisions."""

from __future__ import annotations

from collections.abc import Callable
import fcntl
import importlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import signal
import stat
import subprocess
import sys
from types import ModuleType
from typing import Any
import unittest
from unittest.mock import patch

from delivery_state import Blocked


def fixture_module(name: str, file: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(file))
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


WORKSPACE = fixture_module("workspace_fixture", "check-delivery-workspace.py")
LOCKS = WORKSPACE.LOCKS
SESSION, SPEC, OTHER, LIMIT = WORKSPACE.SESSION, WORKSPACE.SPEC, WORKSPACE.OTHER, WORKSPACE.LIMIT
git, write, tree, checkout_state = WORKSPACE.git, WORKSPACE.write, WORKSPACE.tree, WORKSPACE.checkout_state

KINDS = ("spec", "adr", "bugfix")
WIDTH = {"spec": 3, "adr": 4, "bugfix": 3}
ENTRY_FIELDS = {"number", "slug", "worktree", "reserved_at"}
# Every directory on the way to numbered entries, with the entry below it: its kind and whether it is completed.
TREES = ((".ai", "spec", False), (".ai/specs", "spec", False), (".ai/specs/completed", "spec", True),
         (".ai/adr", "adr", False), (".ai/tasks", "bugfix", False), (".ai/tasks/todo", "bugfix", False),
         (".ai/tasks/completed", "bugfix", True))
STATE_DIRECTORIES = ("orchestrail-allocations", "orchestrail-locks", "orchestrail-delivery")

# Kills the session before or after it replaces the reservation file.
KILLED = """
import os, runpy, signal, sys
from pathlib import Path
moment = sys.argv[1]
sys.argv = sys.argv[2:]
sys.path.insert(0, str(Path(sys.argv[0]).parent))
replace = os.replace
def stop(source, target, **options):
    if "orchestrail-allocations" not in str(target):
        return replace(source, target, **options)
    if moment == "after":
        replace(source, target, **options)
    os.kill(os.getpid(), signal.SIGKILL)
os.replace = stop
runpy.run_path(sys.argv[0], run_name="__main__")
"""

# Runs a session with a shorter wait for the allocation lock.
IMPATIENT = """
import runpy, sys
from pathlib import Path
sys.argv = sys.argv[1:]
sys.path.insert(0, str(Path(sys.argv[0]).parent))
import delivery_locks
delivery_locks.ALLOCATION_SECONDS = 0.3
runpy.run_path(sys.argv[0], run_name="__main__")
"""

# Owns the allocation lock for a specification until its input ends.
HOLDER = """
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from delivery_locks import SessionLocks
with SessionLocks([(Path(sys.argv[2]), Path(sys.argv[3]))], spec=sys.argv[4]) as locks, locks.allocation():
    print("held", flush=True)
    sys.stdin.read()
"""


def numbered(kind: str, name: str, *, completed: bool = False) -> str:
    """Return a file that gives one entry of a kind its name."""
    if kind == "adr":
        return f".ai/adr/{name}.md"
    if kind == "spec":
        return f".ai/specs/{'completed/' if completed else ''}{name}.md"
    return f".ai/tasks/{'completed' if completed else 'todo'}/{name}/state.md"


class NumberFixture(WORKSPACE.WorkspaceFixture):
    """The workspace fixture, whose files carry no number yet."""

    def setUp(self) -> None:
        super().setUp()
        self.allocations = self.common / "orchestrail-allocations"

    @staticmethod
    def allocation(kind: str, root: Path, slug: str = "example") -> list[str]:
        return ["--allocate", kind, "--root", str(root), "--slug", slug]

    def reserve(self, kind: str, slug: str = "example", *, root: Path | None = None) -> str:
        """Reserve one number and return it as the reply spells it."""
        status, replies = self.run_session(self.allocation(kind, root or self.main, slug))
        self.assertEqual((status, len(replies), replies[0]["ok"]), (0, 1, True), replies)
        self.assertEqual(set(replies[0]), {"ok", "number"})
        self.assertIsInstance(replies[0]["number"], str)
        return replies[0]["number"]

    def entries(self, kind: str) -> list[dict[str, Any]]:
        path = self.allocations / f"{kind}.json"
        return json.loads(path.read_text())["entries"] if path.exists() else []

    def commit(self, start: str, files: dict[str, str], *removed: str) -> str:
        """Commit on top of a commit in the repository of the author, without a branch."""
        git(self.author, "switch", "-q", "--detach", start)
        for relative in removed:
            git(self.author, "rm", "-rq", "--", relative)
        for relative, content in files.items():
            write(self.author, relative, content)
            git(self.author, "add", "-f", "--", relative)
        git(self.author, "commit", "-q", "--allow-empty", "-m", "Change numbered files")
        return git(self.author, "rev-parse", "HEAD")

    def publish(self, commit: str, reference: str) -> None:
        """Give the main repository a commit of the author under one reference."""
        git(self.author, "push", "-q", str(self.main), f"{commit}:{reference}")

    def module(self) -> Any:
        self.assertIsNotNone(importlib.util.find_spec("delivery_numbers"), "the number module is missing")
        return importlib.import_module("delivery_numbers")

    @staticmethod
    def remove_object(root: Path, name: str) -> Callable[[], None]:
        """Remove one loose object, and return the step that puts it back."""
        identity = git(root, "rev-parse", name)
        path = root / ".git/objects" / identity[:2] / identity[2:]
        content = path.read_bytes()
        path.unlink()
        return lambda: None if path.write_bytes(content) else None

    def common_state(self) -> dict[str, Any]:
        """The shared Git directory without the files that sessions keep there."""
        return tree(self.common, *STATE_DIRECTORIES)


class ReservationTests(NumberFixture):
    """Which number a reservation gets, and what it stores."""

    def test_simultaneous_reservations_get_different_numbers_above_every_known_number(self) -> None:
        linked = self.linked("linked")
        waiting = write(self.base, "waiting.py", LOCKS.WAITING)
        directory = self.common / "orchestrail-locks"
        directory.mkdir(mode=0o700)
        lock = directory / "allocation.lock"
        lock.touch(mode=0o600)
        for kind in KINDS:
            with self.subTest(kind=kind):
                write(linked, numbered(kind, "041-known"), "# Known\n")
                processes, markers = [], [self.base / f"waits-{kind}-{index}" for index in range(4)]
                with lock.open("rb") as holder:
                    fcntl.flock(holder, fcntl.LOCK_EX)
                    try:
                        for index, marker in enumerate(markers):
                            arguments = self.allocation(kind, linked if index % 2 else self.main, f"run-{index}")
                            processes.append(subprocess.Popen(
                                [sys.executable, "-B", str(waiting), str(marker), str(SESSION), *arguments],
                                text=True, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE))
                        for marker, process in zip(markers, processes, strict=True):
                            LOCKS.DispatchLedgerTests.await_signal(marker, process)
                        # Every session has to decide after its wait, or all of them choose one number.
                        fcntl.flock(holder, fcntl.LOCK_UN)
                        numbers = []
                        for process in processes:
                            output, errors = process.communicate(timeout=LIMIT)
                            self.assertEqual(process.returncode, 0, output + errors)
                            numbers.append(json.loads(output)["number"])
                    finally:
                        for process in processes:
                            if process.poll() is None:
                                process.kill()
                                process.communicate()
                self.assertTrue(all(marker.exists() for marker in markers), "a session did not wait for the lock")
                self.assertEqual(sorted(int(number) for number in numbers), [42, 43, 44, 45])
                self.assertEqual(sorted(row["number"] for row in self.entries(kind)), [42, 43, 44, 45])

    def test_a_reservation_exceeds_the_numbers_of_every_source(self) -> None:
        linked = self.linked("linked")

        def untracked(root: Path) -> Callable[[str, str], None]:
            return lambda kind, name: None if write(root, numbered(kind, name), "# Known\n") else None

        def finished(kind: str, name: str) -> None:
            write(self.main, numbered(kind, name, completed=True), "# Known\n")

        def branch(namespace: str) -> Callable[[str, str], None]:
            def push(kind: str, name: str) -> None:
                commit = self.commit(self.stale, {numbered(kind, name): "# Known\n"})
                self.publish(commit, f"refs/{namespace}/{kind}-{name}")
            return push

        def ignored(kind: str, name: str) -> None:
            self.exclude.write_text(".ai/\n")
            write(linked, numbered(kind, name), "# Known\n")

        def reserved(kind: str, name: str) -> None:
            # Nothing but the reservation itself holds this number.
            self.reserve(kind)

        sources = (("the main checkout", untracked(self.main)), ("a completed entry", finished),
                   ("an untracked file of another worktree", untracked(linked)),
                   ("a local branch", branch("heads")), ("an origin branch", branch("remotes/origin")),
                   ("an ignored file of another worktree", ignored), ("an earlier reservation", reserved))
        for kind in KINDS:
            highest = 0
            for label, place in sources:
                with self.subTest(kind=kind, source=label):
                    highest = highest + 1 if place is reserved else highest + 10
                    place(kind, f"{highest:0{WIDTH[kind]}d}-known")
                    self.assertEqual(int(self.reserve(kind)), highest + 1)
                highest += 1

    def test_a_reservation_counts_the_commits_of_a_missing_worktree(self) -> None:
        for index, kind in enumerate(KINDS):
            with self.subTest(kind=kind):
                named = self.commit(self.stale, {numbered(kind, "020-named"): "# Known\n"})
                self.publish(named, f"refs/heads/named-{kind}")
                first, second = self.base / f"named-{index}", self.base / f"detached-{index}"
                git(self.main, "worktree", "add", "-q", str(first), f"named-{kind}")
                shutil.rmtree(first)
                self.assertEqual(int(self.reserve(kind)), 21)
                detached = self.commit(self.stale, {numbered(kind, "030-detached"): "# Known\n"})
                self.publish(detached, f"refs/fixture/{kind}")
                git(self.main, "worktree", "add", "-q", "--detach", str(second), detached)
                git(self.main, "update-ref", "-d", f"refs/fixture/{kind}")
                shutil.rmtree(second)
                before = git(self.main, "worktree", "list", "--porcelain")
                self.assertEqual(int(self.reserve(kind)), 31)
                self.assertEqual(git(self.main, "worktree", "list", "--porcelain"), before)

    def test_a_directory_that_cannot_be_listed_stops_the_reservation(self) -> None:
        if os.geteuid() == 0:
            self.skipTest("the superuser can list every directory")
        linked = self.linked("linked")
        for kind in KINDS:
            with self.subTest(kind=kind):
                path = (linked / numbered(kind, "050-hidden")).parent
                path = path.parent if kind == "bugfix" else path
                write(linked, numbered(kind, "050-hidden"), "# Known\n")
                mode = stat.S_IMODE(path.stat().st_mode)
                path.chmod(0)
                try:
                    status, replies = self.run_session(self.allocation(kind, self.main))
                finally:
                    path.chmod(mode)
                self.assertEqual((status, replies[0]["ok"]), (1, False), replies)
                self.assertIn(str(path), replies[0]["error"])
                self.assertEqual(self.entries(kind), [])
                self.assertEqual(int(self.reserve(kind)), 51)

    def test_numbers_are_padded_by_kind_and_grow_past_their_width(self) -> None:
        for kind, first, steps in (("spec", "001", (("998", "999", "1000"),)),
                                   ("adr", "0001", (("0998", "0999", "1000"), ("9998", "9999", "10000"))),
                                   ("bugfix", "001", (("998", "999", "1000"),))):
            with self.subTest(kind=kind):
                self.assertEqual(self.reserve(kind), first)
                for known, *following in steps:
                    write(self.main, numbered(kind, f"{known}-known"), "# Known\n")
                    self.assertEqual([self.reserve(kind), self.reserve(kind)], following)
                write(self.main, numbered(kind, "12000-known"), "# Known\n")
                self.assertEqual(self.reserve(kind), "12001")

    def test_only_the_names_of_a_kind_give_it_a_number(self) -> None:
        counted = {
            "spec": ((".ai/specs/7-short.md", 7), (".ai/specs/completed/0012-wide.md", 12)),
            "adr": ((".ai/adr/7-short.md", 7), (".ai/adr/0012-task-06-1-title.md", 12)),
            "bugfix": ((".ai/tasks/todo/7-short/state.md", 7), (".ai/tasks/todo/task-012-earlier/state.md", 12),
                       (".ai/tasks/completed/fix-15-earlier/state.md", 15),
                       (".ai/tasks/todo/019-phase-p2/plan.md", 19)),
        }
        other = {
            "spec": (".ai/specs/README.md", ".ai/specs/draft-51.md", ".ai/specs/052-notes.txt",
                     ".ai/specs/053-directory/notes.md"),
            "adr": (".ai/adr/index.md", ".ai/adr/draft-51.md", ".ai/adr/0052-notes.txt"),
            "bugfix": (".ai/tasks/todo/OPS_51/state.md", ".ai/tasks/todo/052-notes.md",
                       ".ai/tasks/completed/earlier-task-053/state.md"),
        }
        for kind in KINDS:
            with self.subTest(kind=kind):
                for path in other[kind]:
                    write(self.main, path, "# Other\n")
                self.assertEqual(int(self.reserve(kind)), 1)
                for path, number in counted[kind]:
                    write(self.main, path, "# Known\n")
                    self.assertEqual(int(self.reserve(kind)), number + 1, path)

    def test_a_date_in_a_name_is_no_number(self) -> None:
        dated = {"spec": (".ai/specs/2026-12-26-idea.md", ".ai/specs/completed/2025-01-31.md"),
                 "adr": (".ai/adr/2026-12-26-idea.md", ".ai/adr/2025-01-31.md"),
                 "bugfix": (".ai/tasks/todo/2026-12-26-idea/state.md", ".ai/tasks/completed/2025-01-31/state.md")}
        # These names begin with a number that no year or month explains.
        counted = {"spec": (".ai/specs/2026-idea.md", 2026), "adr": (".ai/adr/0012-10-12-title.md", 12),
                   "bugfix": (".ai/tasks/todo/2026-13-26-idea/state.md", 2026)}
        for kind in KINDS:
            with self.subTest(kind=kind):
                for path in dated[kind]:
                    write(self.main, path, "# Dated\n")
                commit = self.commit(self.stale, {path: "# Dated\n" for path in dated[kind]})
                self.publish(commit, f"refs/heads/dated-{kind}")
                self.assertEqual(int(self.reserve(kind)), 1)
                path, number = counted[kind]
                write(self.main, path, "# Known\n")
                self.assertEqual(int(self.reserve(kind)), number + 1)

    def test_a_slug_that_turns_its_number_into_a_date_is_refused(self) -> None:
        write(self.main, ".ai/adr/2025-known.md", "# Known\n")
        status, replies = self.run_session(self.allocation("adr", self.main, "12-26-idea"))
        self.assertEqual((status, len(replies), replies[0]["ok"]), (1, 1, False), replies)
        self.assertIn("slug", replies[0]["error"])
        self.assertEqual((self.entries("adr"), self.reserve("adr")), ([], "2026"))

    def test_names_with_any_bytes_keep_their_numbers(self) -> None:
        blob = git(self.main, "rev-parse", f"HEAD:{SPEC}")
        for kind in KINDS:
            for index, name in enumerate((b"%d-caf\xe9", b"%d-line\nbreak", b"%d-tab\t\"quote\"")):
                with self.subTest(kind=kind, name=name):
                    number = 20 + 10 * index
                    path = os.fsencode(numbered(kind, "@")).replace(b"@", name % number)
                    environment = {**os.environ, "GIT_INDEX_FILE": str(self.base / f"index-{kind}-{index}")}
                    subprocess.run(["git", "-C", str(self.main), "update-index", "-z", "--index-info"], check=True,
                                   env=environment, input=b"100644 " + blob.encode() + b"\t" + path + b"\0")
                    listing = subprocess.check_output(["git", "-C", str(self.main), "write-tree"], env=environment)
                    commit = git(self.main, "commit-tree", "-m", "Add a name", listing.decode().strip())
                    git(self.main, "update-ref", f"refs/heads/{kind}-{index}", commit)
                    self.assertEqual(int(self.reserve(kind)), number + 1)

    def test_a_file_name_that_is_no_text_keeps_its_number(self) -> None:
        for kind in KINDS:
            with self.subTest(kind=kind):
                path = os.fsencode(self.main / numbered(kind, "@")).replace(b"@", b"020-caf\xe9")
                try:
                    os.makedirs(os.path.dirname(path), exist_ok=True)
                    with open(path, "wb"):
                        pass
                except OSError:
                    self.skipTest("this volume stores only names that are text")
                self.assertEqual(int(self.reserve(kind)), 21)

    def test_a_reservation_is_stored_privately_beside_the_earlier_ones(self) -> None:
        linked = self.linked("linked")
        self.assertEqual(self.reserve("spec", "first-change"), "001")
        path = self.allocations / "spec.json"
        self.assertEqual((stat.S_IMODE(self.allocations.stat().st_mode), stat.S_IMODE(path.stat().st_mode)),
                         (0o700, 0o600))
        first = self.entries("spec")
        # A second request for one slug is another run, so it never gets the first number.
        self.assertEqual(self.reserve("spec", "first-change", root=linked / ".ai/specs"), "002")
        value = json.loads(path.read_text())
        self.assertEqual((set(value), value["schema_version"]), ({"schema_version", "entries"}, 1))
        self.assertEqual(value["entries"][:1], first)
        self.assertEqual([(row["number"], row["slug"], row["worktree"]) for row in value["entries"]],
                         [(1, "first-change", str(self.main)), (2, "first-change", str(linked))])
        for row in value["entries"]:
            self.assertEqual(set(row), ENTRY_FIELDS)
            self.assertTrue(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", row["reserved_at"]), row)
        self.assertEqual([entry.name for entry in self.allocations.iterdir()], ["spec.json"])

    def test_a_session_killed_during_its_reservation_frees_the_lock_and_keeps_a_stored_number(self) -> None:
        script = write(self.base, "killed.py", KILLED)
        for kind in KINDS:
            for moment, following in (("before", 1), ("after", 3)):
                with self.subTest(kind=kind, killed=moment):
                    result = subprocess.run(
                        [sys.executable, "-B", str(script), moment, str(SESSION), *self.allocation(kind, self.main)],
                        stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=LIMIT)
                    self.assertEqual((result.returncode, result.stdout), (-signal.SIGKILL, ""), result.stderr)
                    # No file was created for the number of the killed session, which leaves a gap.
                    self.assertEqual(int(self.reserve(kind)), following)


class CheckoutTests(NumberFixture):
    """Checkouts that Git lists under another path than their own."""

    def submodule(self, label: str) -> tuple[Path, Path]:
        """Return the checkout of a submodule and its Git directory."""
        outer = self.base / f"outer-{label}"
        git(self.base, "init", "-q", "-b", "main", str(outer))
        git(outer, "-c", "protocol.file.allow=always", "submodule", "--quiet", "add", str(self.origin), "inner")
        return outer / "inner", outer / ".git/modules/inner"

    def separate(self, label: str) -> tuple[Path, Path]:
        """Return a checkout that only a file connects to its Git directory, and that directory."""
        checkout, store = self.base / f"checkout-{label}", self.base / f"store-{label}"
        git(self.base, "clone", "-q", f"--separate-git-dir={store}", str(self.origin), str(checkout))
        return checkout, store

    def beside(self, checkout: Path) -> Path:
        """Return a linked worktree of a checkout."""
        path = checkout.with_name(f"{checkout.name}-linked")
        git(checkout, "worktree", "add", "-q", "--no-track", "-b", "linked", str(path))
        return path

    def moved(self, label: str) -> Path:
        """Return a linked worktree whose directory was moved without Git."""
        path = self.base / f"moved-{label}"
        self.linked(label).rename(path)
        return path

    def test_the_asking_checkout_is_listed_under_any_path_that_git_reports(self) -> None:
        for kind in KINDS:
            for label, prepare in (("a submodule", lambda name: self.submodule(name)[0]),
                                   ("a separate Git directory", lambda name: self.separate(name)[0]),
                                   ("a moved linked worktree", self.moved)):
                with self.subTest(kind=kind, checkout=label):
                    root = prepare(f"{kind}-{label.split()[1]}")
                    write(root, numbered(kind, "006-draft"), "# Draft\n")
                    self.assertEqual(int(self.reserve(kind, root=root)), 7)

    def test_the_main_checkout_of_a_submodule_is_listed_for_its_linked_worktree(self) -> None:
        for label in ("shared", "worktree"):
            with self.subTest(configuration=label):
                checkout, store = self.submodule(label)
                if label == "worktree":
                    # Git moves the setting to this file when worktrees get settings of their own.
                    git(checkout, "config", "extensions.worktreeConfig", "true")
                    git(checkout, "config", "--worktree", "core.worktree", str(checkout))
                    git(checkout, "config", "--file", str(store / "config"), "--unset", "core.worktree")
                linked = self.beside(checkout)
                for kind in KINDS:
                    write(checkout, numbered(kind, "006-draft"), "# Draft\n")
                    self.assertEqual(int(self.reserve(kind, root=linked)), 7)

    def test_a_configured_main_checkout_is_listed_for_a_separate_git_directory(self) -> None:
        checkout, _ = self.separate("configured")
        git(checkout, "config", "core.worktree", str(checkout))
        linked = self.beside(checkout)
        write(checkout, numbered("spec", "006-draft"), "# Draft\n")
        self.assertEqual(int(self.reserve("spec", root=linked)), 7)

    def test_a_main_checkout_that_cannot_be_located_stops_the_reservation(self) -> None:
        checkout, store = self.separate("unknown")
        linked = self.beside(checkout)
        write(checkout, numbered("spec", "006-draft"), "# Draft\n")
        status, replies = self.run_session(self.allocation("spec", linked))
        self.assertEqual((status, len(replies), replies[0]["ok"]), (1, 1, False), replies)
        # The next step is a reservation from the main checkout, because nothing else knows its path.
        for part in (str(store), "from the main checkout"):
            self.assertIn(part, replies[0]["error"])
        self.assertFalse((store / "orchestrail-allocations").exists())
        self.assertEqual(int(self.reserve("spec", root=checkout)), 7)

    def test_a_configured_checkout_that_is_not_one_of_the_repository_stops_the_reservation(self) -> None:
        plain = self.base / "plain"
        plain.mkdir()
        for label, foreign in (("another repository", self.main), ("no repository", plain)):
            with self.subTest(path=label):
                checkout, store = self.separate(label.split()[0])
                linked = self.beside(checkout)
                git(linked, "config", "core.worktree", str(foreign))
                write(foreign, numbered("spec", "020-foreign"), "# Foreign\n")
                status, replies = self.run_session(self.allocation("spec", linked))
                self.assertEqual((status, len(replies), replies[0]["ok"]), (1, 1, False), replies)
                for part in (str(foreign), str(store), "core.worktree"):
                    self.assertIn(part, replies[0]["error"])
                self.assertFalse((store / "orchestrail-allocations").exists())

    def test_a_configured_main_checkout_that_is_gone_stops_nothing(self) -> None:
        for label, path in (("absolute", str(self.base / "gone")), ("nested", str(self.base / "gone/deep/down")),
                            ("relative", "../gone/deep")):
            with self.subTest(path=label):
                checkout, _ = self.separate(label)
                linked = self.beside(checkout)
                git(linked, "config", "core.worktree", path)
                write(linked, numbered("spec", "006-draft"), "# Draft\n")
                self.assertEqual(int(self.reserve("spec", root=linked)), 7)

    def test_a_separate_git_directory_with_the_usual_name_is_read_where_git_knows_its_checkout(self) -> None:
        checkout, holder = self.base / "usual", self.base / "holder"
        holder.mkdir()
        git(self.base, "clone", "-q", f"--separate-git-dir={holder / '.git'}", str(self.origin), str(checkout))
        write(checkout, numbered("spec", "006-draft"), "# Draft\n")
        self.assertEqual(int(self.reserve("spec", root=checkout)), 7)
        write(checkout, numbered("adr", "0006-draft"), "# Draft\n")
        linked = self.beside(checkout)
        git(linked, "config", "core.worktree", str(checkout))
        self.assertEqual(int(self.reserve("adr", root=linked)), 7)

    def test_a_bare_main_repository_stops_nothing(self) -> None:
        for label in ("plain.git", "hub/.git"):
            with self.subTest(repository=label):
                bare = self.base / label
                git(self.base, "clone", "-q", "--bare", str(self.origin), str(bare))
                linked = self.base / f"linked-{label.split('/')[0]}"
                git(bare, "worktree", "add", "-q", "-b", "linked", str(linked))
                write(linked, numbered("spec", "006-draft"), "# Draft\n")
                self.assertEqual(int(self.reserve("spec", root=linked)), 7)

    def test_the_commit_of_a_checkout_that_is_gone_still_counts(self) -> None:
        with self.subTest(checkout="the main checkout of a submodule"):
            checkout, _ = self.submodule("gone")
            linked = self.beside(checkout)
            commit = self.commit(self.live, {numbered("spec", "020-known"): "# Known\n"})
            git(self.author, "push", "-q", str(checkout), f"{commit}:refs/fixture/numbered")
            git(checkout, "switch", "-q", "--detach", commit)
            git(checkout, "update-ref", "-d", "refs/fixture/numbered")
            shutil.rmtree(checkout)
            self.assertEqual(int(self.reserve("spec", root=linked)), 21)
        with self.subTest(checkout="a moved worktree, asked from another checkout"):
            # Git records only the old path, so nothing tells this worktree from a deleted one.
            commit = self.commit(self.stale, {numbered("spec", "020-known"): "# Known\n"})
            self.publish(commit, "refs/heads/numbered")
            path = self.base / "before"
            git(self.main, "worktree", "add", "-q", "--detach", str(path), commit)
            git(self.main, "update-ref", "-d", "refs/heads/numbered")
            path.rename(self.base / "after")
            self.assertEqual(int(self.reserve("spec")), 21)


class RefusalTests(NumberFixture):
    """What stops a reservation, and that a refused one stores nothing."""

    def stopped(self, kind: str, *named: str) -> None:
        """Expect one refusal that leaves every reservation file as it is."""
        def state() -> object:
            return self.allocations.lstat().st_mode, tree(self.allocations) if os.access(self.allocations, 7) else None

        before = state()
        status, replies = self.run_session(self.allocation(kind, self.main))
        self.assertEqual((status, len(replies), replies[0]["ok"]), (1, 1, False), replies)
        for name in named:
            self.assertIn(name, replies[0]["error"])
        self.assertEqual(state(), before)

    def test_a_damaged_reservation_file_is_refused_and_never_replaced(self) -> None:
        entry = {"number": 5, "slug": "known", "worktree": str(self.main), "reserved_at": "2026-01-01T00:00:00Z"}

        def stored(*entries: object, **changed: object) -> str:
            return json.dumps({"schema_version": 1, "entries": list(entries), **changed})

        contents = {
            "empty": "", "not JSON": "{broken", "not an object": "[]", "no entries": '{"schema_version": 1}',
            "another version": stored(entry, schema_version=2), "a Boolean version": stored(entry, schema_version=True),
            "an unknown field": stored(entry, comment="x"), "entries of another type": stored(entries={}),
            "an entry of another type": stored(entry, 6), "a missing field": stored({"number": 5, "slug": "known"}),
            "an unknown field of an entry": stored({**entry, "comment": "x"}),
            "a number as text": stored({**entry, "number": "005"}),
            "a Boolean number": stored({**entry, "number": True}),
            "zero": stored({**entry, "number": 0}), "a slug of another type": stored({**entry, "slug": None}),
            "a relative worktree": stored({**entry, "worktree": "main"}),
            "another time format": stored({**entry, "reserved_at": "yesterday"}),
        }
        self.allocations.mkdir(mode=0o700)
        path = self.allocations / "spec.json"
        path.touch(mode=0o600)
        for label, content in contents.items():
            with self.subTest(content=label):
                path.write_text(content)
                self.stopped("spec", "spec.json")
        with self.subTest(content="not UTF-8"):
            path.write_bytes(b"\xff\xfe")
            self.stopped("spec", "spec.json")
        # Each kind has its own file.
        self.assertEqual(self.reserve("adr"), "0001")
        path.write_text(stored(entry))
        self.assertEqual(self.reserve("spec"), "006")

    def test_a_reservation_file_that_is_not_private_is_refused(self) -> None:
        self.assertEqual(self.reserve("spec"), "001")
        path, foreign = self.allocations / "spec.json", self.base / "foreign.json"
        content = path.read_bytes()

        def link() -> None:
            foreign.write_bytes(content)
            foreign.chmod(0o600)
            path.symlink_to(foreign)

        def readable() -> None:
            path.write_bytes(content)
            path.chmod(0o644)

        for label, prepare in (("a symbolic link", link), ("a directory", path.mkdir),
                               ("a pipe", lambda: os.mkfifo(path, 0o600)), ("readable by others", readable)):
            with self.subTest(file=label):
                path.unlink()
                prepare()
                self.stopped("spec")
                if path.is_dir():
                    path.rmdir()
                    path.touch()
        self.assertEqual(foreign.read_bytes(), content)

    def test_a_reservation_directory_that_is_not_private_is_refused(self) -> None:
        self.assertEqual(self.reserve("spec"), "001")
        moved = self.base / "moved"
        with self.subTest(directory="readable by others"):
            self.allocations.chmod(0o755)
            self.stopped("spec")
            self.allocations.chmod(0o700)
        with self.subTest(directory="a symbolic link"):
            self.allocations.rename(moved)
            self.allocations.symlink_to(moved)
            before = tree(moved)
            self.stopped("spec")
            self.assertEqual(tree(moved), before)

    def test_an_unusable_slug_is_refused_before_a_write(self) -> None:
        slugs = ("", " ", ".", "..", "../outside", "a/b", "/absolute", "a b", "Upper", "under_score", "-leading",
                 "trailing-", "two--dashes", "line\nbreak", "ends\n", "caf\u00e9", "dotted.name", "x" * 300)
        for slug in slugs:
            with self.subTest(slug=slug[:20]):
                status, replies = self.run_session(
                    ["--allocate", "spec", "--root", str(self.main), f"--slug={slug}"])
                self.assertEqual((status, len(replies), replies[0]["ok"]), (1, 1, False), replies)
                self.assertIn("slug", replies[0]["error"])
                self.assertEqual([name for name in STATE_DIRECTORIES if (self.common / name).exists()], [])
        self.assertEqual(self.reserve("spec", "oauth-2-login"), "001")

    def test_an_incomplete_or_mixed_request_is_a_usage_error_before_a_write(self) -> None:
        # The accepted request differs from each refused one in a single part.
        accepted = self.allocation("spec", self.main)
        requests = {
            "an unknown kind": self.allocation("task", self.main), "an empty kind": self.allocation("", self.main),
            "no slug": accepted[:-2], "a slug alone": accepted[2:], "a specification": [*accepted, "--spec", SPEC],
            "a standalone session": [*accepted, "--standalone"], "a listing": [*accepted, "--locks"],
            "an inspection": [*accepted, "--inspect"], "a base": [*accepted, "--base", "main"],
            "a provisioning": [*accepted, "--provision", "--spec", SPEC, "--base", "main"],
        }
        for label, arguments in requests.items():
            with self.subTest(request=label):
                result = subprocess.run([sys.executable, "-B", str(SESSION), *arguments], stdin=subprocess.DEVNULL,
                                        capture_output=True, text=True, timeout=LIMIT)
                self.assertEqual((result.returncode, result.stdout), (2, ""), result.stderr)
                self.assertEqual([name for name in STATE_DIRECTORIES if (self.common / name).exists()], [])
        self.assertEqual(self.reserve("spec"), "001")

    def test_every_given_option_is_a_usage_error_beside_a_reservation(self) -> None:
        for option, value in (("--repository-id", "0"), ("--spec", ""), ("--base", ""), ("--origin", ""),
                              ("--target-tip", ""), ("--recover", ""), ("--run", ""), ("--repo", ""),
                              ("--recreate", "")):
            with self.subTest(option=option):
                before = self.entries("spec")
                result = subprocess.run(
                    [sys.executable, "-B", str(SESSION), *self.allocation("spec", self.main), option, value],
                    stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=LIMIT)
                self.assertEqual((result.returncode, result.stdout), (2, ""), result.stderr)
                self.assertEqual(self.entries("spec"), before)

    def test_a_reservation_file_never_grows_past_its_read_limit(self) -> None:
        module, path = self.module(), self.allocations / "spec.json"

        def refused(limit: int) -> None:
            before = tree(self.allocations)
            # The limit is an attribute of the module, so no test needs a file of its real size.
            with patch.object(module, "RESERVATION_LIMIT", limit, create=True), self.assertRaises(Blocked) as raised:
                module.allocate(self.main, "spec", "example")
            message = str(raised.exception)
            for part in (str(path), str(limit)):
                self.assertIn(part, message)
            self.assertNotIn("damaged", message)
            self.assertEqual(tree(self.allocations), before)

        sizes = []
        for _ in range(2):
            self.reserve("spec")
            sizes.append(path.stat().st_size)
        # Every entry of this test has one length.
        following = 2 * sizes[1] - sizes[0]
        with self.subTest(file="one byte too small for the next entry"):
            refused(following - 1)
        with self.subTest(file="full"):
            refused(sizes[1])
        with self.subTest(file="over the limit already"):
            refused(sizes[1] - 1)
        with self.subTest(file="room for exactly one entry"):
            known = max(entry["number"] for entry in self.entries("spec"))
            with patch.object(module, "RESERVATION_LIMIT", path.stat().st_size + following - sizes[1], create=True):
                self.assertEqual(int(module.allocate(self.main, "spec", "example")), known + 1)

    def test_a_missing_directory_object_stops_the_reservation(self) -> None:
        for index, (directory, kind, completed) in enumerate(TREES):
            with self.subTest(directory=directory):
                name = numbered(kind, f"{20 + index:03d}-hidden", completed=completed)
                commit, reference = self.commit(self.stale, {name: "# Known\n"}), f"refs/heads/broken-{index}"
                self.publish(commit, reference)
                before = self.entries(kind)
                stored = self.remove_object(self.main, f"{commit}:{directory}")
                try:
                    status, replies = self.run_session(self.allocation(kind, self.main))
                finally:
                    stored()
                self.assertEqual((status, len(replies), replies[0]["ok"]), (1, 1, False), replies)
                self.assertIn(reference, replies[0]["error"])
                self.assertEqual(self.entries(kind), before)

    def test_a_root_outside_a_repository_is_refused(self) -> None:
        directory = self.base / "plain"
        directory.mkdir()
        status, replies = self.run_session(self.allocation("spec", directory))
        self.assertEqual((status, len(replies), replies[0]["ok"]), (1, 1, False), replies)
        self.assertEqual(list(directory.iterdir()), [])

    def test_a_busy_allocation_lock_is_reported_with_its_holder_after_the_limit(self) -> None:
        linked = self.linked("linked")
        script = write(self.base, "impatient.py", IMPATIENT)
        self.assertEqual(LOCKS.LockFixture.lock_module(self).ALLOCATION_SECONDS, 30)
        with subprocess.Popen([sys.executable, "-B", "-c", HOLDER, str(SESSION.parent), str(linked), str(self.common),
                               SPEC], text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as holder:
            try:
                self.assertEqual(holder.stdout.readline(), "held\n")
                status, replies = self.run_session([str(SESSION), *self.allocation("spec", self.main)], script=script)
                self.assertEqual((status, len(replies), replies[0]["ok"]), (1, 1, False), replies)
                self.assertEqual(replies[0].get("code"), "allocation-busy")
                self.assert_holder(replies[0], "allocation", holder.pid, SPEC, linked)
                self.assertEqual(self.entries("spec"), [])
                self.assertIsNone(holder.poll())
            finally:
                holder.kill()
        self.assertEqual(self.reserve("spec"), "001")

    def test_a_session_of_an_earlier_version_stops_a_reservation(self) -> None:
        self.records.mkdir(mode=0o700)
        gate = self.records / "lock"
        gate.touch(mode=0o600)
        with gate.open("rb") as holder:
            fcntl.flock(holder, fcntl.LOCK_EX)
            self.refused(self.allocation("spec", self.main), "legacy-session-active")
        self.assertEqual(self.entries("spec"), [])
        self.assertEqual(self.reserve("spec"), "001")


class NeighbourTests(NumberFixture):
    """A reservation beside other work in the repository."""

    def test_a_reservation_succeeds_beside_open_sessions_and_changes_no_checkout(self) -> None:
        linked = self.linked("linked")
        write(self.main, "notes.txt", "staged\n")
        git(self.main, "add", "--", "notes.txt")
        write(self.main, "product.txt", "unstaged\n")
        write(self.main, "scratch/untracked.txt", "untracked\n")
        locks = self.common / "orchestrail-locks"

        def descriptions() -> dict[str, bytes]:
            return {path.name: path.read_bytes() for path in locks.iterdir() if path.name != "allocation.lock"}

        def state() -> object:
            return (self.repository_state(), checkout_state(self.main), checkout_state(linked), self.common_state(),
                    descriptions())

        with (self.open_session(self.standalone(self.main, "--spec", OTHER)) as same,
              self.open_session(self.delivery(linked)) as another):
            before = state()
            numbers = [self.reserve(kind, root=root) for kind in KINDS for root in (self.main, linked)]
            self.assertEqual([int(number) for number in numbers], [1, 2] * len(KINDS))
            self.assertEqual(state(), before)
            self.assertEqual((same.poll(), another.poll()), (None, None))

    def test_a_damaged_delivery_record_does_not_stop_a_reservation(self) -> None:
        self.records.mkdir(mode=0o700)
        damaged = self.records / f"{'a' * 64}.json"
        damaged.write_text("{broken")
        self.assertEqual(self.reserve("spec"), "001")
        self.assertEqual(damaged.read_text(), "{broken")


class CollisionTests(NumberFixture):
    """Numbers that a stack adds and that its live base holds under another name."""

    def found(self, point: str, head: str, live: str) -> list[tuple[str, int, str, str]]:
        """Return the kind, the number, the added entry and the entry of the base for each collision."""
        return [(row.kind, row.number, row.added, row.existing)
                for row in self.module().collisions(self.author, point, head, live)]

    @staticmethod
    def entry(kind: str, name: str, *, completed: bool = False) -> str:
        """Return the path of an entry: the file, or the directory of a task."""
        return numbered(kind, name, completed=completed).removesuffix("/state.md")

    def test_a_number_that_the_base_gained_under_another_name_is_a_collision(self) -> None:
        for kind in KINDS:
            for label, added, existing, completed in (
                    ("active", "046-ours", "046-theirs", False), ("other padding", "0046-ours", "46-theirs", False),
                    ("above the padding", "1046-ours", "1046-theirs", False),
                    ("completed", "046-ours", "046-theirs", True)):
                if completed and kind == "adr":
                    continue  # Decisions have no second directory.
                with self.subTest(kind=kind, base=label):
                    head = self.commit(self.live, {numbered(kind, added): "# Ours\n"})
                    live = self.commit(self.live, {numbered(kind, existing, completed=completed): "# Theirs\n"})
                    self.assertEqual(self.found(self.live, head, live), [
                        (kind, int(added.split("-")[0]), self.entry(kind, added),
                         self.entry(kind, existing, completed=completed))])

    def test_every_collision_of_a_stack_is_returned(self) -> None:
        # The task has a name of its own, because one named like the specification belongs to it.
        head = self.commit(self.live, {numbered(kind, f"046-our-{kind}"): "# Ours\n" for kind in KINDS})
        head = self.commit(head, {numbered("spec", "047-second"): "# Ours\n"})
        live = self.commit(self.live, {numbered(kind, f"046-their-{kind}"): "# Theirs\n" for kind in KINDS})
        live = self.commit(live, {numbered("spec", "047-another"): "# Theirs\n"})
        self.assertEqual({row[:2] for row in self.found(self.live, head, live)},
                         {("spec", 46), ("spec", 47), ("adr", 46), ("bugfix", 46)})

    def test_a_number_that_the_base_held_before_the_stack_is_a_collision(self) -> None:
        point = self.commit(self.live, {numbered("adr", "0046-theirs"): "# Theirs\n"})
        head = self.commit(point, {numbered("adr", "0046-ours"): "# Ours\n"})
        self.assertEqual(self.found(point, head, point),
                         [("adr", 46, ".ai/adr/0046-ours.md", ".ai/adr/0046-theirs.md")])

    def test_the_same_entry_on_the_base_is_no_collision(self) -> None:
        for kind in KINDS:
            with self.subTest(kind=kind):
                head = self.commit(self.live, {numbered(kind, "046-ours"): "# Ours\n"})
                live = self.commit(self.live, {numbered(kind, "046-ours"): "# Merged and edited\n",
                                               numbered(kind, "047-theirs"): "# Theirs\n"})
                self.assertEqual(self.found(self.live, head, live), [])

    def test_a_moved_or_renamed_form_of_one_entry_is_no_collision(self) -> None:
        for kind in ("spec", "bugfix"):
            active, finished = numbered(kind, "046-ours"), numbered(kind, "046-ours", completed=True)
            directory = self.entry(kind, "046-ours")
            with self.subTest(kind=kind, form="completed by the stack"):
                point = self.commit(self.live, {active: "# Ours\n"})
                head = self.commit(point, {finished: "# Ours\n"}, directory)
                self.assertEqual(self.found(point, head, point), [])
            with self.subTest(kind=kind, form="completed on the base"):
                head = self.commit(self.live, {active: "# Ours\n"})
                live = self.commit(self.live, {finished: "# Ours\n"})
                self.assertEqual(self.found(self.live, head, live), [])
        for kind in KINDS:
            with self.subTest(kind=kind, form="renamed by the stack"):
                point = self.commit(self.live, {numbered(kind, "046-draft"): "# Ours\n"})
                head = self.commit(point, {numbered(kind, "046-title"): "# Ours\n"}, self.entry(kind, "046-draft"))
                self.assertEqual(self.found(point, head, point), [])
            with self.subTest(kind=kind, form="renamed on the base"):
                live = self.commit(point, {numbered(kind, "046-title"): "# Ours\n"}, self.entry(kind, "046-draft"))
                head = self.commit(point, {numbered(kind, "046-draft"): "# Edited\n"})
                self.assertEqual(self.found(point, head, live), [])
        for label, added, existing in (("another phase", "046-ours-p2", "046-ours-p1"),
                                       ("an earlier prefix", "046-ours", "task-046-ours")):
            with self.subTest(kind="bugfix", form=label):
                head = self.commit(self.live, {numbered("bugfix", added): "# Ours\n"})
                live = self.commit(self.live, {numbered("bugfix", existing, completed=True): "# Ours\n"})
                self.assertEqual(self.found(self.live, head, live), [])

    def test_a_date_in_a_name_is_no_collision(self) -> None:
        for kind in KINDS:
            with self.subTest(kind=kind):
                head = self.commit(self.live, {numbered(kind, "2026-12-26-ours"): "# Ours\n"})
                live = self.commit(self.live, {numbered(kind, "2026-12-26-theirs"): "# Theirs\n",
                                               numbered(kind, "2026-theirs"): "# Theirs\n"})
                self.assertEqual(self.found(self.live, head, live), [])

    def test_the_task_of_a_specification_does_not_collide_with_a_bugfix(self) -> None:
        specification = {numbered("spec", "046-feature"): "# Feature\n", numbered("bugfix", "046-feature"): "# Task\n"}
        bugfix = {numbered("bugfix", "046-defect"): "# Bugfix\n"}
        first, second = self.commit(self.live, specification), self.commit(self.live, bugfix)
        with self.subTest(added="specification"):
            self.assertEqual(self.found(self.live, first, second), [])
        with self.subTest(added="bugfix"):
            self.assertEqual(self.found(self.live, second, first), [])
        with self.subTest(added="bugfix beside another bugfix"):
            both = self.commit(first, bugfix)
            another = self.commit(self.live, {numbered("bugfix", "046-other"): "# Bugfix\n"})
            self.assertEqual(self.found(self.live, another, both), [
                ("bugfix", 46, ".ai/tasks/todo/046-other", ".ai/tasks/todo/046-defect")])

    def test_a_collision_is_refused_with_its_code_and_both_names(self) -> None:
        head = self.commit(self.live, {numbered("spec", "046-ours"): "# Ours\n"})
        live = self.commit(self.live, {numbered("spec", "046-theirs"): "# Theirs\n"})
        module = self.module()
        before = tree(self.author)
        with self.assertRaises(Blocked) as raised:
            module.refuse_collisions(self.author, self.live, head, live)
        self.assertEqual(raised.exception.code, "number-collision")
        for part in ("number-collision", ".ai/specs/046-ours.md", ".ai/specs/046-theirs.md"):
            self.assertIn(part, str(raised.exception))
        self.assertIsNone(module.refuse_collisions(self.author, self.live, head, self.live))
        self.assertEqual(tree(self.author), before)

    def test_a_missing_directory_object_stops_the_check(self) -> None:
        module = self.module()
        for index, (directory, kind, completed) in enumerate(TREES):
            # Each commit has directories of its own, so only one of the three cannot be read.
            names = [numbered(kind, f"{40 + 3 * index + part:03d}-entry", completed=completed) for part in range(3)]
            point = self.commit(self.live, {names[0]: "# First\n"})
            head, live = (self.commit(point, {name: "# Next\n"}) for name in names[1:])
            for label, commit in (("merge base", point), ("head", head), ("live base", live)):
                with self.subTest(directory=directory, commit=label):
                    stored = self.remove_object(self.author, f"{commit}:{directory}")
                    try:
                        with self.assertRaises(Blocked) as raised:
                            module.collisions(self.author, point, head, live)
                        self.assertIn(commit, str(raised.exception))
                    finally:
                        stored()
            self.assertEqual(module.collisions(self.author, point, head, live), ())

    def merged_part(self) -> tuple[str, str, str, str]:
        """Return the start of a stack, its merged first part, its second part and the live base.

        The second part renames the decision that the first part added.
        """
        draft, title = numbered("adr", "0046-draft"), numbered("adr", "0046-title")
        first = self.commit(self.live, {draft: "# Ours\n"})
        second = self.commit(first, {title: "# Ours\n"}, draft)
        advanced = self.commit(self.live, {"product.txt": "third\n"})
        git(self.author, "switch", "-q", "--detach", advanced)
        git(self.author, "merge", "-q", "--no-ff", "-m", "Merge the first part", first)
        return self.live, first, second, git(self.author, "rev-parse", "HEAD")

    def test_a_later_part_that_renames_its_own_merged_record_is_no_collision(self) -> None:
        _, first, second, live = self.merged_part()
        self.assertEqual(git(self.author, "merge-base", "--all", second, live), first)
        self.assertEqual(self.found(first, second, live), [])

    def test_a_commit_that_is_not_the_merge_base_is_refused(self) -> None:
        module = self.module()
        start, first, second, live = self.merged_part()
        other = self.commit(start, {"notes.txt": "other\n"})
        for label, commit in (("the start of the whole stack", start), ("the live base", live), ("the head", second),
                              ("a commit beside both", other)):
            for check in (module.collisions, module.refuse_collisions):
                with self.subTest(commit=label, check=check.__name__):
                    with self.assertRaises(Blocked) as raised:
                        check(self.author, commit, second, live)
                    self.assertIn("merge base", str(raised.exception))
                    self.assertNotEqual(getattr(raised.exception, "code", None), "number-collision")

    def test_an_unreadable_history_is_refused_and_not_fetched(self) -> None:
        middle = self.commit(self.live, {"notes.txt": "first\n"})
        head = self.commit(middle, {numbered("spec", "046-ours"): "# Ours\n"})
        live = self.commit(self.live, {"product.txt": "next\n"})
        self.assertEqual(self.found(self.live, head, live), [])
        # The remote could supply the missing commit.
        git(self.base, "clone", "-q", "--bare", str(self.author), str(self.base / "complete.git"))
        git(self.author, "push", "-q", str(self.base / "complete.git"), f"{head}:refs/heads/complete")
        git(self.author, "remote", "add", "complete", str(self.base / "complete.git"))
        git(self.author, "config", "remote.complete.promisor", "true")
        git(self.base / "complete.git", "config", "uploadpack.allowAnySHA1InWant", "true")
        stored = self.remove_object(self.author, middle)
        before = tree(self.author)
        try:
            for check in (self.module().collisions, self.module().refuse_collisions):
                with self.subTest(check=check.__name__):
                    with self.assertRaises(Blocked) as raised:
                        check(self.author, self.live, head, live)
                    self.assertIn("history", str(raised.exception))
                    self.assertNotEqual(getattr(raised.exception, "code", None), "number-collision")
                    self.assertEqual(tree(self.author), before)
        finally:
            stored()

    def test_the_check_reads_no_missing_object_from_the_network(self) -> None:
        head = self.commit(self.live, {numbered("spec", "046-ours"): "# Ours\n"})
        git(self.author, "branch", "stack", head)
        git(self.author, "config", "uploadpack.allowFilter", "true")
        clone = self.base / "partial"
        git(self.base, "clone", "-q", "--no-checkout", "--filter=tree:0", self.author.as_uri(), str(clone))

        def packs() -> list[str]:
            return sorted(path.name for path in (clone / ".git/objects").rglob("*"))

        before = packs()
        with self.assertRaises(Blocked):
            self.module().collisions(clone, self.live, head, self.live)
        self.assertEqual(packs(), before)

    def test_a_commit_that_cannot_be_read_is_never_reported_as_free_of_collisions(self) -> None:
        module = self.module()
        for position in range(3):
            for value in ("main", self.live[:12], "0" * 40, ""):
                commits = [self.live] * 3
                commits[position] = value
                with self.subTest(position=position, commit=value), self.assertRaises(Blocked):
                    module.collisions(self.author, *commits)


if __name__ == "__main__":
    unittest.main(verbosity=2)
