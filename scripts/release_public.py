"""Checks for the public documentation and the small offline CI workflow."""
from pathlib import Path
import re
import subprocess
import tempfile
from textwrap import dedent
from urllib.parse import unquote, urlsplit

from release_check import COMMANDS
from release_records import FIELDS, DIGEST, git, require

ROOT = Path(__file__).resolve().parents[1]
LABELS = ("subscription billing", "API-equivalent", "unknown", "measured", "hypothetical")
FEATURES = {"Native logging hooks": "004", "Git rails hook": "007", "Model catalog and selection": "005",
            "Usage telemetry": "006", "Exact run timing": "004", "Stack profiles": "022",
            "Generated references": "021", "Golden runs": "012", "State tool": "009"}
COMMAND_LIST = [cmd.replace("<redacted>", "<file>") for group in COMMANDS.values() for cmd in group]


def contains(text, *terms):
    normalized = " ".join(text.split())
    for term in terms:
        require(term in normalized, f"missing {term}")


def section(text, name):
    match = re.search(r"^## " + re.escape(name) + r"\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    require(match, f"missing section {name}")
    return match[1]


def present(path):
    return path.resolve().is_relative_to(ROOT) and path.exists()


def features(text):
    header = "| Feature | State | Prerequisites | Enable | Without it | Disable and resume | Evidence |"
    require(header in text.splitlines(), "optional feature header")
    for feature, number in FEATURES.items():
        matches = [line for line in text.splitlines() if line.startswith(f"| {feature} |")]
        require(len(matches) == 1, feature)
        cells = [v.strip() for v in matches[0].strip("|").split("|")]
        require(len(cells) == 7 and all(cells), f"empty cell in {feature}")
        for cell in cells[2:6]:
            if "not applicable" in cell.lower():
                require(re.fullmatch("not applicable — .+", cell), f"missing reason for {feature}")
        require(cells[5].startswith("not applicable — ") or
                re.search(r"\bdisable\b.+\bresume\b.+", cells[5], re.I), f"disable and resume {feature}")
        evidence = re.findall(r"`([^`]+)`", cells[6])
        require(evidence and re.fullmatch(r"\.ai/specs/(completed/)?" + number + "-[^/]+.md", evidence[0])
                and present(ROOT / evidence[0]), feature + " owner")
        if number in ("021", "022"):
            expected = "docs/reference/manifest.json" if number == "021" else "profiles/python-fastapi/profile.json"
            require(expected in evidence, feature + " evidence")
        state = ("delivered" if "/completed/" in evidence[0] else
                 "partial" if any(present(ROOT / path) for path in evidence[1:]) else "planned")
        require(cells[1] == state, feature + " state")
        if state == "planned":
            require(cells[3] == "not available", "planned enablement")
        else:
            require(all(present(ROOT / path) for path in evidence), feature + " evidence")
    contains(section(text, "Platform support"), "Linux", "macOS")
    contains(section(text, "Capability declarations"), "(harness-matrix.md)", "declared support",
             "installation result", "checkpoint coverage")
    contains(section(text, "Cost and usage figures"), *(f"`{label}`" for label in LABELS))


def lines(text):
    fence = None
    for line in text.splitlines():
        if fence:
            yield line, True
            if re.fullmatch(r" {0,3}" + fence + fence[0] + r"*\s*", line):
                fence = None
        else:
            match = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
            fence = match[1] if match else None
            yield line, bool(fence)


def costs(text):
    for n, (line, fenced) in enumerate(lines(text), 1):
        prose = re.sub(r"(`+).*?\1", "", line)
        if not fenced and re.search(r"\$\s?[0-9]|\b[0-9][0-9.,]*\s?USD\b", prose):
            require(any(f"`{label}`" in line for label in LABELS), f"unlabelled figure on line {n}")


def links(path, text):
    destinations = re.findall(r"\]\(([^)]+)\)|^\[[^\]]+\]:\s+(\S+)", text, re.M)
    for inline, reference in destinations:
        target = urlsplit((inline or reference).split()[0].strip("<>"))
        if target.path and not (target.scheme or target.netloc):
            require(present(path.parent / unquote(target.path)), f"broken link to {target.path}")


def readme(text):
    require(len(text.splitlines()) <= 60 and "agentic-" + "workflows" not in text, "public overview")
    contains(text, "Bash", "Python", "Git", "jq", "flock", "scripts/install.sh", "scripts/setup-new-project.sh",
             "--profile", "/discovery <path-to-spec>", "(.ai/specs/README.md)",
             *(f"(docs/{path}.md)" for path in ("USAGE", "SPEC-RUN-QUICKSTART", "reference/commands",
                                                 "OPTIONAL-FEATURES", "CONTRIBUTING", "harness-matrix")))


def contributing(text):
    headings = ["Change procedure", "File shapes", "Commits", "Offline checks", "Audit method", "Deployment boundary"]
    require(re.findall(r"^## (.+)$", text, re.M) == headings, "contribution guide headings")
    contains(section(text, headings[0]), ".ai/README.md", "Discovery", "test-first", "validation")
    contains(section(text, headings[1]), ".ai/principles/coding.md")
    contains(section(text, headings[2]), "<type>", "optional", "attribution trailers", "internal paths",
             "decision references", "rules/contract-git-flow.md")
    contains(section(text, headings[3]), "private", *(f"`{cmd}`" for cmd in COMMAND_LIST))
    contains(section(text, headings[4]), "independent", ".ai/context/runbook.md", "docs/README.md",
             "docs/audits/YYYY-MM-DD-<slug>.md", "specs")
    contains(section(text, headings[5]), "deployed copies", "sync.sh", "install.sh --dry-run", "disposable")
    roots = ".ai .github docs harness hooks principles profiles rules scripts templates tests workflows".split()
    for span in re.findall(r"`([^`]+)`", text):
        for token in span.split():
            name = re.sub(r":(?:[0-9]+(?:-[0-9]+)?)?$", "", token)
            if (name.split("/")[0] in roots or name in ("VERSION", "README.md")) and not re.search(r"[<>*{~]", name):
                require(present(ROOT / name), "missing " + name)


def usage(text):
    sections = {}
    current = ""
    for line, fenced in lines(text):
        match = re.match(r"^## (\d+)\.", line)
        if not fenced and match:
            current = match[1]
        sections[current] = sections.get(current, "") + line + "\n"
    for number in "1289":
        body = sections[number]
        contains(body, "code-quality.md", "testing-standards.md", "universal")
        for line in body.splitlines():
            if re.search(r"(python|infra)-standards\.md", line):
                require("profiles/" in line or "python-fastapi" in line, "unscoped profile standard")
    contains(sections["4"], "scripts/install.sh --dry-run", "--adopt", "--uninstall", "install-backups",
             "adopted-backups", "verified originals", "unchanged owned", "later edits", "manual recovery")
    contains(sections["5"], "--profile")
    contains(sections["8"], "scripts/install.sh", "scripts/sync.sh --stage", "preflight", "isolated")


def translation(path, text):
    revision = "8c2fa08c18115ffcf38a1798742c41e53a2c7461"
    blobs = {"2026-09-16-comparative-analysis.ru.md": "a260b0048a2639f0cd2f2e6cbc34953bba1a7742",
             "2026-09-16-comparative-analysis-tldr.ru.md": "522a8a5c7659ca13a94f529554ba5ab384ebd9b7"}
    name = path.relative_to(ROOT)
    blob = blobs[path.name]
    expected = (f"Translation of the Russian original {name} at commit {revision} (blob {blob}); "
                "the translation does not change normative content.")
    require(text.splitlines()[-2:] == ["", expected], "translation provenance")
    require(git(ROOT, "rev-parse", f"{revision}:{name}").strip() == blob, "incorrect object")
    original = git(ROOT, "cat-file", "blob", blob)
    require(re.search(r"[\u0400-\u04ff]", original), "missing original")
    for pattern in (r"^#+ ", r"^\s*(?:```|~~~)"):
        require(len(re.findall(pattern, text, re.M)) == len(re.findall(pattern, original, re.M)),
                "translation structure")


def checklist(text):
    contains(section(text, "Onboarding procedure"), *FIELDS, "stopwatch", "fresh clone", "Discovery")
    contains(section(text, "Release sequence"), "owner-decision-pending", "third party", "VERSION", "LICENSE",
             "holder_line", "tag", "decision_ref", DIGEST, "scripts/release-check.sh")
    contains(text, "offline-checks", "not-verified", "blocked", "unreadable", "bypass", "approving",
             *(f"`{cmd}`" for cmd in COMMAND_LIST))
    require(re.findall(r"^\| RC-(\d+) \|", text, re.M) == [f"{n:02}" for n in range(1, 17)], "checklist order")
    commands = {f"gh api 'repos/{{owner}}/{{repo}}/{suffix}'" for suffix in
                ("branches/{branch}/protection", "rules/branches/{branch}", "rulesets/{ruleset_id}")}
    actual = re.findall(r"`(gh api [^`]+)`", text)
    require(set(actual) == commands and text.count("gh api") == len(actual), "read-only settings commands")


def template(path, text):
    if path.name == "PULL_REQUEST_TEMPLATE.md":
        contains(text, "## Summary", "## Checks run", "## Documentation", "- [ ]", "no attribution trailers",
                 "[Git flow](../rules/contract-git-flow.md)", "internal paths", "decision references", "optional")
        return
    require(re.match(r"^---\nname: .+\nabout: .+\n(?:labels: bug\n)?---\n", text), "template metadata")
    if path.name == "bug_report.md":
        contains(text, "labels: bug", "## Version", "## Harness", "## Steps to reproduce", "## Expected",
                 "## Actual", "Do not paste secrets, private code or real session logs.")
    else:
        contains(text, "## Problem", "## Proposed change", "## Affected files")


def workflow(text):
    # Keep the accepted YAML subset closed. No extra actions, environment or shell commands.
    header, jobs = text.split("  offline-checks:\n")
    fast, slow = jobs.split("  full-validator:\n")
    require(header == """name: Offline checks
on:
  pull_request:
  push:
    branches: [main]
  schedule:
    - cron: '17 3 * * 1'

permissions:
  contents: read

jobs:
""", "workflow triggers")
    provision = """    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
          persist-credentials: false
      - name: Provision system tools
        run: |
          sudo apt-get update
          sudo apt-get install -y bash git jq util-linux python3.12 python3.12-venv
          /usr/bin/python3.12 -m venv "$RUNNER_TEMP/offline"
          "$RUNNER_TEMP/offline/bin/python3" -m pip install --only-binary=:all: pytest==9.2.0
          echo "/usr/bin" >> "$GITHUB_PATH"
          echo "$RUNNER_TEMP/offline/bin" >> "$GITHUB_PATH"
"""
    for job, name, condition in ((fast, "offline-checks", "!="), (slow, "full-validator", "==")):
        start = f"    name: {name}\n    if: github.event_name {condition} 'schedule'\n" + provision
        require(job.startswith(start) and job.count(provision) == 1, "provisioning or condition for " + name)
    require(slow.split(provision)[1].splitlines() ==
            ["      - name: Validate contracts", "        run: " + COMMANDS[2][0]], "scheduled check")
    commands, script = fast.split(provision)[1].split("      - name: Run offline golden tests\n        run: |\n")
    require(commands.splitlines() == ["      - name: Check public interfaces", "        run: |"] +
            ["          " + cmd for cmd in COMMAND_LIST[1:-2]], "offline check commands")
    script = dedent(script).strip()
    require(script == """if [ -f tests/golden-runs.py ]; then
  python3 -I tests/golden-runs.py
else
  echo "Offline golden-run suite absent"
fi""", "golden guard")
    with tempfile.TemporaryDirectory() as tmp:
        for code in (None, 3, 0):
            if code is not None:
                path = Path(tmp) / "tests/golden-runs.py"
                path.parent.mkdir(exist_ok=True)
                path.write_text(f"raise SystemExit({code})")
            result = subprocess.run(["bash", "-ec", script], cwd=tmp, capture_output=True, text=True)
            require(result.returncode == (code or 0), "golden status")
            if code is None:
                require(result.stdout.strip() == "Offline golden-run suite absent", "missing notice")


def verify():
    checks = {"README.md": readme, "docs/OPTIONAL-FEATURES.md": features,
              "docs/CONTRIBUTING.md": contributing, "docs/RELEASE-CHECKLIST.md": checklist,
              "docs/USAGE.md": usage, ".github/workflows/offline-checks.yml": workflow}
    templates = {".github/ISSUE_TEMPLATE/bug_report.md", ".github/ISSUE_TEMPLATE/change_request.md",
                 ".github/PULL_REQUEST_TEMPLATE.md"}
    examples = ROOT / "docs/examples"
    translations = list((ROOT / "docs/analysis").glob("*.ru.md"))
    require(len(translations) == 2, "docs/analysis: missing translation")
    materials = {ROOT / path for path in checks.keys() | templates}
    materials.update((ROOT / ".github").rglob("*.md"))
    materials.update((ROOT / "docs").glob("*.md"))
    materials.update(p for p in examples.rglob("*") if not p.is_dir())
    for path in sorted(materials.union(translations)):
        name = path.relative_to(ROOT).as_posix()
        try:
            text = path.read_text()
            if name in checks:
                checks[name](text)
            if name in templates:
                template(path, text)
            if path in translations:
                translation(path, text)
            if name == "README.md" or path.parent == ROOT / "docs" or path.is_relative_to(examples):
                costs(text)
            if ((name in checks and name != "docs/USAGE.md") or name.startswith(".github/")
                    or path.parent == examples / "flat-task") and path.suffix == ".md":
                links(path, text)
        except (OSError, KeyError, ValueError, IndexError) as exc:
            raise ValueError(f"{name}: {exc}") from exc
    require((ROOT / "VERSION").read_text().strip() == "0.9.0" and not (ROOT / "LICENSE").exists()
            and not git(ROOT, "tag", "--list", "v1.0.0"), "prior release boundary")
    require(not git(ROOT, "ls-files", "--", "*hygiene-patterns.txt"), "tracked private patterns")
