"""Verify the local source boundary for CodeGraph v1.6.7.

build_snapshot(root, scope_bytes, destination=None, *, deadline=None) returns a Snapshot.
The optional destination is an empty private physical directory in the caller's managed
cache, outside every checkout. Discard it on any error. Without it, no files are written.
A deadline is an absolute monotonic timestamp. ScopeError.reason uses the CLI vocabulary.
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from functools import lru_cache
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import struct
import subprocess
import time

from atomic_filesystem import directory_path


class ScopeError(Exception):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class Snapshot:
    root: Path
    root_identity: tuple[int, int]
    common_dir: Path | None
    common_identity: tuple[int, int] | None
    scope_id: str
    snapshot_id: str
    paths: tuple[str, ...]


DIRECTORY = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
REGULAR = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
SOURCE_LIMIT = 4 * 1024 * 1024
POLICY_LIMIT = 8 * 1024 * 1024
INDEX_LIMIT = 256 * 1024 * 1024
CHUNK = 65536

# From the pinned release's extraction/grammars.ts and extraction/index.ts.
EXTENSIONS = frozenset("""
ts tsx mts cts ets js mjs cjs xsjs xsjslib jsx py pyw go rs java c h cpp cc cxx hpp hxx cs
cshtml razor php module install theme inc yml yaml twig rb rake swift kt kts dart liquid svelte
vue astro r pas dpr dpk lpr dfm fmx scala sc lua luau m mm sol cfc cfm cfs metal cu cuh nix xml
cbl cob cobol cpy vb erl hrl escript properties tf tfvars tofu
""".split())
SKIP_DIRS = frozenset("""
.git .codegraph node_modules bower_components jspm_packages web_modules .yarn .pnpm-store
.next .nuxt .svelte-kit .turbo .vite .parcel-cache .angular .docusaurus storybook-static .vinxi
.nitro out-tsc .vercel .netlify .wrangler dist build out .output coverage .nyc_output __pycache__
__pypackages__ .venv venv .pixi .pdm-build .mypy_cache .pytest_cache .ruff_cache .tox .nox
.hypothesis .ipynb_checkpoints .eggs target .gradle obj vendor .build pods carthage deriveddata
.swiftpm .dart_tool .pub-cache .cxx .externalnativebuild vcpkg_installed .bloop .metals
lua_modules .luarocks __history __recovery .cache
""".split())
RESOURCE_TYPES = ("anim", "color", "drawable", "font", "layout", "menu", "mipmap", "navigation",
                  "transition", "values", "xml")
HAND_WRITTEN = re.compile(r"\.(?:[mc]?ts|tsx|ets|jsx|vue|svelte|astro|go|cs|rs)$", re.I)
DECLARATION = re.compile(r"\.d\.(?:[mc]?ts|ets)$", re.I)
# Git wildmatch operates on bytes in the C locale. System fnmatch may
# interpret UTF-8 as characters, even for a process using the C locale.
ASCII_CLASSES = {
    b"alnum": bytes.isalnum, b"alpha": bytes.isalpha, b"blank": lambda c: c in (b" ", b"\t"),
    b"cntrl": lambda c: c[0] < 32 or c[0] == 127, b"digit": bytes.isdigit,
    b"graph": lambda c: 33 <= c[0] <= 126, b"lower": bytes.islower,
    b"print": lambda c: 32 <= c[0] <= 126,
    b"punct": lambda c: 33 <= c[0] <= 126 and not c.isalnum(),
    b"space": bytes.isspace, b"upper": bytes.isupper,
    b"xdigit": lambda c: c in b"0123456789abcdefABCDEF",
}


def require(condition, reason="scope-unverified"):
    if not condition:
        raise ScopeError(reason)


def remaining(deadline):
    seconds = deadline - time.monotonic()
    require(seconds > 0, "timeout")
    return seconds


def json_object(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result)
            result[key] = value
        return result

    try:
        require(isinstance(raw, bytes) and 0 < len(raw) <= POLICY_LIMIT)
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                           parse_constant=lambda _: require(False))
        require(isinstance(value, dict))
        return value
    except (ValueError, RecursionError) as error:
        raise ScopeError("scope-unverified") from error


def parse_scope(raw):
    obj = json_object(raw)
    require(set(obj) == {"version", "root_kind", "allow", "exclude", "external_controls"})
    require(type(obj["version"]) is int and obj["version"] == 1)
    require(obj["root_kind"] in ("git", "explicit-non-git"))
    for key in ("allow", "exclude", "external_controls"):
        values = obj[key]
        if key == "allow" and values is None:
            continue
        require(isinstance(values, list))
        for value in values:
            require(isinstance(value, str) and value and "\0" not in value)
            try:
                value.encode("utf-8")
            except UnicodeError as error:
                raise ScopeError("scope-unverified") from error
            absolute = key == "external_controls"
            require(value.startswith("/") == absolute)
            require(all(part not in ("", ".", "..") for part in value.split("/")[int(absolute):]))
    require(obj["root_kind"] == "git" or not obj["external_controls"])
    return obj


def below(relative, prefixes):
    return any(relative == p or relative.startswith(p + "/") for p in prefixes)


def identity(info):
    require(info is not None, "stale")
    return (info.st_dev, info.st_ino)


def stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


@contextmanager
def directory(path):
    """Resolve every directory component using non-following opens."""
    require(path.is_absolute() and ".." not in path.parts)
    fd = os.open("/", DIRECTORY)
    try:
        for name in path.parts[1:]:
            child = os.open(name, DIRECTORY, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


def verified_directory_path(fd):
    """Get the filesystem's spelling and verify it still names the open directory."""
    try:
        path = Path(directory_path(fd))
        require(path.is_absolute() and ".." not in path.parts, "stale")
        with directory(path) as observed:
            require(os.path.samestat(os.fstat(fd), os.fstat(observed)), "stale")
        return path
    except FileNotFoundError as error:
        raise ScopeError("stale") from error


def inspect(path):
    try:
        with directory(path.parent) as fd:
            return os.stat(path.name, dir_fd=fd, follow_symlinks=False)
    except FileNotFoundError:
        return None


def read_entry(parent, name, observed, limit, deadline, reason):
    fd = os.open(name, REGULAR, dir_fd=parent)
    try:
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and stamp(info) == observed, reason)
        require(info.st_size <= limit, reason)
        result = bytearray()
        while len(result) <= info.st_size:
            remaining(deadline)
            block = os.read(fd, min(CHUNK, info.st_size + 1 - len(result)))
            if not block:
                break
            result.extend(block)
        require(len(result) == info.st_size and stamp(os.fstat(fd)) == observed, reason)
        return bytes(result)
    finally:
        os.close(fd)


def source_bytes(root_fd, relative, observed, controls):
    parts = relative.split("/")
    fd = os.dup(root_fd)
    folder = controls.root
    try:
        for name in parts[:-1]:
            child = os.open(name, DIRECTORY, dir_fd=fd)
            os.close(fd)
            fd = child
            folder /= name
            require(stamp(os.fstat(fd)) == controls.observed[folder], "stale")
        controls.verify_for(folder)
        return read_entry(fd, parts[-1], observed, SOURCE_LIMIT, controls.deadline, "stale")
    finally:
        os.close(fd)


class Controls:
    def __init__(self, root, scope, deadline):
        self.root = root
        self.scope = scope
        self.deadline = deadline
        self.metadata = set()
        self.observed = {}
        self.policy_digests = {}
        self.fixed = set()
        self.control_files = set()
        self.denied_entries = set()
        for name in scope["exclude"]:
            current = inspect(root / name)
            if current:
                self.denied_entries.add(identity(current))

    def denied(self, relative, current):
        return below(relative, self.scope["exclude"]) or identity(current) in self.denied_entries

    def get(self, path, *, required=False, limit=POLICY_LIMIT, fingerprint=True):
        remaining(self.deadline)
        try:
            current = inspect(path)
        except OSError as error:
            raise ScopeError("scope-unverified") from error
        self.observed[path] = stamp(current) if current else None
        if current is None:
            require(not required)
            return None
        if path.is_relative_to(self.root):
            relative = path.relative_to(self.root)
            require(not self.denied(relative.as_posix(), current))
            for parent in relative.parents:
                if parent != Path("."):
                    info = inspect(self.root / parent)
                    require(info and not self.denied(parent.as_posix(), info))
        else:
            granted = self.scope["external_controls"]
            require(str(path) in granted or any(str(base) in granted and path.is_relative_to(base)
                                                 for base in self.metadata))
        require(stat.S_ISREG(current.st_mode))
        try:
            with directory(path.parent) as fd:
                content = read_entry(fd, path.name, self.observed[path], limit, self.deadline, "scope-unverified")
        except OSError as error:
            raise ScopeError("scope-unverified") from error
        self.control_files.add(identity(current))
        if fingerprint:
            self.policy_digests[str(path)] = hashlib.sha256(content).hexdigest()
        return content

    def verify_for(self, folder):
        paths = self.fixed.copy()
        while folder.is_relative_to(self.root):
            paths.update((folder, folder / ".git", folder / ".gitignore"))
            folder = folder.parent
        self.verify(paths.intersection(self.observed))

    def verify(self, paths=None):
        for path in self.observed if paths is None else paths:
            before = self.observed[path]
            remaining(self.deadline)
            current = inspect(path)
            require((stamp(current) if current else None) == before, "stale")


def git_index(raw, hash_name, deadline):
    """Read Git index v2–v4 path/mode entries without asking Git to inspect the checkout."""
    paths, gitlinks = set(), set()
    if raw is None:
        return paths, gitlinks
    width = hashlib.new(hash_name).digest_size
    require(len(raw) >= 12 + width and raw[:4] == b"DIRC")
    version, count = struct.unpack_from(">II", raw, 4)
    require(version in (2, 3, 4))
    end = len(raw) - width
    require(hashlib.new(hash_name, memoryview(raw)[:end]).digest() == raw[end:])
    cursor = 12
    previous = b""
    for _ in range(count):
        remaining(deadline)
        start = cursor
        require(cursor + 42 + width <= end)
        mode = struct.unpack_from(">I", raw, cursor + 24)[0]
        flags = struct.unpack_from(">H", raw, cursor + 40 + width)[0]
        cursor += 42 + width
        if flags & 0x4000:
            require(version >= 3 and cursor + 2 <= end)
            extended = struct.unpack_from(">H", raw, cursor)[0]
            # A skipped working-tree ignore file can be supplied from an object.
            # Intent-to-add is the only extended flag supported without that read.
            require(extended & ~0x2000 == 0)
            cursor += 2
        prefix = b""
        if version == 4:
            require(cursor < end)
            byte = raw[cursor]
            cursor += 1
            remove = byte & 0x7f
            while byte & 0x80:
                require(cursor < end and remove <= len(previous))
                byte = raw[cursor]
                cursor += 1
                remove = ((remove + 1) << 7) | (byte & 0x7f)
            require(remove <= len(previous))
            prefix = previous[:len(previous) - remove]
        stop = raw.find(b"\0", cursor, end)
        require(stop >= cursor)
        name = prefix + raw[cursor:stop]
        previous = name
        cursor = stop + 1
        if version < 4:
            cursor = start + ((cursor - start + 7) // 8 * 8)
        require(cursor <= end and name and not name.startswith(b"/"))
        require(all(part not in (b"", b".", b"..") for part in name.rstrip(b"/").split(b"/")))
        if mode == 0o160000:
            gitlinks.add(os.fsdecode(name))
        elif stat.S_ISREG(mode) or stat.S_ISLNK(mode):
            paths.add(os.fsdecode(name))
        else:
            raise ScopeError("scope-unverified")
    while cursor < end:
        require(cursor + 8 <= end)
        signature = raw[cursor:cursor + 4]
        size = struct.unpack_from(">I", raw, cursor + 4)[0]
        # Lowercase extensions are required, e.g. split/sparse indexes.
        require(65 <= signature[0] <= 90)
        cursor += 8 + size
    require(cursor == end)
    return paths, gitlinks


def config_entries(raw, deadline):
    """Use Git's config grammar on already-authorized bytes, with includes disabled."""
    if not raw:
        return []
    env = {"PATH": os.defpath if "PATH" not in os.environ else os.environ["PATH"],
           "HOME": "/dev/null", "GIT_DIR": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CONFIG_GLOBAL": "/dev/null", "LC_ALL": "C"}
    try:
        result = subprocess.run(["git", "config", "--no-includes", "--file", "-", "--null", "--list"],
                                input=raw, capture_output=True, cwd="/", env=env,
                                timeout=remaining(deadline), check=False)
    except subprocess.TimeoutExpired as error:
        raise ScopeError("timeout") from error
    require(result.returncode == 0)
    config = []
    for entry in result.stdout.split(b"\0"):
        remaining(deadline)
        if entry:
            key, separator, value = entry.partition(b"\n")
            key = key.decode().lower()
            config.append((key, value.decode() if separator else "true"))
    return config


def read_config(controls, path, required=False, depth=0):
    require(path.is_absolute() and ".." not in path.parts and depth <= 10)
    values = {}
    for key, value in config_entries(controls.get(path, required=required), controls.deadline):
        require(not key.startswith("includeif."))
        if key == "include.path":
            require(value and not value.startswith("%("))
            if value.startswith("~"):
                require(value.startswith("~/"))
                include = Path.home() / value[2:]
            else:
                include = path.parent / value
            values.update(read_config(controls, include, depth=depth + 1))
        else:
            values[key] = value
    return values


def git_bool(value):
    require(value.lower() in ("true", "yes", "on", "1", "false", "no", "off", "0", ""))
    return value.lower() in ("true", "yes", "on", "1")


def control_name(raw):
    require(raw and b"\0" not in raw and b"\n" not in raw.rstrip(b"\r\n"))
    return raw.rstrip(b"\r\n").decode("utf-8")


def physical_control_path(base, encoded):
    # Check the spelling from Git, including every component before a "..".
    # Lexically collapsing a symlink/.. pair could select a different repository.
    path = base / encoded
    current = Path("/")
    for name in path.parts[1:]:
        info = inspect(current) if current != Path("/") else None
        require(current == Path("/") or (info and stat.S_ISDIR(info.st_mode)))
        if name == "..":
            current = current.parent
        else:
            current /= name
            info = inspect(current)
            require(info and not stat.S_ISLNK(info.st_mode))
    return current


def git_policy(controls):
    root = controls.root
    marker = root / ".git"
    marker_info = inspect(marker)
    require(marker_info is not None, "invalid-root")
    if stat.S_ISDIR(marker_info.st_mode):
        work = common = marker
    else:
        raw = controls.get(marker, required=True)
        require(raw.startswith(b"gitdir: "))
        work = physical_control_path(root, control_name(raw[8:]))
        common = work.parent.parent if work.parent.name == "worktrees" else work
    require(all((info := inspect(common / name)) and stat.S_ISDIR(info.st_mode)
                for name in ("objects", "refs")))
    controls.metadata = {work, common}
    for declared in controls.scope["external_controls"]:
        path = Path(declared)
        current = inspect(path)
        if current:
            require(stat.S_ISREG(current.st_mode) or
                    (stat.S_ISDIR(current.st_mode) and path in controls.metadata))
    if work != common:
        link = control_name(controls.get(work / "gitdir", required=True))
        require(physical_control_path(work, link) == marker)
        link = control_name(controls.get(work / "commondir", required=True))
        require(physical_control_path(work, link) == common)
    head = controls.get(work / "HEAD", required=True, fingerprint=False)
    require(re.fullmatch(rb"(?:ref: refs/[^\x00-\x20]+|[0-9a-f]{40}|[0-9a-f]{64})\n?", head))
    require(os.environ.get("GIT_CONFIG_COUNT", "0") in ("", "0"))
    require(not any(os.environ.get(key) for key in ("GIT_CONFIG", "GIT_CONFIG_PARAMETERS",
                "GIT_DIR", "GIT_COMMON_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")))
    home = Path.home()
    xdg = Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config")
    require(home.is_absolute() and xdg.is_absolute())
    configs = []
    if not git_bool(os.environ.get("GIT_CONFIG_NOSYSTEM", "false")):
        # Git may be built with an arbitrary system-config path. A caller which
        # established it can pass that actual path explicitly in GIT_CONFIG_SYSTEM.
        system_file = os.environ.get("GIT_CONFIG_SYSTEM")
        require(system_file)
        if system_file != os.devnull:
            configs.append(Path(system_file))
    global_file = os.environ.get("GIT_CONFIG_GLOBAL")
    if global_file is None:
        configs.extend([xdg / "git/config", home / ".gitconfig"])
    elif global_file != os.devnull:
        configs.append(Path(global_file))
    configs.append(common / "config")
    values = {}
    for path in configs:
        require(path.is_absolute() and ".." not in path.parts)
        values.update(read_config(controls, path, required=path == common / "config"))
    if git_bool(values.get("extensions.worktreeconfig", "false")):
        values.update(read_config(controls, work / "config.worktree"))
    configured_root = values.get("core.worktree")
    if configured_root:
        require(physical_control_path(work, configured_root) == root, "invalid-root")
    elif work == common and work != marker:
        raise ScopeError("scope-unverified")
    require(work != common or not git_bool(values.get("core.bare", "false")), "invalid-root")
    require(set(k for k in values if k.startswith("extensions.")) <=
            {"extensions.objectformat", "extensions.worktreeconfig", "extensions.refstorage"})
    hash_name = values.get("extensions.objectformat", "sha1")
    require(hash_name in ("sha1", "sha256"))
    filename = values.get("core.excludesfile")
    if filename:
        require(not filename.startswith("%(") and (not filename.startswith("~") or filename.startswith("~/")))
        exclude_path = Path(os.path.expanduser(filename))
        if not exclude_path.is_absolute():
            exclude_path = root / exclude_path
    else:
        exclude_path = xdg / "git/ignore"
    require(".." not in exclude_path.parts)
    external = b"" if str(exclude_path) == os.devnull else controls.get(exclude_path) or b""
    local = controls.get(common / "info/exclude") or b""
    tracked, links = git_index(controls.get(work / "index", limit=INDEX_LIMIT, fingerprint=False), hash_name, controls.deadline)
    return common, tracked, links, [external, local], git_bool(values.get("core.ignorecase", "false"))


@lru_cache(maxsize=4096)
def component_pattern(pattern, fold):
    """Compile a Git path component to byte tokens. None matches any byte string."""
    tokens = []
    cursor = 0
    while cursor < len(pattern):
        item = pattern[cursor]
        cursor += 1
        if item == ord("*"):
            if not tokens or tokens[-1] is not None:
                tokens.append(None)
        elif item == ord("?"):
            tokens.append(range(256))
        elif item != ord("["):
            if item == ord("\\"):
                require(cursor < len(pattern))
                item = pattern[cursor]
                cursor += 1
            elif fold and 65 <= item <= 90:
                item += 32
            tokens.append((item,))
        else:
            negate = pattern[cursor:cursor+1] in (b"!", b"^")
            cursor += int(negate)
            chars = set()
            previous = None
            while cursor < len(pattern):
                item = pattern[cursor]
                cursor += 1
                if item == ord("]") and chars:
                    break
                if item == ord("[") and pattern[cursor:cursor+1] == b":":
                    end = pattern.find(b":]", cursor + 1)
                    require(end != -1)
                    name = pattern[cursor + 1:end]
                    predicate = ASCII_CLASSES.get(b"lower" if fold and name == b"upper" else name)
                    require(predicate is not None)
                    chars.update(b for b in range(128) if predicate(bytes([b])))
                    cursor = end + 2
                    previous = None
                elif item == ord("-") and previous is not None and pattern[cursor:cursor+1] != b"]":
                    if pattern[cursor:cursor+1] == b"\\":
                        cursor += 1
                    require(cursor < len(pattern))
                    span = range(previous, pattern[cursor] + 1)
                    chars.update(span)
                    if fold:
                        chars.update(ch + 32 for ch in span if 65 <= ch <= 90)
                    cursor += 1
                    previous = None
                else:
                    if item == ord("\\"):
                        require(cursor < len(pattern))
                        item = pattern[cursor]
                        cursor += 1
                    chars.add(item)
                    previous = item
            else:
                raise ScopeError("scope-unverified")
            tokens.append(frozenset(range(256)).difference(chars) if negate else frozenset(chars))
    return tuple(tokens)


def component_matches(pattern, name, fold):
    tokens = component_pattern(pattern, fold)
    index = offset = 0
    star = -1
    backtrack = 0
    while offset < len(name):
        if index < len(tokens) and tokens[index] is None:
            star, backtrack = index, offset
            index += 1
        elif index < len(tokens) and name[offset] in tokens[index]:
            index += 1
            offset += 1
        elif star >= 0:
            backtrack += 1
            offset, index = backtrack, star + 1
        else:
            return False
    return all(token is None for token in tokens[index:])


@dataclass(frozen=True)
class Rule:
    base: str
    parts: tuple[bytes, ...]
    basename: bool
    directory_only: bool
    negated: bool
    fold: bool

    def matches(self, path, is_dir):
        if self.directory_only and not is_dir:
            return False
        parts = os.fsencode(path[len(self.base):]).split(b"/")
        if self.fold:
            parts = [part.lower() for part in parts]
        if self.basename:
            return component_matches(self.parts[0], parts[-1], self.fold)
        # Git's ** consumes zero or more complete path components. A terminal
        # slash-double-star consumes at least one component below the directory.
        possible = {0}
        for index, pattern in enumerate(self.parts):
            if not possible:
                return False
            if len(pattern) >= 2 and not pattern.strip(b"*"):
                start = min(possible) + int(index == len(self.parts) - 1)
                possible = set(range(start, len(parts) + 1))
            else:
                possible = {n + 1 for n in possible if n < len(parts)
                            and component_matches(pattern, parts[n], self.fold)}
        return len(parts) in possible


def rules(raw, base, fold=False):
    require(b"\0" not in raw)
    result = []
    for line in raw.removeprefix(b"\xef\xbb\xbf").split(b"\n"):
        require(len(line) <= 8192)
        line = line.removesuffix(b"\r")
        while line.endswith(b" "):
            preceding = line[:-1]
            if (len(preceding) - len(preceding.rstrip(b"\\"))) % 2:
                break
            line = preceding
        if not line or line.startswith(b"#"):
            continue
        negated = line.startswith(b"!")
        if negated:
            line = line[1:]
        directory_only = line.endswith(b"/")
        line = line.removesuffix(b"/")
        if not line:
            continue
        basename = b"/" not in line
        line = line.removeprefix(b"/")
        components = tuple(line.split(b"/"))
        for pattern in components:
            component_pattern(pattern, fold)
        result.append(Rule(base, components, basename, directory_only, negated, fold))
    return result


def ignored(path, is_dir, patterns):
    for rule in reversed(patterns):
        if rule.matches(path, is_dir):
            return not rule.negated
    return False


def skipped_dir(parts):
    name = parts[-1]
    if name == "build" and "src" in parts[:-1]:
        return False
    return (name in SKIP_DIRS or name.startswith(".codegraph-") or name.endswith(".egg-info") or name.startswith(("bazel-", "cmake-build-"))
            or (len(parts) > 1 and parts[-2] == "res" and name.startswith(RESOURCE_TYPES)))


def supported(root, rel, scope):
    parts = rel.lower().split("/")
    filename = parts[-1]
    for index, part in enumerate(parts[:-1]):
        if part == "build" and "src" in parts[:index]:
            jvm = any(parts[n] == "src" and parts[n + 2] in ("java", "kotlin", "scala")
                      for n in range(index - 2))
            if not jvm and (not HAND_WRITTEN.search(filename) or DECLARATION.search(filename)):
                return False
    if rel.endswith(".routes") or rel == "conf/routes" or rel.endswith("/conf/routes"):
        return True
    if filename.endswith((".app", ".app.src")):
        return True
    if "." in filename and filename.rsplit(".", 1)[1] in EXTENSIONS:
        return True
    if filename.endswith(".json"):
        original = rel.split("/")
        for index in range(len(parts) - 2, -1, -1):
            if parts[index] in ("templates", "sections"):
                for marker in ("layout/theme.liquid", "config/settings_schema.json"):
                    name = "/".join([*original[:index], marker])
                    if not below(name, scope["exclude"]):
                        info = inspect(root / name)
                        if info and stat.S_ISREG(info.st_mode):
                            return True
    return False


def projection_file(destination, expected_id, relative, body, deadline):
    # Retain directory descriptors while descending; never follow or overwrite
    # entries supplied by another party.
    with directory(destination) as base:
        require(identity(os.fstat(base)) == expected_id, "index-unavailable")
        fd = os.dup(base)
        try:
            parts = relative.split("/")
            for name in parts[:-1]:
                try:
                    os.mkdir(name, 0o700, dir_fd=fd)
                except FileExistsError:
                    pass
                child = os.open(name, DIRECTORY, dir_fd=fd)
                os.close(fd)
                fd = child
            output = os.open(parts[-1], os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                             0o600, dir_fd=fd)
            try:
                view = memoryview(body)
                while view:
                    remaining(deadline)
                    written = os.write(output, view[:CHUNK])
                    require(written > 0, "index-unavailable")
                    view = view[written:]
            finally:
                os.close(output)
        finally:
            os.close(fd)


def same_directory_entry(root, indexed, actual):
    """Require each alternate spelling to resolve to the enumerated directory entry."""
    folder = root
    for stored, live in zip(indexed.split("/"), actual.split("/"), strict=True):
        if stored != live:
            with directory(folder) as fd:
                try:
                    looked_up = os.stat(stored, dir_fd=fd, follow_symlinks=False)
                    enumerated = os.stat(live, dir_fd=fd, follow_symlinks=False)
                except FileNotFoundError:
                    return False
                if identity(looked_up) != identity(enumerated):
                    return False
                # Distinct names can hard-link one inode on a case-sensitive volume.
                if stored in os.listdir(fd):
                    return False
        folder /= live
    return True


class IndexEntries:
    def __init__(self, tracked, links):
        self.kinds = {}
        for name in tracked:
            parent = name.rpartition("/")[0]
            while parent and parent not in self.kinds:
                self.kinds[parent] = "directory"
                parent = parent.rpartition("/")[0]
        self.kinds.update(dict.fromkeys(tracked, "source"))
        self.kinds.update(dict.fromkeys(links, "gitlink"))
        self.spellings = {}
        for name in self.kinds:
            self.spellings.setdefault(name.casefold(), []).append(name)

    def kind(self, root, relative):
        spellings = self.spellings.get(relative.casefold(), ())
        if len(spellings) == 1 and spellings[0] == relative:
            return self.kinds[relative]
        kinds = {self.kinds[name] for name in spellings
                 if name == relative or same_directory_entry(root, name, relative)}
        require(len(kinds) <= 1)
        return next(iter(kinds), None)


def selected_files(controls, tracked, links, inherited, fold):
    root, scope = controls.root, controls.scope
    allow = scope["allow"]
    project = controls.get(root / "codegraph.json")
    controls.fixed = set(controls.observed)
    patterns_config = json_object(project).get("exclude", []) if project is not None else []
    require(isinstance(patterns_config, list))
    project_rules = []
    for pattern in patterns_config:
        require(isinstance(pattern, str) and "\n" not in pattern and "\r" not in pattern)
        # The provider interprets project patterns as JavaScript strings. Only
        # share the byte matcher when its syntax has the same meaning there.
        require(pattern.isascii() and not any(char in pattern for char in "[]\\"))
        project_rules.extend(rules(pattern.encode(), "", True))
    character_wildcard = any("?" in value for value in patterns_config)
    indexed = IndexEntries(tracked, links)
    sources = {}
    initial = []
    for content in inherited:
        initial.extend(rules(content, "", fold))
    pending = [("", initial, False)]
    while pending:
        remaining(controls.deadline)
        prefix, parent_rules, parent_ignored = pending.pop()
        folder = root / prefix
        if prefix:
            nested = folder / ".git"
            if inspect(nested) is not None:
                continue
            controls.observed[nested] = None
        patterns = parent_rules
        if not parent_ignored:
            local = controls.get(folder / ".gitignore")
            if local:
                patterns = parent_rules + rules(local, prefix + "/" if prefix else "", fold)
        with directory(folder) as fd, os.scandir(fd) as entries:
            controls.observed[folder] = stamp(os.fstat(fd))
            for entry in entries:
                remaining(controls.deadline)
                name = entry.name
                try:
                    name.encode("utf-8")
                except UnicodeError:
                    continue
                rel = prefix + "/" + name if prefix else name
                if (name in (".git", ".gitignore", "codegraph.json")
                        or below(rel, scope["exclude"])):
                    continue
                info = entry.stat(follow_symlinks=False)
                if controls.denied(rel, info) or identity(info) in controls.control_files:
                    continue
                is_dir = stat.S_ISDIR(info.st_mode)
                if allow is not None and not below(rel, allow):
                    if not is_dir or not any(path.startswith(rel + "/") for path in allow):
                        continue
                if is_dir and skipped_dir(rel.lower().split("/")):
                    continue
                if character_wildcard and not rel.isascii():
                    raise ScopeError("scope-unverified")
                if ignored(rel, is_dir, project_rules):
                    continue
                kind = indexed.kind(root, rel)
                if kind == "gitlink":
                    continue
                rejected = parent_ignored or ignored(rel, is_dir, patterns)
                if is_dir:
                    if not rejected or kind == "directory":
                        pending.append((rel, patterns, rejected))
                elif (stat.S_ISREG(info.st_mode) and info.st_size <= SOURCE_LIMIT
                      and (not rejected or kind == "source") and supported(root, rel, scope)):
                    sources[rel] = stamp(info)
    # A policy discovered in a later directory may identify an earlier candidate.
    final_controls = frozenset(controls.control_files)
    return {path: observed for path, observed in sources.items() if observed[:2] not in final_controls}


def physical_root(request: str | Path, *, verify_spelling: bool = False) -> Path:
    try:
        raw = os.fspath(request)
        require(isinstance(raw, str) and raw.startswith("/") and "\0" not in raw, "invalid-root")
        raw.encode("utf-8")
        root = Path(raw).resolve(strict=True)
        if verify_spelling:
            with directory(root) as root_fd:
                root = verified_directory_path(root_fd)
        str(root).encode("utf-8")
        # The longest defined empty response uses an unavailable status and a
        # 17-byte reason (index-unavailable, permission-denied or unsupported-input).
        envelope = {"version": 1, "root": str(root), "status": "unavailable",
                    "reason": "index-unavailable", "matches": []}
        require(len(json.dumps(envelope, ensure_ascii=False, separators=(",", ":")).encode()) + 1 <= 8192,
                "invalid-root")
        require(root.is_dir() and root != root.parent, "invalid-root")
        return root
    except (ValueError, OSError, RuntimeError) as error:
        if isinstance(error, PermissionError):
            raise ScopeError("permission-denied") from error
        raise ScopeError("invalid-root") from error


def destination_id(destination, root):
    try:
        require(destination.is_absolute() and not destination.is_relative_to(root), "index-unavailable")
        require(destination.resolve(strict=True) == destination, "index-unavailable")
        with directory(destination) as fd:
            require(not verified_directory_path(fd).is_relative_to(root), "index-unavailable")
            info = os.fstat(fd)
            require(info.st_uid == os.getuid() and not info.st_mode & 0o077, "index-unavailable")
            require(not os.listdir(fd), "index-unavailable")
        require(not any(inspect(path / ".git") is not None for path in (destination, *destination.parents)),
                "index-unavailable")
        return identity(info)
    except OSError as error:
        raise ScopeError("index-unavailable") from error


def build_snapshot(root: Path | str, scope: bytes, destination: Path | str | None = None, *,
                   deadline: float | None = None) -> Snapshot:
    """Read current eligible source and optionally copy it into a verified private directory."""
    deadline = time.monotonic() + 120 if deadline is None else deadline
    require(isinstance(deadline, (float, int)) and math.isfinite(deadline), "timeout")
    remaining(deadline)
    declaration = parse_scope(scope)
    root = physical_root(root)
    try:
        with directory(root) as root_fd:
            stored = verified_directory_path(root_fd)
            if stored != root:
                root = physical_root(stored)
            controls = Controls(root, declaration, deadline)
            root_id = identity(os.fstat(root_fd))
            common = None
            tracked, links, inherited, fold = set(), set(), [], False
            if declaration["root_kind"] == "git":
                common, tracked, links, inherited, fold = git_policy(controls)
            else:
                require(not any(inspect(path / ".git") is not None for path in (root, *root.parents)),
                        "invalid-root")
            common_id = identity(inspect(common)) if common else None
            sources = selected_files(controls, tracked, links, inherited, fold)
            require(sources, "unsupported-input")
            if destination is not None:
                destination = Path(destination)
                dest_id = destination_id(destination, root)
            controls.verify()
            digest = hashlib.sha256()
            names = []
            for rel, observed in sorted(sources.items()):
                remaining(deadline)
                require(identity(os.stat(root, follow_symlinks=False)) == root_id, "stale")
                body = source_bytes(root_fd, rel, observed, controls)
                if rel.lower().endswith(".ts"):
                    head = body[:188 * 16]
                    if (len(head) > 188 * 15 and all(head[n * 188] == 0x47 for n in range(16))
                            and sum(b < 32 and not 9 <= b <= 13 for b in head) * 64 >= len(head)):
                        continue
                names.append(rel)
                digest.update(rel.encode("utf-8") + b"\0" + hashlib.sha256(body).digest())
                if destination is not None:
                    projection_file(destination, dest_id, rel, body, deadline)
            require(names, "unsupported-input")
            controls.verify()
            remaining(deadline)
            require(identity(os.stat(root, follow_symlinks=False)) == root_id, "stale")
            if common:
                require(identity(inspect(common)) == common_id, "stale")
            for rel, observed in sources.items():
                remaining(deadline)
                info = inspect(root / rel)
                require(info and stamp(info) == observed, "stale")
            policy = [declaration, controls.policy_digests]
            scope_hash = hashlib.sha256(json.dumps(policy, sort_keys=True).encode()).hexdigest()
            return Snapshot(root, root_id, common, common_id, scope_hash, digest.hexdigest(), tuple(names))
    except PermissionError as error:
        raise ScopeError("permission-denied") from error
    except (OSError, UnicodeError, ValueError, RecursionError) as error:
        raise ScopeError("scope-unverified") from error
