"""Reconstruct the public word statistics example in disposable repositories."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from collections.abc import Callable

ROOT = Path(__file__).resolve().parents[1]
AUTHORED = {"README.md", "run-log-summary.md", "pull-request.md"}
PRIVACY = re.compile(
    r"/home/|/Users/|[A-Za-z]:\\|\bsk-[A-Za-z0-9]{16,}|\bghp_[A-Za-z0-9]{20,}|"
    r"\bAKIA[0-9A-Z]{16}\b|-----BEGIN [A-Z ]*PRIVATE KEY-----|hygiene-patterns|settings\.local\.json"
)


def git(*args: str, cwd: Path = ROOT) -> str:
    """Read source objects or populate a private checkout."""
    result = subprocess.run(["git", "--no-replace-objects", *args], cwd=cwd,
                            capture_output=True, text=True,
                            env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")})
    if result.returncode:
        raise ValueError(f"git {args[0]} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def build(parent: Path, revision: str, date: str) -> Path:
    """Use only the pinned tree, including the builder, seed and overlay."""
    source = parent / "source"
    output = parent / "build"
    source.mkdir(parents=True)
    git("init", "--quiet", "--template=", cwd=source)
    objects = git("rev-parse", "--path-format=absolute", "--git-path", "objects")
    (source / ".git/objects/info/alternates").write_text(objects + "\n")
    git("-c", "core.hooksPath=/dev/null", "-c", "core.autocrlf=false", "checkout",
        "--quiet", "--detach", revision, cwd=source)
    case = source / "tests/golden/cases/flat/case.json"
    if json.loads(case.read_bytes()).get("published") is not True:
        raise ValueError("flat must be published")
    result = subprocess.run(
        [sys.executable, "-I", "scripts/golden-eval.py", "build-reference",
         "--case", "flat", "--workflow", "spec-run", "--out", str(output), "--date-base", date],
        cwd=source, capture_output=True, text=True,
        env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")})
    if result.returncode:
        raise ValueError(f"reference builder failed: {result.stderr} {result.stdout}")
    receipt = json.loads((output / "reference.json").read_bytes())
    if receipt["source_revision"] != revision:
        raise ValueError("builder receipt source_revision mismatch")
    return output


def single(paths: list[Path], label: str) -> Path:
    if len(paths) != 1:
        raise ValueError(f"expected one {label}, found {len(paths)}")
    return paths[0]


def regular_files(directory: Path) -> dict[str, Path]:
    """Reject links before reading files, including links on the way to the root."""
    if directory.resolve(strict=True) != directory:
        raise ValueError("symlink traversal")
    files = {}
    for path in directory.rglob("*"):
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise ValueError(f"invalid file type: {path.name}")
        if path.is_file():
            files[path.relative_to(directory).as_posix()] = path
    return files


def mapping(output: Path) -> dict[str, Path]:
    ai = output / "workspace/.ai"
    regular_files(ai)
    spec = single(list((ai / "specs").rglob("*.md")), "specification")
    task = single(list((ai / "tasks").glob("*/*")), "task")
    result = {"spec.md": spec, "discovery/plan.md": task / "plan.md",
              "state-after-execution.md": task / "state.md"}
    subtasks = [path for path in task.iterdir() if path.is_dir()]
    if not subtasks:
        raise ValueError("missing subtasks")
    for subtask in subtasks:
        result[f"discovery/{subtask.name}/description.md"] = subtask / "description.md"
    return result


def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate JSON key")
    return dict(pairs)


def summary(output: Path) -> bytes:
    files = regular_files(output / "run-log/runs")
    stream = single([p for p in files.values() if p.suffix == ".jsonl"], "JSONL stream")
    rows = ["| Step | Subtask | Outcome | Tests | Duration | Tokens | Cost |",
            "| --- | --- | --- | --- | --- | --- | --- |"]
    lines = stream.read_bytes().splitlines()
    if len(lines) < 3:
        raise ValueError("incomplete event stream")
    for index, line in enumerate(lines):
        event = json.loads(line, object_pairs_hook=unique_object)
        kind = "run-start" if index == 0 else "run-end" if index == len(lines) - 1 else "step"
        if not isinstance(event, dict) or event.get("event") != kind:
            raise ValueError(f"malformed event at line {index + 1}")
        if kind != "step":
            continue
        values = [event["step"], event.get("subtask", "—"), event["outcome"], event.get("tests", "—")]
        if type(values[-1]) is int and values[-1] >= 0:
            values[-1] = str(values[-1])
        if any(not isinstance(v, str) or not re.fullmatch(r"[\w.—-]+", v) for v in values):
            raise ValueError(f"invalid step at line {index + 1}")
        rows.append("| " + " | ".join(values) + " | unknown | unknown | unknown |")
    return ("\n".join(rows) + "\n").encode()


def manifest(example: Path, output: Path, date: str) -> dict[str, Any]:
    """Derive all expected names and file kinds independently of the manifest."""
    copied = mapping(output)
    names = set(copied) | AUTHORED
    if set(regular_files(example)) - {"provenance.json"} != names:
        raise ValueError("missing or unexpected example file")
    if (example / "run-log-summary.md").read_bytes() != summary(output):
        raise ValueError("summary differs from reference events")
    files = []
    for name in sorted(names):
        data = (example / name).read_bytes()
        if name in copied and copied[name].read_bytes() != data:
            raise ValueError(f"reference bytes differ: {name}")
        built = copied[name].relative_to(output).as_posix() if name in copied else None
        files.append(dict(path=name, built_path=built, authored=name in AUTHORED,
                          sha256=hashlib.sha256(data).hexdigest()))
    receipt = json.loads((output / "reference.json").read_bytes())
    version = output.parent / "source/VERSION"
    return dict(schema_version=1, source_kind="reference workspace", case="flat", workflow="spec-run",
                source_commit=receipt["source_revision"], date_base=date, files=files,
                version=version.read_text().strip() if version.exists() else None)


def compare(expected: dict[str, Any], actual: dict[str, Any]) -> None:
    """Use JSON equality with strict distinctions between integers and booleans."""
    for key in set(expected) | set(actual):
        if key not in expected or key not in actual or (
            json.dumps(expected[key], sort_keys=True) != json.dumps(actual[key], sort_keys=True)
        ):
            raise ValueError(f"provenance mismatch: {key}")


def ancestor(revision: str, current: str, cwd: Path = ROOT) -> None:
    if not isinstance(revision, str) or not re.fullmatch("[a-f0-9]{40}", revision):
        raise ValueError("invalid source_commit")
    if git("cat-file", "-t", revision, cwd=cwd) != "commit":
        raise ValueError("source_commit is not a commit")
    git("merge-base", "--is-ancestor", revision, current, cwd=cwd)


def verify(example: Path, tests: Callable[[Path, Path], None] | None = None) -> None:
    """Check private data across all examples and compare both builds."""
    for name, path in regular_files(example.parent).items():
        if PRIVACY.search(path.read_text(encoding="utf-8")):
            raise ValueError(f"private data pattern in {name}")
    readme = (example / "README.md").read_text()
    if ("hand-authored reference result of a correct run; not produced by a model run" not in readme
            or "synthetic" not in readme.lower()):
        raise ValueError("missing reference disclosure")
    data = json.loads((example / "provenance.json").read_bytes(), object_pairs_hook=unique_object)
    if not isinstance(data, dict) or not isinstance(data.get("date_base"), str):
        raise ValueError("invalid provenance or date_base")
    current = git("rev-parse", "HEAD^{commit}")
    ancestor(data["source_commit"], current)
    with TemporaryDirectory() as tmp:
        for label, revision in (("recorded", data["source_commit"]), ("current", current)):
            output = build(Path(tmp).resolve() / label, revision, data["date_base"])
            expected = manifest(example, output, data["date_base"])
            if label == "current":
                # Only the recorded revision owns version and source identity.
                expected.update(source_commit=data["source_commit"], version=data["version"])
            compare(expected, data)
            if label == "recorded" and tests is not None:
                tests(example, output)
