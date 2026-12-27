"""Provide a private interpreter-only PATH prefix to standalone test fixtures."""

import atexit
import os
from pathlib import Path
import subprocess
import sys
import tempfile


if sys.version_info < (3, 11):
    raise RuntimeError("Python 3.11 or newer is required")
PYTHON = str(Path(sys.executable).resolve(strict=True))
BASH = subprocess.check_output(
    ["bash", "-c", '(( BASH_VERSINFO[0] * 100 + BASH_VERSINFO[1] >= 501 )) || exit 3; printf %s "$BASH"'],
    text=True,
)
BASH = str(Path(BASH).resolve(strict=True))

# Keep the links outside snapshot roots and alive until every fixture has finished.
_tools = tempfile.TemporaryDirectory(prefix="fixture-interpreters-")
atexit.register(_tools.cleanup)
directory = Path(_tools.name).resolve()
(directory / "python3").symlink_to(PYTHON)
(directory / "bash").symlink_to(BASH)
RESTRICTED_PATH = os.pathsep.join((str(directory), "/usr/bin", "/bin"))
