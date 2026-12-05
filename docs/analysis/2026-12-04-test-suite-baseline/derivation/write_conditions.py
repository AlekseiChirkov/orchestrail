"""Write scripts/test-conditions.json from the enumerated guard identities.

Usage: python3 write_conditions.py <guards.json> <output path>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

guards = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))


def py(code: str) -> list[str]:
    return ["python3", "-I", "-B", "-c", code]


def guarded(body: str) -> str:
    """Wrap a probe so that an unexpected error exits 2 (unknown), never 1 (false)."""
    lines = ["import sys", "try:"]
    lines += ["    " + line for line in body.strip("\n").split("\n")]
    lines += ["except SystemExit:", "    raise", "except BaseException:", "    sys.exit(2)",
              "sys.exit(0 if holds else 1)"]
    return "\n".join(lines) + "\n"


GIT_VERSION = """
import re, shutil, subprocess
git = shutil.which("git")
output = ""
if git is not None:
    output = subprocess.run([git, "--version"], capture_output=True, text=True, check=False).stdout
found = re.search(r"(\\d+)\\.(\\d+)(?:\\.(\\d+))?", output)
release = (int(found.group(1)), int(found.group(2)), int(found.group(3) or 0)) if found else (0, 0, 0)
"""


def git_condition(expression: str) -> str:
    return guarded(GIT_VERSION + f"holds = git is not None and ({expression})\n")


definitions = [
    ("effective-user-root", py(guarded("import os\nholds = os.geteuid() == 0\n")),
     "The effective user is root, so file permission bits restrict nothing; tests of unreadable "
     "or unwritable files and directories skip."),
    ("setsid-available", py(guarded("import shutil\nholds = shutil.which('setsid') is not None\n")),
     "A setsid program is on PATH; the git-rails escaped-children watchdog test needs it."),
    ("temporary-path-git-word", py(guarded(
        "import os, re, tempfile\n"
        "pattern = re.compile(r'(^|[^A-Za-z0-9_.-])(git|gh)([^A-Za-z0-9_.-]|$)')\n"
        "with tempfile.TemporaryDirectory(prefix='entry ') as scratch:\n"
        "    holds = pattern.search(os.path.join(os.path.realpath(scratch), 'work')) is not None\n")),
     "A temporary work tree path contains a delimited git or gh word, which the git-rails "
     "prefilter would see; every git-rails entrypoint fixture test skips."),
    ("hygiene-patterns-configured", ["bash", "-c",
     'if [ "${ORCHESTRAIL_HYGIENE_DENYLIST+x}" = x ]; then '
     '[ -n "$ORCHESTRAIL_HYGIENE_DENYLIST" ] && exit 0; exit 2; fi; '
     'if [ -n "${XDG_CONFIG_HOME:-}" ]; then config="$XDG_CONFIG_HOME"; '
     'elif [ -n "${HOME:-}" ]; then config="$HOME/.config"; else exit 1; fi; '
     '[ -e "$config/orchestrail/hygiene-patterns.txt" ] && exit 0; exit 1'],
     "A local private hygiene pattern file is configured (ORCHESTRAIL_HYGIENE_DENYLIST or the "
     "configuration directory); without it the two hygiene results of the contract validator skip."),
    ("locale-c-utf8", py(guarded(
        "import locale\ntry:\n    locale.setlocale(locale.LC_CTYPE, 'C.UTF-8')\n"
        "except locale.Error:\n    holds = False\nelse:\n    holds = True\n")),
     "The C library knows the C.UTF-8 locale; the per-locale audit output tests skip without it."),
    ("locale-en-us-utf8", py(guarded(
        "import locale\ntry:\n    locale.setlocale(locale.LC_CTYPE, 'en_US.UTF-8')\n"
        "except locale.Error:\n    holds = False\nelse:\n    holds = True\n")),
     "The C library knows the en_US.UTF-8 locale; the per-locale audit output tests skip without it."),
    ("git-2-41-or-later", py(git_condition("release[:2] >= (2, 41)")),
     "The git on PATH is 2.41 or later, which reads attributes from a fixed tree; the attribute "
     "filter isolation tests skip on an older git."),
    ("git-2-45-or-later", py(git_condition("release[:2] >= (2, 45)")),
     "The git on PATH is 2.45 or later, which can leave an object of a partial clone missing; the "
     "partial clone isolation tests skip on an older git."),
    ("git-before-2-41", py(git_condition("release < (2, 41, 0)")),
     "The git on PATH is older than 2.41.0; the documented attribute-source residual test runs only then."),
    ("git-before-2-31", py(git_condition("release < (2, 31, 0)")),
     "The git on PATH is older than 2.31.0; the documented configuration-count residual test runs only then."),
    ("git-overlong-attribute-filter", py(guarded(
        "import ast\nfrom pathlib import Path\n"
        "tree = ast.parse(Path('scripts/check-audit-instructions.py').read_text(encoding='utf-8'))\n"
        "limited = next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)\n"
        "               and any(getattr(target, 'id', None) == 'ATTRIBUTE_LIMIT_RELEASES' for target in node.targets))\n"
        + GIT_VERSION
        + "first = {tuple(int(part) for part in name.split('.')[:2]): int(name.split('.')[2]) for name in limited}\n"
        "limits = release[:2] >= (2, 40) or (release[:2] in first and release[2] >= first[release[:2]])\n"
        "holds = git is not None and release >= (2, 31, 0) and not limits\n")),
     "The git on PATH is 2.31.0 or later without the attribute line limit; the overlong attribute "
     "line residual test runs only then."),
    ("temporary-filesystem-case-insensitive", py(guarded(
        "import os, tempfile\nwith tempfile.TemporaryDirectory() as scratch:\n"
        "    open(os.path.join(scratch, 'retro.md'), 'w').close()\n"
        "    holds = os.path.exists(os.path.join(scratch, 'Retro.md'))\n")),
     "The temporary file system folds case; the case-folded workflow name test skips."),
    ("dev-full-present", py(guarded("import os\nholds = os.path.exists('/dev/full')\n")),
     "/dev/full exists; the full-device output test skips without it."),
    ("dev-null-character-device", py(guarded(
        "import os, stat\nholds = stat.S_ISCHR(os.stat('/dev/null').st_mode)\n")),
     "/dev/null is a character device; the device link test skips otherwise."),
    ("search-only-directory-semantics", py(guarded(
        "import tempfile\nfrom pathlib import Path\n"
        "with tempfile.TemporaryDirectory() as scratch:\n"
        "    directory = Path(scratch) / 'principles'\n    directory.mkdir()\n"
        "    source = directory / 'domain.md'\n    source.write_bytes(b'x')\n"
        "    directory.chmod(0o111)\n    try:\n"
        "        try:\n            source.read_bytes()\n            readable = True\n"
        "        except PermissionError:\n            readable = False\n"
        "        try:\n            list(directory.iterdir())\n            listed = True\n"
        "        except PermissionError:\n            listed = False\n"
        "    finally:\n        directory.chmod(0o700)\n"
        "holds = readable and not listed\n")),
     "A known file is readable through a search-only directory whose listing is refused; the "
     "search-only directory freshness test skips otherwise."),
    ("unnamed-temporary-files", py(guarded(
        "import os, tempfile\nflag = getattr(os, 'O_TMPFILE', 0)\nholds = False\n"
        "if flag:\n    with tempfile.TemporaryDirectory() as scratch:\n        try:\n"
        "            descriptor = os.open(scratch, flag | os.O_RDWR, 0o600)\n"
        "        except OSError:\n            pass\n        else:\n"
        "            os.close(descriptor)\n            holds = True\n")),
     "The temporary file system supports unnamed files; the reader interruption test of the capture "
     "helper skips otherwise."),
    ("unshare-user-network-namespace", py(guarded(
        "import shutil, subprocess\nunshare, true = shutil.which('unshare'), shutil.which('true')\n"
        "holds = unshare is not None and true is not None and subprocess.run(\n"
        "    [unshare, '--user', '--net', true], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,\n"
        "    check=False).returncode == 0\n")),
     "unshare --user --net true succeeds; the golden reference checks in an unshared network "
     "namespace skip otherwise."),
    ("ed25519-verifier", py(guarded(
        "try:\n    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey\n"
        "except ImportError:\n    holds = False\nelse:\n    holds = True\n")),
     "The optional Ed25519 verifier (the cryptography package) is importable by the run interpreter; "
     "the independent authority tests of the usage publication and report fixtures skip without it."),
]

SOURCES = {
    "golden-runs": "tests/golden-runs.py",
    "lint-instructions-suite": "scripts/check-lint-instructions.py",
    "context-pack": "scripts/check-context-pack.py",
    "audit-instructions-suite": "scripts/check-audit-instructions.py",
    "capture-output": "scripts/check-capture-output.py",
}
ORDER = ["contract-validator", "golden-runs", "lint-instructions-suite", "context-pack",
         "audit-instructions-suite", "capture-output"]
names = [name for name, _argv, _description in definitions]

conditional = [
    {"unit": "contract-validator", "identity": f"{description}#1", "group": None,
     "condition": "hygiene-patterns-configured", "max_extra_skips": 1}
    for description in ("test_public_examples_scoped_documents_exclude_private_tokens",
                        "test_public_hygiene_tracked_tree_excludes_private_tokens")
]
for group, conditions in sorted(guards["groups"].items(), key=lambda item: item[0]):
    for condition, items in conditions.items():
        conditional.append({"unit": "contract-validator", "identity": None, "group": group,
                            "condition": condition, "max_extra_skips": len(items)})
git_rails = {"effective-user-root": 6, "setsid-available": 1, "temporary-path-git-word": 70}
for condition, count in git_rails.items():
    conditional.append({"unit": "contract-validator", "identity": None, "group": "test_git_rails_acceptance",
                        "condition": condition, "max_extra_skips": count})
for unit in ORDER[1:]:
    for condition in names:
        for identity in guards["identities"].get(unit, {}).get(condition, []):
            conditional.append({"unit": unit, "identity": f"{SOURCES[unit]}::{identity}", "group": None,
                                "condition": condition, "max_extra_skips": 1})

used = {entry["condition"] for entry in conditional}
assert used == set(names), set(names) ^ used
document = {
    "schema_version": 1,
    "condition_definitions": [{"name": name, "argv": argv, "home": "inherit", "description": description}
                              for name, argv, description in definitions],
    "conditional": conditional,
}
Path(sys.argv[2]).write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(len(definitions), "definitions,", len(conditional), "conditional entries")
