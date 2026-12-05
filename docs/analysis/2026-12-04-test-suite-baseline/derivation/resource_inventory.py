"""Heuristic resource inventory per unit and per contract validator acceptance group.

Scans each unit source and each file an acceptance group runs for markers of shared
resources and prints a JSON document {scope: {category: [path:line, ...]}}.
Usage: python3 resource_inventory.py <repo root> <output json>
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
CATEGORIES = {
    "home_xdg": re.compile(r"""["'](HOME|XDG_[A-Z_]+|GIT_CONFIG_GLOBAL)["']\s*[:\]=]|\b(HOME|XDG_CONFIG_HOME|XDG_STATE_HOME|XDG_DATA_HOME)=|Path\.home\(\)|expanduser\("""),
    "fixed_paths": re.compile(r"""["']/(tmp|var/tmp|dev/shm|run)/|~/\.(claude|codex|config)"""),
    "ports": re.compile(r"""\bsocket\.socket\(|\.bind\(\(|\bhttp\.server\b|\blisten\(|127\.0\.0\.1|localhost:"""),
    "locks": re.compile(r"""\bflock\b|fcntl\.(flock|lockf)|\.lock["')]"""),
    "real_time": re.compile(r"""time\.sleep\(|\bsleep [0-9.]+|assert(Less|LessEqual|Greater|GreaterEqual)\([^)]*(elapsed|duration|seconds|time)"""),
    "source_writes": re.compile(r"""(REPO_ROOT|SOURCE_ROOT|REPOSITORY|ROOT)\s*/\s*[^\n]*\.(write_text|write_bytes|mkdir|touch|unlink)\(|>\s*"?\$REPO_ROOT/"""),
}


def scan(paths: list[str]) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {name: [] for name in CATEGORIES}
    for path in paths:
        text = (ROOT / path).read_text(encoding="utf-8", errors="replace").split("\n")
        for number, line in enumerate(text, 1):
            for name, pattern in CATEGORIES.items():
                if pattern.search(line):
                    found[name].append(f"{path}:{number}")
    return found


definition = json.loads((ROOT / "scripts/test-set.json").read_text(encoding="utf-8"))
result: dict[str, dict] = {}
for unit in definition["units"]:
    if unit["kind"] == "validator":
        continue
    result["unit " + unit["id"]] = scan([unit["source"]])
groups = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
for name, files in groups.items():
    result["group " + name] = scan(files) if files else {key: [] for key in CATEGORIES}
Path(sys.argv[3]).write_text(json.dumps(result, indent=1), encoding="utf-8")
for scope, categories in result.items():
    print(f"{scope:52s} " + " ".join(f"{key}={len(value)}" for key, value in categories.items()))
