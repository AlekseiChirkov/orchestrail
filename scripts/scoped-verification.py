#!/usr/bin/env python3
"""Check the runtime before loading the private review preparation engine.

Usage: python3 -I scripts/scoped-verification.py version|prepare [options].
This entry point parses on Python 3.4+, which introduced isolated mode.
Unsupported runtimes print one canonical JSON error and exit 4. Supported
runtimes delegate to the adjacent engine without writing bytecode files.
"""

import json
import sys
from types import ModuleType


def version_supported(version_info: "tuple[int, ...]") -> bool:
    return version_info[:2] >= (3, 11)


def load_engine() -> ModuleType:
    """Load modern syntax only after main has accepted the current runtime."""
    import importlib.util
    import os

    path = os.path.join(os.path.dirname(os.path.realpath(__file__)),
                        "scoped_verification_engine.py")
    name = "_orchestrail_scoped_verification_engine"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    previous = sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


def unavailable(subcommand: str, detail: str) -> int:
    result = {"ok": False, "subcommand": subcommand,
              "error": "runtime-unavailable", "detail": detail}
    if subcommand == "run":
        result["started"] = False
    encoded = (json.dumps(result, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":")) + "\n").encode("utf-8")
    sys.stdout.buffer.write(encoded)
    return 4


def main(argv: "list[str] | None" = None, *,
         version_info: "tuple[int, ...] | None" = None) -> int:
    values = list(sys.argv[1:] if argv is None else argv)
    subcommand = values[0] if values else ""
    actual_version = tuple(sys.version_info)
    selected_version = actual_version if version_info is None else version_info
    if not version_supported(actual_version) or not version_supported(selected_version):
        return unavailable(subcommand, "Python 3.11 or newer is required")
    try:
        engine = load_engine()
    except (ImportError, OSError, SyntaxError):
        return unavailable(subcommand, "Cannot load the verification engine")
    return engine.dispatch(values)


if __name__ == "__main__":
    raise SystemExit(main())
