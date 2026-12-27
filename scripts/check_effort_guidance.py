"""Offline checks for the published worker effort contracts and frozen consumers."""
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
HEADING = "### sub-agent-effort"
# The effort delivery predates later validator and harness changes on main.
DELIVERY_BASE = "2fbda00eea604ff9e8ee0ebbd849f142b3ce3556"
DELIVERY_TIP = "e6c72f63c03ea344beaa3c8479aa6bf93ccbe6bb"


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def section(text, heading):
    assert text.splitlines().count(heading) == 1, heading
    return re.split(r"(?m)^#{1,2} ", text.split(heading + "\n", 1)[1], 1)[0]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, stderr=subprocess.STDOUT)


def lint(root):
    return subprocess.run([sys.executable, "-B", "-I", str(ROOT / "scripts/lint-instructions.py"),
                           "--root", str(root)], cwd=ROOT, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, timeout=60)


def test_delivery(f):
    for name in ("validate-contracts.sh", "sync.sh"):
        assert "check-effort-policy.py" not in read("scripts/" + name), name
    git("merge-base", "--is-ancestor", DELIVERY_BASE, DELIVERY_TIP)
    git("merge-base", "--is-ancestor", DELIVERY_TIP, "HEAD")
    changes = git("diff", "--name-only", DELIVERY_BASE, DELIVERY_TIP, "--", "tests/", "scripts/validate-contracts.sh")
    assert not changes, changes
    assert re.search(r"(?im)^\|[^|]+\|[^|]*\beffort policy\b[^|]*\| Accepted \|",
                     read(".ai/adr/index.md")), "missing Accepted effort policy decision"


def test_declarations(f):
    revision = git("merge-base", "main", "HEAD").decode().strip()
    for harness in ("claude", "codex"):
        path = f"harness/{harness}/capabilities.md"
        data = (ROOT / path).read_bytes()
        original = git("show", f"{revision}:{path}")
        before = git("show", f"{DELIVERY_BASE}:{path}")
        delivered = git("show", f"{DELIVERY_TIP}:{path}")
        if harness == "claude":
            def rails(raw):
                return raw.split(b"\n## git-rails\n", 1)[1].split(b"\n## ", 1)[0]
            assert rails(data) == rails(original)
            assert rails(delivered) == rails(before)
        else:
            for raw in (data, original, delivered, before):
                assert raw.splitlines(keepends=True).count(b"git-rails: none (textual rules only)\n") == 1
        text = data.decode()
        records = section(text, "## Capability records")
        assert text.splitlines().count(HEADING) == 1 and HEADING in records, harness
        extension = records.split(HEADING + "\n")[1].strip()
        assert not re.search(r"(?m)^### |\.ai/|T-\d+|ADR-\d+", extension)
        assert text.splitlines().count("name: sub-agent-effort") == 1
        assert extension.startswith("name: sub-agent-effort\nstate: unknown\n\nLimitations: ")
        limits = extension.split("\n\n")[1]
        assert all(re.search(rf"\b{word}\b", limits) for word in ("resolved", "actual"))
        for key in ("values", "order", "default", "parameter"):
            prefix = f"sub-agent-effort {key}:"
            value = "none" if key == "values" else "unknown"
            assert [line for line in text.splitlines() if line.startswith(prefix)] == [prefix + " " + value]
            assert prefix + " " + value in extension.splitlines()


def check_phase_compatibility():
    phases = read("rules/contract-phases.md")
    leaf = phases.split("**Leaf:**", 1)[1].split("**Composite:**", 1)[0]
    repo = "  repo: <participating repository directory name — multi-repository orchestrated mode only>"
    bootstrap = " ".join(section(phases, "## Context Bootstrap").split())
    checks = {
        "canonical repo field": leaf.splitlines().count(repo) == 1,
        "phase-specific context before any codebase read": (
            bootstrap.startswith("Load phase-specific `.ai/` context before project reads or edits.")
        ),
    }
    missing = [name for name, preserved in checks.items() if not preserved]
    assert not missing, missing


def check_guidance(root):
    table = section(read("rules/contract-phases.md"), "## Capabilities")
    row = ("| Policy- or escalation-chosen reasoning effort for a spawned worker | "
           "`spec-run`, `atomic-execution`, `execution-execute` | `sub-agent-effort` | ")
    assert sum(line.startswith(row) for line in table.splitlines()) == 1, "missing effort behaviour"
    check_phase_compatibility()
    result = lint(ROOT)
    assert result.returncode == 0, result.stdout[:500]
    fixture = root / "fixture"
    for folder in ("rules", "workflows", "principles", "harness", "templates"):
        shutil.copytree(ROOT / folder, fixture / folder, symlinks=True)
    for pattern in ("docs/name-map.json", "docs/USAGE.md", "docs/audits/*-rule-migration-map.md"):
        for source in ROOT.glob(pattern):
            dest = fixture / source.relative_to(ROOT)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
    path = fixture / "harness/codex/capabilities.md"
    assert not path.is_symlink()
    result = lint(fixture)
    assert result.returncode == 0, result.stdout[:500]
    text = path.read_text()
    block = HEADING + section(text, "## Capability records").split(HEADING)[1]
    path.write_text(text.replace(block, "") + "\n## Outside\n\n" + block)
    result = lint(fixture)
    assert result.returncode == 1 and "capability-behaviour-table-invalid" in result.stdout, result.stdout[:500]
    guide = read("docs/EFFORT-POLICY.md")
    for token in ("sub-agent-effort", "policy_version", "qualification", "effort-policy.py resolve",
                  "effort-policy.py check-policy", "--no-policy", "rollback"):
        assert token in guide.lower(), token
    assert "](EFFORT-POLICY.md)" in read("docs/README.md")
    reasoning = read("rules/contract-model-reasoning.md")
    for name in ("EFFORT-POLICY", "MODEL-CATALOG"):
        assert f"](../docs/{name}.md)" in reasoning
    for script in ("effort-policy.py", "check-effort-policy.py"):
        assert f"| `{script}` |" in read("scripts/README.md")
    vocabulary = section(read(".ai/principles/domain.md"), "## Vocabulary")
    for term in ("Reasoning effort", "Harness default", "Effort policy", "Effort decision"):
        assert f"| **{term}** |" in vocabulary, term


def cases(authority):
    def test_authority_and_guidance(f):
        authority(f)
        check_guidance(f.root)
    return {12: test_authority_and_guidance, 13: test_delivery, 16: test_declarations}
