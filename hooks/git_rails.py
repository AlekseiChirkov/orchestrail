"""Decide whether one agent shell command crosses a git safety rail.

The core validates a PreToolUse event, reads the project registry as one snapshot,
parses the Bash command with a deliberately small shell grammar, resolves every git
and gh invocation to its program, effective directory and effective repository, and
combines per-invocation results so that the most severe one decides the command.

Everything is a pure function over the event except one sanitized, read-only git layer
with a per-read time limit. The module uses only the standard library and runs under
``python3 -I``. It never writes files, caches, logs or git state and never runs a network
git command. It runs gh only to read the base branch of a pull request that a project with
a production scope is about to merge. Restack recovery journals under the git common
directory are read as bounded regular files.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
import fnmatch
import hashlib
import json
import os
from pathlib import Path
import posixpath
import runpy
import re
import signal
import stat
import subprocess
import sys
import time
from typing import BinaryIO, Callable, Iterable, Iterator, Mapping, Sequence
import urllib.parse
from datetime import datetime

RULE_PATH = 'rules/contract-git-flow.md → ## Safety rails'

GOVERNED_GIT_SUBCOMMANDS = frozenset({
    'add', 'stage', 'commit', 'push', 'reset', 'clean', 'branch', 'update-ref',
    'checkout', 'switch', 'rebase', 'merge', 'pull'})
# Programs that deploy or reach databases. A project with a production scope checks them; the
# entrypoint forwards the same names.
PRODUCTION_PROGRAMS = frozenset({
    'alembic', 'fly', 'flyctl', 'heroku', 'kubectl', 'mongosh', 'mysql', 'neonctl', 'netlify', 'pg_restore',
    'prisma', 'psql', 'railway', 'redis-cli', 'supabase', 'terraform', 'vercel', 'wrangler'})
GOVERNED_GH_COMMANDS = frozenset({('pr', 'merge'), ('api',)})

# Git ignores an alias whose name is a builtin, so only other names are looked up.
GIT_BUILTINS = frozenset((
    'add am annotate apply archive backfill bisect blame branch bugreport bundle cat-file '
    'check-attr check-ignore check-mailmap check-ref-format checkout checkout--worker '
    'checkout-index cherry cherry-pick clean clone column commit commit-graph commit-tree '
    'config count-objects credential credential-cache credential-cache--daemon '
    'credential-store describe diagnose diff diff-files diff-index diff-pairs diff-tree '
    'difftool fast-export fast-import fetch fetch-pack fmt-merge-msg for-each-ref '
    'for-each-repo format-patch fsck fsck-objects fsmonitor--daemon gc get-tar-commit-id '
    'grep hash-object help hook index-pack init init-db interpret-trailers last-modified log '
    'ls-files ls-remote ls-tree mailinfo mailsplit maintenance merge merge-base merge-file '
    'merge-index merge-ours merge-recursive merge-recursive-ours merge-recursive-theirs '
    'merge-subtree merge-tree mktag mktree multi-pack-index mv name-rev notes pack-objects '
    'pack-redundant pack-refs patch-id pickaxe prune prune-packed pull push range-diff '
    'read-tree rebase receive-pack reflog refs remote remote-ext remote-fd repack replace '
    'replay repo rerere reset restore rev-list rev-parse revert rm send-pack shortlog show '
    'show-branch show-index show-ref sparse-checkout stage stash status stripspace '
    'submodule--helper switch symbolic-ref tag unpack-file unpack-objects update-index '
    'update-ref update-server-info upload-archive upload-archive--writer upload-pack var '
    'verify-commit verify-pack verify-tag version whatchanged worktree write-tree').split())

MAX_DEPTH = 3
MAX_TOKENS = 4096
GIT_READ_SECONDS = 2.0
GH_READ_SECONDS = 3.0
DRAIN_SECONDS = 0.5

ACCEPTED_GLOBAL_FLAGS = frozenset({'--no-pager', '-P', '-p', '--paginate', '--no-optional-locks',
                                   '--literal-pathspecs'})
GLOBAL_VALUE_OPTIONS = frozenset({'-C', '-c', '--git-dir', '--work-tree', '--namespace',
                                  '--config-env', '--super-prefix', '--attr-source'})
GLOBAL_ATTACHED_PREFIXES = ('--git-dir=', '--work-tree=', '--namespace=', '--config-env=',
                            '--super-prefix=', '--attr-source=', '--exec-path=', '--list-cmds=')
GLOBAL_FLAGS = ACCEPTED_GLOBAL_FLAGS | frozenset({
    '--bare', '--no-replace-objects', '--glob-pathspecs', '--noglob-pathspecs',
    '--icase-pathspecs', '--no-lazy-fetch', '--no-advice', '--exec-path', '--html-path',
    '--man-path', '--info-path', '--version', '-v', '--help', '-h'})

SANITIZED_GIT_VARIABLES = ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_COMMON_DIR')

# Programs that run another command, change what runs, or defer execution.
OPAQUE_PROGRAMS = frozenset({
    'eval', 'source', '.', 'sudo', 'doas', 'su', 'runuser', 'xargs', 'parallel', 'watch',
    'nice', 'ionice', 'stdbuf', 'setsid', 'chroot', 'flock', 'unbuffer', 'script', 'strace',
    'ltrace', 'nsenter', 'unshare', 'chrt', 'taskset', 'builtin', 'trap', 'alias', 'hash',
    'enable', 'fc', 'coproc'})
FIND_EXECUTION = frozenset({'-exec', '-execdir', '-ok', '-okdir'})
COMMAND_SHELLS = frozenset({'bash', 'sh'})
OTHER_SHELLS = frozenset({'zsh', 'dash', 'ksh', 'mksh', 'pdksh', 'oksh', 'ash', 'yash', 'fish',
                          'csh', 'tcsh', 'rbash', 'elvish', 'nu', 'xonsh'})
SIMPLE_WRAPPERS = frozenset({'command', 'exec', 'nohup', 'time'})
EXPORTING_BUILTINS = frozenset({'export', 'declare', 'typeset', 'readonly', 'local'})
RESERVED_WORDS = frozenset({'if', 'then', 'else', 'elif', 'fi', 'for', 'while', 'until', 'do',
                            'done', 'case', 'esac', 'select', 'function', '[[', ']]', '}'})

# Reserved words around the commands of a block, and those whose words are a loop's values.
BLOCK_WORDS = frozenset({'if', 'then', 'else', 'elif', 'fi', 'while', 'until', 'do', 'done', '{', '}', '!'})
LOOP_HEADERS = frozenset({'for', 'select'})

WORD_BREAK = frozenset(' \t\n;&|<>()')
ASSIGNMENT = re.compile(r'([A-Za-z_][A-Za-z0-9_]*)\+?=')
VARIABLE_NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
REDIRECT = re.compile(r'(\d*)(<<<|<<-|<<|<>|<&|<|>>|>&|>\||>|&>>|&>)')
BRACE_EXPANSION = re.compile(r'\{[^{}]*(,|\.\.)[^{}]*\}')
BRACKET_GLOB = re.compile(r'\[[^\]]*\]')
DURATION = re.compile(r'\d+(\.\d+)?[smhd]?')
DYNAMIC_NAME = '$'
SENSITIVE_NAMES = frozenset({'HOME', 'XDG_CONFIG_HOME', 'PATH'})
# Names that decide which repository gh acts on.
GH_REDIRECTS = frozenset({'GH_REPO', 'GH_HOST'})
STACK_ROTATION = re.compile(r'[+-]\d+')
# The bash option grammar the shell scanner understands: invocation letters plus those of set,
# the GNU long options (read only before the first short option) and the two that take a value.
SHELL_LETTERS = frozenset('abefhkmnptuvxBCEHPTcilrsDoO')
SHELL_LONG_OPTIONS = frozenset({
    'debug', 'debugger', 'dump-po-strings', 'dump-strings', 'help', 'init-file', 'login', 'noediting',
    'noprofile', 'norc', 'posix', 'pretty-print', 'rcfile', 'restricted', 'verbose', 'version'})
SHELL_LONG_VALUES = frozenset({'rcfile', 'init-file'})
STDIN_OPERAND = re.compile(r'/dev/(stdin|fd/\d+)|/proc/(self|thread-self|\d+)/fd/\d+')
GH_VALUE_FLAGS = frozenset({'-R', '--repo'})
REDIRECTING_GLOBAL_OPTIONS = ('--git-dir', '--work-tree')

# Programs that never execute their arguments; any other program given a git or gh
# program word may run it, so that command is opaque inside a registered project.
DATA_PROGRAMS = frozenset({'echo', 'printf', 'grep', 'egrep', 'fgrep', 'rg', 'cat', 'head', 'tail',
                           'less', 'more', 'man', 'which', 'type', 'wc', 'file', 'ls', 'test', '['})

# The bounded-output capture wrapper. Its one supported form is `bash <literal absolute path
# ending in /scripts/capture-output.sh> <subcommand> …`; every other spelling that names it as
# the program or the Bash script operand is unsupported. `run` takes the helper's options,
# each at most once with one word, then `--` and the child argument vector; a child word
# holding a git or gh word (the prefilter's delimiter class) is refused, as the helper does.
CAPTURE_WRAPPER = 'capture-output.sh'
CAPTURE_WRAPPER_SUFFIX = '/scripts/' + CAPTURE_WRAPPER
CAPTURE_DATA_SUBCOMMANDS = frozenset({'read', 'verify', 'limits'})
CAPTURE_RUN_OPTIONS = frozenset({'--limit-bytes', '--purpose', '--parser', '--timeout-seconds'})
CAPTURE_GIT_WORD = re.compile(r'(^|[^A-Za-z0-9_.-])(git|gh)([^A-Za-z0-9_.-]|$)')

SEVERITY = {'not_applicable': 0, 'allow': 1, 'ask': 2, 'deny': 3}

# Redirections that write a file, and the devices whose writes no later read can observe.
WRITE_OPERATORS = frozenset({'>', '>>', '>|', '<>', '&>', '&>>'})
DESCRIPTOR_TARGET = re.compile(r'\d+-?|-')
UNOBSERVABLE_TARGETS = frozenset({'/dev/null', '/dev/stdout', '/dev/stderr'})
# Git subcommands that only read; with no write redirection they leave state unchanged.
READ_ONLY_GIT_SUBCOMMANDS = frozenset({
    'status', 'diff', 'show', 'log', 'ls-files', 'ls-tree', 'rev-parse', 'rev-list', 'cat-file',
    'show-ref', 'for-each-ref', 'describe', 'blame', 'annotate', 'grep', 'merge-base', 'shortlog',
    'check-ignore', 'check-attr', 'check-mailmap', 'name-rev', 'var', 'version', 'help', 'whatchanged',
    'diff-files', 'diff-index', 'diff-tree', 'count-objects', 'show-branch', 'cherry', 'range-diff',
    'verify-commit', 'verify-tag'})
# Read-only subcommand options that write a file or run another program.
WRITING_GIT_OPTIONS = ('--output', '--open-files-in-pager', '-O')

BLANKET_STAGING = 'blanket-staging'
STAGING_NOT_FILE = 'staging-not-file'
UNVERIFIABLE_MESSAGE = 'commit-message-unverifiable'
MAX_MESSAGE_FILE_BYTES = 1024 * 1024
MAX_OPTION_VARIANTS = 64
GLOB_CHARACTERS = frozenset('*?[')
INTERACTIVE_OPTIONS = ('interactive', 'patch', 'edit')
REUSED_MESSAGE_OPTIONS = ('reedit-message', 'reuse-message', 'fixup', 'squash', 'template')
# Shell words cannot contain NUL, so a NUL-led placeholder never equals a literal argument.
MESSAGE_PLACEHOLDER = '\x00'

# Forbidden commit-message patterns, applied to the full checked text: a co-author trailer
# line and a decision-record identifier.
FORBIDDEN_PATTERNS = (
    re.compile(r'(?im)^[ \t]*co-authored-by[ \t]*:'),
    re.compile(r'(?<![A-Za-z0-9_-])ADR-[0-9]+'),
)


# ── Decisions and records ──────────────────────────────────────────────

@dataclass(frozen=True)
class Decision:
    """One result: not_applicable, allow, deny or ask, with its reason and rule, for a
    journal verification the check that failed, and a safe summary of the operation."""
    decision: str
    reason_code: str | None = None
    rule_id: str | None = None
    failure: str | None = None
    summary: str | None = None


NOT_APPLICABLE = Decision('not_applicable')
ALLOW = Decision('allow')


def denial(reason: str, rule: str | None = None) -> Decision:
    return Decision('deny', reason, rule)


@dataclass(frozen=True)
class Word:
    """A shell word after quote removal; a dynamic word keeps its source spelling."""
    text: str
    dynamic: bool = False
    form: str | None = None
    message: str | None = None


@dataclass(frozen=True)
class Context:
    """The canonical event directory, the registry snapshot and the hook environment."""
    cwd: str
    roots: tuple[str, ...]
    environ: Mapping[str, str]
    command: str = ''


@dataclass(frozen=True)
class GitLayout:
    """Where the git global options end and the subcommand word sits."""
    globals_end: int
    index: int | None
    unknown: bool


@dataclass(frozen=True)
class Invocation:
    """One resolved git or gh simple command inside a registered work tree. ``pending`` marks
    an earlier write in the same command; ``state_changed`` marks one that also makes the
    repository state unusable for the decision. In a project with a production scope ``head``
    is the branch an earlier part checks out, ``changed`` names the other kinds of state it
    changes, ``created`` and ``touched`` list directories and files it makes, and ``branches``
    lists branches it creates; ``follows`` marks any earlier part at all, ``files`` tells what is
    known of the files earlier parts write, and ``pulls`` lists pull requests they open."""
    program: str
    words: tuple[Word, ...]
    directory: str
    repository: str | None
    common_dir: str | None
    project: str
    environment: tuple[Word, ...] = ()
    inherited: tuple[str, ...] = ()
    stdin: Word | None = None
    alias: bool = False
    state_changed: bool = False
    pending: bool = False
    head: str | None = None
    changed: frozenset[str] = frozenset()
    created: tuple[str, ...] = ()
    touched: tuple[str, ...] = ()
    branches: tuple[str, ...] = ()
    follows: bool = False
    files: FileTrail | None = None
    pulls: tuple[NewPull, ...] = ()

    @property
    def layout(self: Invocation) -> GitLayout:
        if self.program == 'git':
            return git_layout(self.words)
        positions = gh_positionals(self.words)
        if not positions:
            return GitLayout(len(self.words), None, False)
        return GitLayout(positions[0], positions[0], False)

    @property
    def global_options(self: Invocation) -> tuple[str, ...]:
        return tuple(word.text for word in self.words[:self.layout.globals_end])

    @property
    def subcommand(self: Invocation) -> str | None:
        index = self.layout.index
        return None if index is None else self.words[index].text

    @property
    def arguments(self: Invocation) -> tuple[Word, ...]:
        index = self.layout.index
        return () if index is None else self.words[index + 1:]

    @property
    def argv(self: Invocation) -> tuple[str, ...]:
        return tuple(word.text for word in self.arguments)

    @property
    def assignments(self: Invocation) -> tuple[str, ...]:
        return tuple(assignment_name(word) for word in self.environment)

    @property
    def governed(self: Invocation) -> bool:
        return rule_key(self) is not None


@dataclass(frozen=True)
class Resolution:
    """Resolved invocations and, when the command itself cannot be verified, a decision."""
    invocations: tuple[Invocation, ...]
    decision: Decision | None = None


def combine(decisions: Iterable[Decision]) -> Decision:
    """The most severe result wins; among equals the first in command order wins."""
    best = NOT_APPLICABLE
    for decision in decisions:
        if SEVERITY[decision.decision] > SEVERITY[best.decision]:
            best = decision
    return best


def assignment_name(word: Word) -> str:
    match = ASSIGNMENT.match(word.text)
    return match.group(1) if match else DYNAMIC_NAME


# ── Registry snapshot ──────────────────────────────────────────────────

class RegistryError(Exception):
    """The registry exists but cannot be read or holds an invalid line."""


def registry_path(environ: Mapping[str, str]) -> str | None:
    base = environ.get('XDG_CONFIG_HOME') or ''
    if not base:
        home = environ.get('HOME') or ''
        if not home:
            return None
        base = os.path.join(home, '.config')
    return os.path.join(base, 'orchestrail', 'projects')


def valid_root(line: str) -> bool:
    """The registration predicate: absolute, canonical, no CR or NUL."""
    if not line or '\r' in line or '\x00' in line or not os.path.isabs(line):
        return False
    return os.path.realpath(line) == line


def read_regular_file(path: str) -> bytes | None:
    """The bytes of a regular file opened without blocking, or None when nothing exists
    there; a FIFO, device or directory is an OSError instead of a read that may hang."""
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
    except FileNotFoundError:
        return None
    with open(descriptor, 'rb', closefd=True) as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise IsADirectoryError(path)
        return stream.read()


def read_registry(environ: Mapping[str, str]) -> tuple[str, ...] | None:
    """Registered roots, or None when no registry file exists."""
    path = registry_path(environ)
    if path is None:
        return None
    try:
        data = read_regular_file(path)
    except OSError as error:
        raise RegistryError(path) from error
    if data is None:
        return None
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError as error:
        raise RegistryError(path) from error
    lines = text.split('\n') if text else []
    if lines and lines[-1] == '':
        lines.pop()
    if not all(valid_root(line) for line in lines):
        raise RegistryError(path)
    return tuple(lines)


def project_for(directory: str, roots: Sequence[str]) -> str | None:
    """The most specific registered root containing the directory; '/' contains all."""
    best: str | None = None
    for root in roots:
        inside = root == '/' or directory == root or directory.startswith(root + '/')
        if inside and (best is None or len(root) > len(best)):
            best = root
    return best


# ── Event validation ───────────────────────────────────────────────────

@dataclass(frozen=True)
class Request:
    """The validated parts of a Bash PreToolUse event."""
    command: str
    cwd: str


def read_request(event: object) -> Request | Decision:
    malformed = denial('malformed-input')
    if not isinstance(event, dict) or event.get('hook_event_name') != 'PreToolUse':
        return malformed
    tool = event.get('tool_name')
    if not isinstance(tool, str):
        return malformed
    if tool != 'Bash':
        return NOT_APPLICABLE
    tool_input = event.get('tool_input')
    command = tool_input.get('command') if isinstance(tool_input, dict) else None
    cwd = event.get('cwd')
    if not isinstance(command, str) or not isinstance(cwd, str):
        return malformed
    if not os.path.isabs(cwd) or '\x00' in cwd:
        return malformed
    return Request(command, os.path.realpath(cwd))


# ── Git parse-options semantics ────────────────────────────────────────

@dataclass(frozen=True)
class OptionSpec:
    """One option of a governed subcommand; the key is the long name, else the short one.

    takes is 'none', 'required', 'optional' (attached value only) or 'last': the next word
    is the value unless the option is the last word, which git reads as its default."""
    long: str | None = None
    short: str | None = None
    takes: str = 'none'
    repeatable: bool = False
    negatable: bool = True

    @property
    def key(self: OptionSpec) -> str:
        return self.long or self.short or ''


OptionValue = str | bool


@dataclass(frozen=True)
class ParsedOptions:
    """Options in order, operands, and the first error with any ambiguous candidates."""
    options: tuple[tuple[str, OptionValue], ...]
    operands: tuple[str, ...]
    error: str | None = None
    candidates: tuple[str, ...] = ()

    def last(self: ParsedOptions, key: str) -> OptionValue | None:
        values = [value for name, value in self.options if name == key]
        return values[-1] if values else None

    def every(self: ParsedOptions, key: str) -> tuple[OptionValue, ...]:
        """Values since the last negation, which resets an accumulating option."""
        values: list[OptionValue] = []
        for name, value in self.options:
            if name == key:
                values = [] if value is False else [*values, value]
        return tuple(values)


class OptionError(Exception):
    def __init__(self: OptionError, code: str, candidates: tuple[str, ...] = ()) -> None:
        super().__init__(code)
        self.code = code
        self.candidates = candidates


@dataclass
class OptionCursor:
    words: Sequence[str]
    specs: Sequence[OptionSpec]
    index: int = 0
    options: list[tuple[str, OptionValue]] = field(default_factory=list)

    def at_last(self: OptionCursor) -> bool:
        """Whether the current word is the last one, where a 'last' option takes its default."""
        return self.index + 1 >= len(self.words)

    def following(self: OptionCursor) -> str:
        """The separate value of the current option."""
        if self.index + 1 >= len(self.words):
            raise OptionError('missing-value')
        self.index += 1
        return self.words[self.index]


def parse_options(words: Sequence[str], specs: Sequence[OptionSpec]) -> ParsedOptions:
    """Parse arguments the way git's parse-options does."""
    cursor = OptionCursor(words, specs)
    operands: list[str] = []
    try:
        while cursor.index < len(words):
            word = words[cursor.index]
            if word == '--':
                operands.extend(words[cursor.index + 1:])
                break
            if word.startswith('--'):
                parse_long(cursor, word[2:])
            elif word.startswith('-') and word != '-':
                parse_short(cursor, word[1:])
            else:
                operands.append(word)
            cursor.index += 1
    except OptionError as error:
        return ParsedOptions(tuple(cursor.options), tuple(operands), error.code, error.candidates)
    return ParsedOptions(tuple(cursor.options), tuple(operands))


def long_matches(name: str, specs: Sequence[OptionSpec]) -> list[tuple[OptionSpec, bool]]:
    """Exact matches first, then every abbreviation, each with its negation flag."""
    negated = name[3:] if name.startswith('no-') else None
    exact = [(spec, False) for spec in specs if spec.long == name]
    exact += [(spec, True) for spec in specs if negated and spec.negatable and spec.long == negated]
    if exact:
        return exact[:1]
    found = [(spec, False) for spec in specs if spec.long and spec.long.startswith(name)]
    if negated:
        found += [(spec, True) for spec in specs
                  if spec.negatable and spec.long and spec.long.startswith(negated)]
    return found


def parse_long(cursor: OptionCursor, body: str) -> None:
    name, equals, value = body.partition('=')
    matches = long_matches(name, cursor.specs)
    if not matches:
        raise OptionError('unknown-option')
    if len(matches) > 1:
        names = tuple(dict.fromkeys(spec.long or '' for spec, _ in matches))
        raise OptionError('ambiguous-option', names)
    spec, negated = matches[0]
    if negated or spec.takes == 'none':
        if equals:
            raise OptionError('unexpected-value')
        cursor.options.append((spec.key, not negated))
    elif equals:
        cursor.options.append((spec.key, value))
    elif spec.takes == 'required' or (spec.takes == 'last' and not cursor.at_last()):
        cursor.options.append((spec.key, cursor.following()))
    else:
        cursor.options.append((spec.key, True))


def parse_short(cursor: OptionCursor, bundle: str) -> None:
    for position, letter in enumerate(bundle):
        spec = next((item for item in cursor.specs if item.short == letter), None)
        if spec is None:
            raise OptionError('unknown-option')
        rest = bundle[position + 1:]
        if spec.takes == 'none':
            cursor.options.append((spec.key, True))
            continue
        if rest:
            cursor.options.append((spec.key, rest))
        elif spec.takes == 'required' or (spec.takes == 'last' and not cursor.at_last()):
            cursor.options.append((spec.key, cursor.following()))
        else:
            cursor.options.append((spec.key, True))
        return


# ── Shell grammar ──────────────────────────────────────────────────────

class ParseError(Exception):
    """The command uses syntax outside the supported grammar."""


class LimitExceeded(Exception):
    """The command exceeds a recursion, token or git-read limit."""


@dataclass
class Budget:
    tokens: int = 0

    def spend(self: Budget) -> None:
        self.tokens += 1
        if self.tokens > MAX_TOKENS:
            raise LimitExceeded('tokens')


@dataclass
class Simple:
    """A simple command: leading assignments, words, stdin and nested commands."""
    depth: int
    assignments: list[Word] = field(default_factory=list)
    words: list[Word] = field(default_factory=list)
    stdin: Word | None = None
    stdin_kind: str | None = None
    redirects: int = 0
    inputs: int = 0
    writes: bool = False
    nested: list[Script] = field(default_factory=list)
    opaque: bool = False
    hidden: list[str] = field(default_factory=list)
    outputs: list[Output] = field(default_factory=list)
    sets: bool = False


@dataclass(frozen=True)
class Output:
    """One redirection that writes a file; ``descriptor`` is empty or 1 for standard output."""
    operator: str
    descriptor: str
    target: Word


@dataclass
class Group:
    """A ( … ) subshell or a { …; } group with its trailing redirections."""
    body: Script
    subshell: bool
    redirections: Simple


@dataclass
class Pipeline:
    """Commands joined by |, the list operator before them, and a leading !."""
    elements: list[Simple | Group]
    background: bool = False
    follows: str = ''
    negated: bool = False


@dataclass
class Script:
    pipelines: list[Pipeline]


@dataclass
class PendingHeredoc:
    delimiter: str
    strip_tabs: bool
    quoted: bool
    owner: Simple
    position: int | None = None


@dataclass
class Source:
    """One command text, its cursor and the heredocs awaiting their bodies."""
    text: str
    pos: int = 0
    pending: list[PendingHeredoc] = field(default_factory=list)


class Parser:
    """Recursive-descent parser over one source at one recursion depth."""

    def __init__(self: Parser, source: Source, budget: Budget, depth: int) -> None:
        self.src = source
        self.budget = budget
        self.depth = depth

    # Cursor helpers.
    def peek(self: Parser, offset: int = 0) -> str:
        index = self.src.pos + offset
        return self.src.text[index] if index < len(self.src.text) else ''

    def starts(self: Parser, token: str) -> bool:
        return self.src.text.startswith(token, self.src.pos)

    def advance(self: Parser, count: int = 1) -> None:
        self.src.pos += count

    def child(self: Parser, source: Source | None = None) -> Parser:
        if self.depth + 1 > MAX_DEPTH:
            raise LimitExceeded('depth')
        return type(self)(source or self.src, self.budget, self.depth + 1)

    def skip_blanks(self: Parser) -> None:
        while True:
            char = self.peek()
            if char in (' ', '\t'):
                self.advance()
            elif char == '\\' and self.peek(1) == '\n':
                self.advance(2)
            elif char == '#':
                end = self.src.text.find('\n', self.src.pos)
                self.src.pos = len(self.src.text) if end < 0 else end
            else:
                return

    def newline(self: Parser) -> None:
        self.advance()
        self.read_heredocs()

    def skip_layout(self: Parser) -> None:
        while True:
            self.skip_blanks()
            if self.peek() != '\n':
                return
            self.newline()

    # Lists, pipelines and commands.
    def parse_top(self: Parser) -> Script:
        script = self.parse_list('')
        self.read_heredocs()
        return script

    def at_close(self: Parser, closer: str) -> bool:
        char = self.peek()
        if char == '':
            if closer:
                raise ParseError('unterminated ' + closer)
            return True
        if closer == ')' and char == ')':
            return True
        return closer == '}' and char == '}' and self.peek(1) in ('', ' ', '\t', '\n', ';', '&', '|', ')')

    def parse_list(self: Parser, closer: str) -> Script:
        pipelines: list[Pipeline] = []
        operator = ''
        while True:
            self.skip_layout()
            if self.at_close(closer):
                return Script(pipelines)
            pipeline = self.parse_pipeline()
            pipeline.follows = operator
            pipelines.append(pipeline)
            self.skip_blanks()
            operator = self.read_operator()
            pipeline.background = operator == '&'
            if operator in ('&&', '||'):
                self.skip_layout()
                if self.at_close(closer):
                    raise ParseError('missing command after ' + operator)
            elif operator == '' and not self.at_close(closer):
                raise ParseError('unexpected ' + self.peek())

    def read_operator(self: Parser) -> str:
        for token in ('&&', '||', ';;', ';', '&', '\n'):
            if self.starts(token):
                if token == ';;':
                    raise ParseError('case terminator')
                self.budget.spend()
                if token == '\n':
                    self.newline()
                else:
                    self.advance(len(token))
                return token
        return ''

    def parse_pipeline(self: Parser) -> Pipeline:
        self.skip_blanks()
        negated = self.peek() == '!' and self.peek(1) in (' ', '\t')
        if negated:
            self.advance()
            self.budget.spend()
        elements = [self.parse_command()]
        while True:
            self.skip_blanks()
            if self.starts('||') or not self.starts('|'):
                return Pipeline(elements, negated=negated)
            self.advance(2 if self.starts('|&') else 1)
            self.budget.spend()
            self.skip_layout()
            elements.append(self.parse_command())

    def parse_command(self: Parser) -> Simple | Group:
        self.skip_blanks()
        if self.starts('(('):
            raise ParseError('arithmetic command')
        if self.peek() == '(':
            return self.parse_group(')', True)
        if self.peek() == '{' and self.peek(1) in (' ', '\t', '\n'):
            return self.parse_group('}', False)
        return self.parse_simple()

    def parse_group(self: Parser, closer: str, subshell: bool) -> Group:
        self.advance()
        self.budget.spend()
        body = self.child().parse_list(closer)
        self.advance()
        self.budget.spend()
        redirections = Simple(self.depth)
        while True:
            self.skip_blanks()
            if not self.try_redirect(redirections):
                break
        if self.peek() not in ('', '\n', ';', '&', '|', ')'):
            raise ParseError('word after group')
        return Group(body, subshell, redirections)

    def parse_simple(self: Parser) -> Simple:
        node = Simple(self.depth)
        while True:
            self.skip_blanks()
            if self.try_process_substitution(node) or self.try_redirect(node):
                continue
            char = self.peek()
            if char in ('', '\n', ';', '&', '|', ')'):
                break
            if char == '(':
                raise ParseError('function definition or misplaced parenthesis')
            word, raw = self.read_word(node)
            if not raw:
                continue
            if not node.words and ASSIGNMENT.match(raw):
                node.assignments.append(word)
            elif not node.words and self.compound(raw):
                continue
            else:
                node.words.append(word)
        if not (node.words or node.assignments or node.redirects or self.may_be_empty()):
            raise ParseError('empty command')
        return node

    def compound(self: Parser, raw: str) -> bool:
        """Whether a word in command position was consumed as shell syntax."""
        if raw in RESERVED_WORDS:
            raise ParseError('compound command ' + raw)
        return False

    def may_be_empty(self: Parser) -> bool:
        return False

    def try_process_substitution(self: Parser, node: Simple) -> bool:
        if not (self.starts('<(') or self.starts('>(')):
            return False
        self.advance(2)
        self.budget.spend()
        node.nested.append(self.child().parse_list(')'))
        self.advance()
        node.opaque = True
        return True

    def try_redirect(self: Parser, node: Simple) -> bool:
        match = REDIRECT.match(self.src.text, self.src.pos)
        if match is None:
            return False
        operator = match.group(2)
        self.src.pos = match.end()
        self.budget.spend()
        self.skip_blanks()
        if self.peek() in ('', '\n', ';', '&', '|', '(', ')', '<', '>'):
            raise ParseError('missing redirection target')
        word, raw = self.read_word(node)
        node.sets |= SETTING_EXPANSION.search(raw) is not None
        node.redirects += 1
        if writes_file(operator, word):
            node.writes = True
            node.outputs.append(Output(operator, match.group(1), word))
        standard = operator.startswith('<') and match.group(1) in ('', '0')
        if standard:
            node.inputs += 1
        if operator in ('<<', '<<-'):
            if word.dynamic:
                raise ParseError('dynamic heredoc delimiter')
            quoted = any(char in raw for char in '\'"\\')
            position = node.inputs if standard else None
            self.src.pending.append(PendingHeredoc(word.text, operator == '<<-', quoted, node, position))
        elif standard and operator == '<<<':
            node.stdin, node.stdin_kind = Word(word.text + '\n', word.dynamic), 'herestring'
        elif standard:
            node.stdin, node.stdin_kind = None, 'file'
        return True

    # Heredoc bodies.
    def read_heredocs(self: Parser) -> None:
        pending, self.src.pending = self.src.pending, []
        for document in pending:
            body = self.read_heredoc_body(document)
            dynamic = not document.quoted and any(char in body for char in '$`\\')
            if document.position is not None and document.position == document.owner.inputs:
                document.owner.stdin, document.owner.stdin_kind = Word(body, dynamic), 'heredoc'
            if not document.quoted:
                document.owner.sets |= SETTING_EXPANSION.search(body) is not None
                self.scan_expansions(document.owner, body)

    def read_heredoc_body(self: Parser, document: PendingHeredoc) -> str:
        text = self.src.text
        lines: list[str] = []
        while self.src.pos < len(text):
            end = text.find('\n', self.src.pos)
            stop = len(text) if end < 0 else end
            line = text[self.src.pos:stop]
            self.src.pos = stop if end < 0 else stop + 1
            if document.strip_tabs:
                line = line.lstrip('\t')
            if line == document.delimiter:
                break
            lines.append(line + '\n')
        return ''.join(lines)

    def scan_expansions(self: Parser, node: Simple, body: str) -> None:
        """Parse the substitutions an unquoted heredoc body would run."""
        scanner = type(self)(Source(body), self.budget, self.depth)
        while scanner.peek():
            char = scanner.peek()
            if char == '\\':
                scanner.advance(2)
            elif char == '$':
                scanner.read_dollar(node, True)
            elif char == '`':
                scanner.read_backtick(node)
            else:
                scanner.advance()

    # Words.
    def read_word(self: Parser, node: Simple) -> tuple[Word, str]:
        start = self.src.pos
        state = WordState(start)
        while True:
            char = self.peek()
            if char == '' or char in WORD_BREAK:
                break
            if char == '\\' and self.peek(1) == '\n':
                self.advance(2)
                continue
            state.segments += 1
            self.read_segment(node, state)
        raw = self.src.text[start:self.src.pos]
        if raw:
            self.budget.spend()
        plain = ''.join(state.plain)
        if BRACE_EXPANSION.search(plain) or BRACKET_GLOB.search(plain):
            state.dynamic = True
        return state.word(raw), raw

    def read_segment(self: Parser, node: Simple, state: WordState) -> None:
        char = self.peek()
        if char == '\\':
            state.literal(self.peek(1) or '\\', quoted=True)
            self.advance(2)
        elif char == "'":
            state.literal(self.read_single_quoted(), quoted=True)
        elif char == '"':
            value, dynamic, only = self.read_double_quoted(node)
            state.literal(value, quoted=True)
            state.dynamic |= dynamic
            state.candidate = only if state.segments == 1 else None
        elif char == '$':
            kind = self.read_dollar(node, False)
            if kind is None:
                state.literal('$', quoted=False)
            else:
                state.expansion()
        elif char == '`':
            self.read_backtick(node)
            state.expansion()
        else:
            if char in '*?' or (char == '~' and self.src.pos == state.start):
                state.dynamic = True
            state.literal(char, quoted=False)
            self.advance()

    def read_single_quoted(self: Parser) -> str:
        end = self.src.text.find("'", self.src.pos + 1)
        if end < 0:
            raise ParseError('unterminated single quote')
        value = self.src.text[self.src.pos + 1:end]
        self.src.pos = end + 1
        return value

    def read_double_quoted(self: Parser, node: Simple) -> tuple[str, bool, Script | None]:
        """Value, dynamic flag, and the script when the content is one $( … ) only."""
        self.advance()
        state = QuotedState()
        while True:
            char = self.peek()
            if char == '':
                raise ParseError('unterminated double quote')
            if char == '"':
                self.advance()
                break
            if char == '\\' and self.peek(1) == '\n':
                self.advance(2)
                continue
            self.read_quoted_char(node, state)
        only = state.substitutions[0] if len(state.substitutions) == 1 and not state.others else None
        return ''.join(state.value), state.dynamic, only

    def read_quoted_char(self: Parser, node: Simple, state: QuotedState) -> None:
        char = self.peek()
        if char == '\\':
            escaped = self.peek(1) in ('$', '`', '"', '\\')
            state.text(self.peek(1) if escaped else '\\')
            self.advance(2 if escaped else 1)
        elif char == '$':
            kind = self.read_dollar(node, True)
            if kind is None:
                state.text('$')
            elif isinstance(kind, Script):
                state.dynamic = True
                state.substitutions.append(kind)
            else:
                state.dynamic, state.others = True, state.others + 1
        elif char == '`':
            self.read_backtick(node)
            state.dynamic, state.others = True, state.others + 1
        else:
            state.text(char)
            self.advance()

    def read_dollar(self: Parser, node: Simple, quoted: bool) -> Script | str | None:
        """Consume one expansion; None means a literal dollar sign."""
        following = self.peek(1)
        if self.starts('$(('):
            self.skip_balanced(node, '(', ')')
            return 'arithmetic'
        if following == '(':
            self.advance(2)
            self.budget.spend()
            script = self.child().parse_list(')')
            self.advance()
            node.nested.append(script)
            return script
        if following == '{':
            self.skip_balanced(node, '{', '}')
            return 'parameter'
        if following in ("'", '"') and not quoted:
            self.advance()
            if following == "'":
                self.skip_ansi_string()
            else:
                self.read_double_quoted(node)
            return 'string'
        return self.read_parameter(following)

    def read_parameter(self: Parser, following: str) -> str | None:
        if following and (following.isalpha() or following == '_'):
            match = VARIABLE_NAME.match(self.src.text, self.src.pos + 1)
            self.src.pos = match.end() if match else self.src.pos + 2
            return 'parameter'
        if following and (following.isdigit() or following in '@*#?-$!'):
            self.advance(2)
            return 'parameter'
        self.advance()
        return None

    def skip_balanced(self: Parser, node: Simple, opening: str, closing: str) -> None:
        """Skip ${ … } or $(( … )); quoted and escaped braces do not close it, as in bash."""
        text, start = self.src.text, self.src.pos + 1
        level, index = 0, start
        while index < len(text):
            char = text[index]
            if char in ('\\', "'", '"'):
                index = skip_quoted(text, index)
                continue
            level += (char == opening) - (char == closing)
            if level == 0:
                break
            index += 1
        if index >= len(text):
            raise ParseError('unterminated expansion')
        content = text[start:index + 1]
        if '$(' in content or '`' in content:
            node.opaque = True
            node.hidden.append(content)
        self.src.pos = index + 1

    def skip_ansi_string(self: Parser) -> None:
        text, index = self.src.text, self.src.pos + 1
        while index < len(text) and text[index] != "'":
            index += 2 if text[index] == '\\' else 1
        if index >= len(text):
            raise ParseError('unterminated ANSI-C string')
        self.src.pos = index + 1

    def read_backtick(self: Parser, node: Simple) -> None:
        text, index = self.src.text, self.src.pos + 1
        chunks: list[str] = []
        while index < len(text) and text[index] != '`':
            if text[index] == '\\' and index + 1 < len(text):
                following = text[index + 1]
                chunks.append(following if following in '$`\\' else '\\' + following)
                index += 2
                continue
            chunks.append(text[index])
            index += 1
        if index >= len(text):
            raise ParseError('unterminated backtick')
        self.src.pos = index + 1
        node.nested.append(self.child(Source(''.join(chunks))).parse_top())


@dataclass
class WordState:
    """Pieces of one word while it is read."""
    start: int
    parts: list[str] = field(default_factory=list)
    plain: list[str] = field(default_factory=list)
    dynamic: bool = False
    segments: int = 0
    candidate: Script | None = None

    def literal(self: WordState, value: str, quoted: bool) -> None:
        self.parts.append(value)
        self.plain.append('\x00' if quoted else value)

    def expansion(self: WordState) -> None:
        self.dynamic = True
        self.plain.append('\x00')

    def word(self: WordState, raw: str) -> Word:
        if self.candidate is not None and self.segments == 1:
            form, message = commit_message(self.candidate)
            if form is not None:
                return Word(raw, True, form, message)
        return Word(raw, True) if self.dynamic else Word(''.join(self.parts))


@dataclass
class QuotedState:
    """Pieces of one double-quoted string while it is read."""
    value: list[str] = field(default_factory=list)
    dynamic: bool = False
    others: int = 0
    substitutions: list[Script] = field(default_factory=list)

    def text(self: QuotedState, value: str) -> None:
        self.value.append(value)
        self.others += 1


def writes_file(operator: str, target: Word) -> bool:
    """Whether a redirection can change a file that a later read observes."""
    if operator == '>&':
        return target.dynamic or not DESCRIPTOR_TARGET.fullmatch(target.text)
    if operator not in WRITE_OPERATORS:
        return False
    return target.dynamic or target.text not in UNOBSERVABLE_TARGETS


def commit_message(script: Script) -> tuple[str | None, str | None]:
    """Recognise "$(cat <<D … D)": the form, and its message when the body is literal."""
    if len(script.pipelines) != 1 or script.pipelines[0].background:
        return None, None
    elements = script.pipelines[0].elements
    node = elements[0] if len(elements) == 1 else None
    if not isinstance(node, Simple) or node.assignments or node.redirects != 1:
        return None, None
    if [word.text for word in node.words] != ['cat'] or node.words[0].dynamic:
        return None, None
    if node.stdin_kind != 'heredoc' or node.stdin is None:
        return None, None
    return 'commit-message', None if node.stdin.dynamic else node.stdin.text.rstrip('\n')


class LooseParser(Parser):
    """Reads the simple commands inside loops and conditions without their control flow. A
    result says which commands may run, never in which order or how often."""
    skipped = False

    def compound(self: LooseParser, raw: str) -> bool:
        if raw in BLOCK_WORDS:
            self.skipped = True
            return True
        if raw in RESERVED_WORDS and raw not in LOOP_HEADERS and raw != '[[':
            raise ParseError('compound command ' + raw)
        return False

    def may_be_empty(self: LooseParser) -> bool:
        skipped, self.skipped = self.skipped, False
        return skipped


def parse_script(command: str, budget: Budget, depth: int = 0) -> Script:
    return Parser(Source(command), budget, depth).parse_top()


# ── Effective directory and invocation discovery ───────────────────────

Place = tuple[str | None, str, bool]

# Substitutions whose result the hook can read itself.
CURRENT_BRANCH_TEXT = re.compile(r'"?\$\(git (?:branch --show-current|rev-parse --abbrev-ref HEAD|'
                                 r'symbolic-ref (?:-q )?--short (?:-q )?HEAD)\)"?')
TOP_LEVEL_TEXT = re.compile(r'"?\$\(git rev-parse --show-toplevel\)"?')
VARIABLE_TEXT = re.compile(r'"?\$(?:([A-Za-z_]\w*)|\{([A-Za-z_]\w*)\})"?')
# Builtins that may give a variable another value.
SETTING_BUILTINS = frozenset({'read', 'mapfile', 'readarray', 'unset', 'eval', 'source', '.', 'getopts', 'let',
                              'printf', 'export', 'declare', 'typeset', 'readonly', 'local', 'builtin', 'wait',
                              'trap', 'alias', 'enable', 'set', 'integer', 'float', 'vared', 'zparseopts'})
# Statements after which a plain assignment may do more than store its value.
ALTERING_BUILTINS = frozenset({'eval', 'builtin', 'trap', 'alias', 'enable', 'integer', 'float'})
# An expansion that can assign: ${NAME:=value} and arithmetic.
SETTING_EXPANSION = re.compile(r'\$\{[^}]*=|\$\(\(|\$\[|\$\{[\s|]')
ARRAY_ELEMENT = re.compile(r'[A-Za-z_]\w*\[')
# Variables the shell itself changes.
SHELL_VARIABLES = re.compile(r'(OLD)?PWD|_|REPLY|RANDOM|SRANDOM|SECONDS|LINENO|DIRSTACK|OPT(ARG|IND)|PIPESTATUS|'
                             r'status|path|(BASH|EPOCH|FUNC|HIST|COMP|MAP|ZSH)\w*')


def alters_names(words: Sequence[Word]) -> bool:
    """Whether a statement gives names attributes, such as a reference to another variable, or may
    do so in text it runs."""
    name = words[0].text
    if name in ALTERING_BUILTINS:
        return True
    return name in EXPORTING_BUILTINS and any(word.dynamic and not ASSIGNMENT.match(word.text)
                                              or re.match(r'[-+].*[^-+gprx]', word.text) for word in words[1:])


@dataclass(frozen=True)
class KnownValue:
    """A variable assigned from such a substitution: the top directory it holds, or the current
    branch of ``directory`` at that moment. ``chain`` is set when only the commands joined by &&
    to the assignment can rely on it."""
    directory: str
    branch: bool
    chain: int | None = None


def variable_name(word: Word) -> str | None:
    """The variable a word expands, when it is nothing but that expansion."""
    match = VARIABLE_TEXT.fullmatch(word.text) if word.dynamic else None
    return (match[1] or match[2]) if match else None


@dataclass
class Scope:
    """Shell state that later commands of the same list inherit.

    ``directory`` is None after a dynamic cd: every later invocation is opaque.
    ``uncertain`` marks a directory the walk cannot follow (a failed cd, stack rotation);
    ``sticky`` marks shell features that keep every later directory uncertain (CDPATH,
    shopt). Governed invocations in an uncertain directory cannot be verified. ``values`` holds
    earlier assignments, loop values and sourced files, which may name a deployment target.
    """
    directory: str | None
    logical: str
    last_known: str
    uncertain: bool = False
    sticky: bool = False
    stack: list[Place] = field(default_factory=list)
    names: tuple[str, ...] = ()
    values: tuple[Word, ...] = ()
    known: dict[str, KnownValue] = field(default_factory=dict)
    altered: bool = False

    def copy(self: Scope) -> Scope:
        return replace(self, stack=list(self.stack), known=dict(self.known))

    @property
    def unsure(self: Scope) -> bool:
        return self.uncertain or self.sticky


@dataclass(frozen=True)
class Step:
    """One simple command the walk reached. ``chain`` is shared by commands joined only by &&,
    and ``optional`` marks one after ||, which may not run. ``outputs`` and ``stdin`` are its
    redirections; a group is a step named { before and after its commands. ``unsure`` marks a
    directory the walk could not follow."""
    words: tuple[Word, ...]
    environment: tuple[Word, ...]
    directory: str
    values: tuple[Word, ...] = ()
    chain: int = 0
    optional: bool = False
    outputs: tuple[Output, ...] = ()
    stdin: Word | None = None
    unsure: bool = False


@dataclass(frozen=True)
class Found:
    """An invocation before repository resolution."""
    program: str
    words: tuple[Word, ...]
    environment: tuple[Word, ...]
    directory: str
    inherited: tuple[str, ...]
    stdin: Word | None
    anchors: tuple[str, ...] = ()
    uncertain: bool = False
    changed: bool = False
    earlier: tuple[Step, ...] = ()
    chain: int = 0
    known: tuple[tuple[str, KnownValue], ...] = ()


@dataclass(frozen=True)
class Command:
    """A simple command after wrapper removal, with the program word first."""
    name: str
    words: list[Word]
    environment: list[Word]
    node: Simple

    @property
    def base(self: Command) -> str:
        return self.name.rsplit('/', 1)[-1]


@dataclass(frozen=True)
class Opaque:
    """An unsupported construct, the directories known before it, and what is known of it: the
    command words, or the text of expansions that run commands."""
    anchors: tuple[str, ...]
    words: tuple[Word, ...] = ()
    hidden: tuple[str, ...] = ()


class Walker:
    """Walk the parsed command, tracking directories and environment statements.

    ``anchors`` lists every directory the command has named so far, in any scope: the
    event directory, cd/pushd targets, CDPATH entries and absolute assignment values.
    An unverifiable construct matters when any anchor recorded before it is registered.
    ``changed`` is the state-may-change mark: once any command that may write has been
    walked, in any scope, later invocations cannot trust repository or file reads.
    """

    def __init__(self: Walker, budget: Budget, cwd: str, loose: bool = False,
                 toplevel: Callable[[str], str | None] | None = None) -> None:
        self.budget = budget
        self.loose = loose
        self.toplevel = toplevel
        self.items: list[Found | Opaque] = []
        self.anchors: list[str] = [cwd]
        self.changed = False
        self.steps: list[Step] = []
        self.chain = 0
        self.chains = 0
        self.optional = False
        self.firm = True

    def new_chain(self: Walker) -> None:
        self.chains += 1
        self.chain = self.chains

    def walk_script(self: Walker, script: Script, scope: Scope) -> None:
        optional, firm = self.optional, self.firm
        for pipeline in script.pipelines:
            self.firm = firm and pipeline.follows not in ('&&', '||')
            isolated = pipeline.background or len(pipeline.elements) > 1
            if pipeline.follows not in ('', '&&'):
                self.new_chain()
                self.optional = optional or pipeline.follows == '||'
            chain = self.chain
            for element in pipeline.elements:
                if isolated or pipeline.negated:
                    self.new_chain()
                inner = scope.copy() if isolated else scope
                self.walk_node(element, inner)
                if inner.known != scope.known or inner.altered != scope.altered:
                    scope.known.clear()  # some shells run the last part of a pipeline themselves
            if isolated or pipeline.negated:
                self.chain = chain
        self.optional, self.firm = optional, firm

    def walk_node(self: Walker, node: Simple | Group, scope: Scope) -> None:
        words = [node.redirections] if isinstance(node, Group) else [node]
        if any(item.sets for item in words) or isinstance(node, Simple) and any(
                SETTING_EXPANSION.search(word.text) for word in (*node.words, *node.assignments)):
            scope.known.clear()
        if isinstance(node, Group):
            self.walk_nested(node.redirections, scope)
            if node.redirections.writes:
                self.step([Word('{')], [], scope, node.redirections)
            self.walk_script(node.body, scope.copy() if node.subshell else scope)
            if node.redirections.writes:
                self.step([Word('{')], [], scope, node.redirections)
            self.changed |= node.redirections.writes
            return
        self.walk_nested(node, scope)
        if node.opaque:
            self.items.append(Opaque(tuple(self.anchors), (), tuple(node.hidden)))
        if node.words:
            self.walk_command(node, scope)
        else:
            self.assign(node.assignments, scope)
            if node.outputs:
                self.step([Word(':')], [], scope, node)
        self.changed |= may_write(node)

    def walk_nested(self: Walker, node: Simple, scope: Scope) -> None:
        chain = self.chain
        for script in node.nested:
            self.new_chain()
            self.walk_script(script, scope.copy())
        self.chain = chain

    def opaque(self: Walker, scope: Scope) -> None:
        """Record the command of the latest step as one the walk cannot follow."""
        self.items.append(Opaque(tuple(self.anchors), self.steps[-1].words if self.steps else ()))

    def step(self: Walker, words: Sequence[Word], environment: Sequence[Word], scope: Scope, node: Simple) -> None:
        self.steps.append(Step(tuple(words), tuple(environment), scope.directory or scope.last_known, scope.values,
                               self.chain, self.optional, tuple(node.outputs), node.stdin,
                               scope.directory is None or scope.unsure))

    def anchor_values(self: Walker, word: Word, scope: Scope) -> None:
        """Record absolute directories named by a literal NAME=value or export word, and a
        relative repository variable value resolved against the current directory."""
        if word.dynamic or '=' not in word.text:
            return
        value = word.text.split('=', 1)[1]
        if value and scope.directory is not None and assignment_name(word) in SANITIZED_GIT_VARIABLES:
            self.anchors.append(os.path.realpath(os.path.join(scope.directory, value)))
        for part in value.split(':'):
            if os.path.isabs(part):
                self.anchors.append(os.path.realpath(part))

    def assign(self: Walker, words: Sequence[Word], scope: Scope) -> None:
        for word in words:
            self.anchor_values(word, scope)
        scope.values += tuple(words)
        note_names([assignment_name(word) for word in words], scope)
        for word in words:
            self.remember(word, scope)

    def remember(self: Walker, word: Word, scope: Scope) -> None:
        """Keep a variable whose value the hook can read, and forget any other assignment."""
        name, _, value = word.text.partition('=')
        scope.known.pop(name.removesuffix('+'), None)
        if not word.dynamic or scope.directory is None or scope.unsure or self.optional or scope.altered:
            return
        if SHELL_VARIABLES.fullmatch(name):
            return
        chain = None if self.firm else self.chain
        # An assignment never splits its value, so an unquoted one counts as quoted.
        path = self.known_directory(Word('"' + value.strip('"') + '"', True), scope)
        if path is not None:
            scope.known[name] = KnownValue(path, False, chain)
        elif CURRENT_BRANCH_TEXT.fullmatch(value):
            scope.known[name] = KnownValue(scope.directory, True, chain)

    def held(self: Walker, scope: Scope) -> dict[str, KnownValue]:
        """The known variables that the command walked now can rely on."""
        return {name: value for name, value in scope.known.items() if value.chain in (None, self.chain)}

    def known_directory(self: Walker, word: Word, scope: Scope) -> str | None:
        """The directory a word names when it is the top directory of the current repository, as a
        substitution or through a variable that holds it."""
        if self.toplevel is None or scope.directory is None or scope.unsure or scope.names:
            return None
        value = self.held(scope).get(variable_name(word) or '')
        path = value.directory if value is not None and not value.branch else None
        if TOP_LEVEL_TEXT.fullmatch(word.text):
            path = self.toplevel(scope.directory)
        split = path is not None and not word.text.startswith('"') and re.search(r'[\s*?\[]', path) is not None
        return None if split else path

    def walk_command(self: Walker, node: Simple, scope: Scope) -> None:
        stripped = strip_wrappers(list(node.words), list(node.assignments))
        if stripped is None:
            self.step(node.words, node.assignments, scope, node)
            scope.known.clear()
            self.opaque(scope)
            return
        words, environment = stripped
        for word in environment:
            self.anchor_values(word, scope)
        if not words:
            if node.redirects:  # exec without a program redirects every later command
                self.step([Word('exec')], environment, scope, node)
            return
        self.step(words, environment, scope, node)
        name = words[0].text
        if words[0].dynamic or name in SETTING_BUILTINS | RESERVED_WORDS or ARRAY_ELEMENT.match(name):
            scope.known.clear()
        scope.altered |= alters_names(words)
        if words[0].dynamic:
            self.opaque(scope)
            return
        self.dispatch(Command(words[0].text, words, environment, node), scope)

    def dispatch(self: Walker, command: Command, scope: Scope) -> None:
        name, base, arguments = command.name, command.base, command.words[1:]
        if name in LOOP_HEADERS or name in ('source', '.'):
            scope.values += tuple(arguments)
        if base in ('git', 'gh'):
            self.invocation(command, scope)
        elif base == CAPTURE_WRAPPER:
            self.opaque(scope)
        elif is_opaque_program(name, base, arguments):
            self.opaque(scope)
        elif base in COMMAND_SHELLS:
            self.shell(command, scope)
        elif name in ('cd', 'pushd', 'popd'):
            self.change_directory(command, scope)
        elif name in EXPORTING_BUILTINS:
            self.export(arguments, scope)
        elif name == 'shopt':
            scope.sticky = True
        elif runs_git_word(base, arguments):
            self.opaque(scope)

    def invocation(self: Walker, command: Command, scope: Scope) -> None:
        relative = '/' in command.name and not command.name.startswith('/')
        if relative or scope.directory is None:
            self.opaque(scope)
            return
        self.items.append(Found(command.base, tuple(command.words[1:]), tuple(command.environment),
                                scope.directory, scope.names, command.node.stdin,
                                tuple(self.anchors), scope.unsure, self.changed, tuple(self.steps[:-1]),
                                self.chain, tuple(self.held(scope).items())))

    def shell(self: Walker, command: Command, scope: Scope) -> None:
        """Parse `bash -c '<literal>'` recursively; every other spelling that gives a shell a
        command string or stdin is opaque, and a script operand is not followed."""
        arguments = command.words[1:]
        if exact_command_string(arguments):
            inner = scope.copy()
            inner.known.clear()  # a child shell sees only exported variables
            note_names([assignment_name(word) for word in command.environment], inner)
            depth = child_depth(command.node.depth)
            parser = LooseParser if self.loose else Parser
            self.walk_script(parser(Source(arguments[1].text), self.budget, depth).parse_top(), inner)
        elif shell_runs_string(arguments) or shell_reads_stdin(arguments):
            self.opaque(scope)
        elif names_capture_wrapper(arguments):
            self.capture(command, scope)
        elif runs_git_word(command.base, arguments):
            self.opaque(scope)

    def capture(self: Walker, command: Command, scope: Scope) -> None:
        """A shell whose script operand names the capture wrapper. Data subcommands pass with
        their arguments unexamined; `run` passes only when its literal child holds no git or
        gh word and walking the child, `bash -c '<literal>'` included, finds no invocation or
        opaque construct. Every other form is opaque."""
        arguments = command.words[1:]
        subcommand = capture_subcommand(arguments) if command.base == 'bash' else None
        if subcommand in CAPTURE_DATA_SUBCOMMANDS:
            return
        child = capture_child(arguments[2:]) if subcommand == 'run' else None
        if child is None or any(word.dynamic or CAPTURE_GIT_WORD.search(word.text) for word in child):
            self.opaque(scope)
            return
        known = len(self.items)
        self.walk_command(Simple(command.node.depth, words=list(child)), scope.copy())
        if len(self.items) > known:
            del self.items[known:]
            self.opaque(scope)

    def export(self: Walker, arguments: Sequence[Word], scope: Scope) -> None:
        names: list[str] = []
        for word in arguments:
            if not word.dynamic and word.text.startswith('-'):
                continue
            self.anchor_values(word, scope)
            scope.values += (word,)
            names.append(exported_name(word))
        note_names(names, scope)

    def change_directory(self: Walker, command: Command, scope: Scope) -> None:
        """Literal cd/pushd/popd move the directory; other forms make it unknown."""
        if any(assignment_name(word) == 'CDPATH' for word in command.environment):
            scope.sticky = True
        arguments = command.words[1:]
        if arguments and not arguments[0].dynamic and arguments[0].text == '--':
            arguments = arguments[1:]
        path = self.known_directory(arguments[0], scope) if len(arguments) == 1 and arguments[0].dynamic else None
        if path is not None and not command.environment:
            arguments = [Word(path)]
        single = arguments[0] if len(arguments) == 1 and not arguments[0].dynamic else None
        if command.name == 'popd':
            pop_directory(arguments, scope)
        elif single is not None and STACK_ROTATION.fullmatch(single.text):
            scope.uncertain = True
        elif single is None or not single.text or single.text.startswith('-'):
            scope.directory = None
        else:
            if command.name == 'pushd':
                scope.stack.append((scope.directory, scope.logical, scope.uncertain))
            self.move(scope, single.text)

    def move(self: Walker, scope: Scope, target: str) -> None:
        """Follow bash's logical cd: join, fold `..` lexically, then require a directory."""
        absolute = os.path.isabs(target)
        if scope.directory is None and not absolute:
            return
        logical = os.path.normpath(os.path.join(scope.logical, target))
        canonical = os.path.realpath(logical)
        self.anchors.append(canonical)
        if scope.sticky or (scope.uncertain and not absolute) or not accessible_directory(canonical):
            scope.uncertain = True
            return
        scope.directory, scope.logical, scope.last_known = canonical, logical, canonical
        scope.uncertain = False


def walk_command_text(command: str, cwd: str, toplevel: Callable[[str], str | None] | None = None) -> Walker:
    walker = Walker(Budget(), cwd, toplevel=toplevel)
    walker.walk_script(parse_script(command, walker.budget), Scope(cwd, cwd, cwd))
    return walker


def walk_loosely(command: str, cwd: str) -> Walker:
    """Walk a text with loops and conditions, nested shell strings included."""
    walker = Walker(Budget(), cwd, loose=True)
    walker.walk_script(LooseParser(Source(command), walker.budget, 0).parse_top(), Scope(cwd, cwd, cwd))
    return walker


def may_write(node: Simple) -> bool:
    """Whether a simple command may change files, the index, refs or configuration.

    Directory changes, assignments and exports, data programs and read-only git only
    write through a write redirection; a literal shell string is judged by its contents.
    """
    if node.writes:
        return True
    stripped = strip_wrappers(list(node.words), list(node.assignments))
    if stripped is None:
        return True
    words = stripped[0]
    if not words:
        return False
    if words[0].dynamic:
        return True
    name, arguments = words[0].text, words[1:]
    base = name.rsplit('/', 1)[-1]
    if name in ('cd', 'pushd', 'popd') or name in EXPORTING_BUILTINS or base in DATA_PROGRAMS:
        return False
    if base == 'git':
        return not read_only_git(arguments)
    if base in COMMAND_SHELLS:
        return not exact_command_string(arguments)
    return True


def read_only_git(arguments: Sequence[Word]) -> bool:
    """A git command that only reads: a listed subcommand without a file-writing option."""
    layout = git_layout(arguments)
    if layout.unknown:
        return False
    if layout.index is None:
        return True
    subcommand = arguments[layout.index]
    if subcommand.dynamic or subcommand.text not in READ_ONLY_GIT_SUBCOMMANDS:
        return False
    return not any(word.dynamic or word.text.startswith(WRITING_GIT_OPTIONS)
                   for word in arguments[layout.index + 1:])


def pop_directory(arguments: Sequence[Word], scope: Scope) -> None:
    if arguments or not scope.stack:
        scope.uncertain = True
        return
    directory, logical, uncertain = scope.stack.pop()
    scope.directory, scope.logical, scope.uncertain = directory, logical, uncertain
    scope.last_known = directory or scope.last_known


def accessible_directory(path: str) -> bool:
    return os.path.isdir(path) and os.access(path, os.X_OK)


def note_names(names: Iterable[str], scope: Scope) -> None:
    """Remember assigned or exported names that redirect git; CDPATH defeats the walk."""
    listed = tuple(names)
    scope.names += tuple(name for name in listed if is_sensitive_name(name) or name in GH_REDIRECTS)
    if 'CDPATH' in listed or DYNAMIC_NAME in listed:
        scope.sticky = True


def exported_name(word: Word) -> str:
    match = VARIABLE_NAME.match(word.text)
    complete = match is not None and word.text[match.end():match.end() + 1] in ('', '=', '+')
    return match.group(0) if match and complete else DYNAMIC_NAME


def child_depth(depth: int) -> int:
    if depth + 1 > MAX_DEPTH:
        raise LimitExceeded('depth')
    return depth + 1


def is_git_name(name: str) -> bool:
    return name.startswith('GIT_') or name == DYNAMIC_NAME


def is_sensitive_name(name: str) -> bool:
    """Names that decide which repository, configuration or git binary is used."""
    return is_git_name(name) or name in SENSITIVE_NAMES


def strip_wrappers(words: list[Word], environment: list[Word]) -> tuple[list[Word], list[Word]] | None:
    """Remove supported wrappers, matched by basename (busybox runs the applet its next word
    names); None for an unsupported use."""
    while words and not words[0].dynamic:
        name, rest = words[0].text.rsplit('/', 1)[-1], words[1:]
        if name in SIMPLE_WRAPPERS:
            if rest and (rest[0].dynamic or rest[0].text.startswith('-')):
                return None
        elif name == 'env':
            while rest and ASSIGNMENT.match(rest[0].text):
                environment.append(rest.pop(0))
            if rest and rest[0].text.startswith('-'):
                return None
        elif name == 'timeout':
            if not rest or rest[0].dynamic or not DURATION.fullmatch(rest[0].text):
                return None
            rest = rest[1:]
        elif name == 'busybox':
            if not rest or rest[0].dynamic or rest[0].text.startswith('-'):
                return None
        else:
            break
        words = rest
    return words, environment


def is_opaque_program(name: str, base: str, arguments: list[Word]) -> bool:
    if name in OPAQUE_PROGRAMS or base in OPAQUE_PROGRAMS:
        return True
    if base == 'find' and any(word.text in FIND_EXECUTION for word in arguments):
        return True
    return base in OTHER_SHELLS and (shell_runs_string(arguments) or shell_reads_stdin(arguments))


def names_capture_wrapper(arguments: Sequence[Word]) -> bool:
    """A literal shell script operand whose base name is the capture wrapper's."""
    operand = scan_shell(arguments).operand
    if operand is None or arguments[operand].dynamic:
        return False
    return arguments[operand].text.rsplit('/', 1)[-1] == CAPTURE_WRAPPER


def capture_subcommand(arguments: Sequence[Word]) -> str | None:
    """The literal subcommand of the supported wrapper form: the script operand comes first
    and is a literal absolute path ending in /scripts/capture-output.sh."""
    if len(arguments) < 2 or arguments[0].dynamic or arguments[1].dynamic:
        return None
    path = arguments[0].text
    return arguments[1].text if path.startswith('/') and path.endswith(CAPTURE_WRAPPER_SUFFIX) else None


def capture_child(arguments: Sequence[Word]) -> Sequence[Word] | None:
    """The child argument vector of `run`: known options, each at most once with one literal
    word, then `--` and a non-empty program word; None for any other form."""
    seen: set[str] = set()
    index = 0
    while index < len(arguments):
        word = arguments[index]
        if word.dynamic:
            return None
        if word.text == '--':
            child = arguments[index + 1:]
            return child if child and child[0].text else None
        if word.text not in CAPTURE_RUN_OPTIONS or word.text in seen or index + 1 >= len(arguments):
            return None
        if arguments[index + 1].dynamic:
            return None
        seen.add(word.text)
        index += 2
    return None


def runs_git_word(base: str, arguments: Sequence[Word]) -> bool:
    """A program that may execute its arguments is given a git or gh program word."""
    if base in DATA_PROGRAMS:
        return False
    return any(not word.dynamic and word.text.rsplit('/', 1)[-1] in ('git', 'gh') for word in arguments)


@dataclass(frozen=True)
class ShellScan:
    """A shell's leading options read with bash's own grammar: whether any of them selects a
    command string or stdin (c or s in a - or + bundle, or a word the scanner does not fully
    understand), and the index of the first operand (None when the shell reads stdin)."""
    selects: bool
    operand: int | None


OPAQUE_SHELL = ShellScan(True, None)


def bundle_reading(text: str) -> tuple[bool, int] | None:
    """A - or + bundle of known letters: whether it selects a command string or stdin and how
    many words its o and O letters take; None for an unknown letter or a single-dash spelling
    of a long option, which bash reads as that long option."""
    letters = text[1:]
    if (text[0] == '-' and letters in SHELL_LONG_OPTIONS) or any(letter not in SHELL_LETTERS for letter in letters):
        return None
    return any(letter in 'cs' for letter in letters), sum(letter in 'oO' for letter in letters)


def scan_shell(arguments: Sequence[Word]) -> ShellScan:
    """Known long options before the first short option (--rcfile and --init-file take a word),
    bundles of known letters, and -- ending the options; anything else is opaque."""
    index, selects, short = 0, False, False
    while index < len(arguments):
        word = arguments[index]
        if word.dynamic or word.text in ('-', '+'):
            return OPAQUE_SHELL
        if word.text == '--':
            return operand_scan(arguments, index + 1, selects)
        if word.text.startswith('--'):
            name = word.text[2:]
            if short or name not in SHELL_LONG_OPTIONS:
                return OPAQUE_SHELL
            index += 2 if name in SHELL_LONG_VALUES else 1
        elif word.text[:1] in ('-', '+'):
            reading = bundle_reading(word.text)
            if reading is None:
                return OPAQUE_SHELL
            selects, short = selects or reading[0], True
            index += 1 + reading[1]
        else:
            return operand_scan(arguments, index, selects)
    return ShellScan(selects, None)


def operand_scan(arguments: Sequence[Word], index: int, selects: bool) -> ShellScan:
    """The first operand; a missing one, a dynamic one, or one naming standard input
    (/dev/stdin, /dev/fd/N, /proc/self/fd/N, /proc/<pid>/fd/N) reads the command from stdin."""
    if index >= len(arguments):
        return ShellScan(selects, None)
    word = arguments[index]
    path = '/' + os.path.normpath(word.text).lstrip('/') if word.text.startswith('/') else word.text
    if word.dynamic or STDIN_OPERAND.fullmatch(path):
        return OPAQUE_SHELL
    return ShellScan(selects, index)


def exact_command_string(arguments: Sequence[Word]) -> bool:
    """The one supported form: exactly -c, then a literal string that is not an option word."""
    if len(arguments) < 2 or arguments[0].dynamic or arguments[0].text != '-c':
        return False
    return not arguments[1].dynamic and not arguments[1].text.startswith(('-', '+'))


def shell_runs_string(arguments: Sequence[Word]) -> bool:
    """Whether the options select a command string or stdin in any spelling, or cannot be read."""
    return scan_shell(arguments).selects


def shell_reads_stdin(arguments: Sequence[Word]) -> bool:
    """Whether the shell takes its commands from stdin: no operand after the options."""
    return scan_shell(arguments).operand is None


def skip_quoted(text: str, index: int) -> int:
    """The index after the escape, single-quoted or double-quoted span at index."""
    char = text[index]
    if char == '\\':
        return index + 2
    position = index + 1
    while position < len(text) and text[position] != char:
        position += 2 if char == '"' and text[position] == '\\' else 1
    if position >= len(text):
        raise ParseError('unterminated quote in expansion')
    return position + 1


def gh_positionals(words: Sequence[Word]) -> list[int]:
    """Indexes of the first two gh command words, skipping flags and --repo values."""
    positions: list[int] = []
    index = 0
    while index < len(words) and len(positions) < 2:
        word = words[index]
        if not word.dynamic and word.text in GH_VALUE_FLAGS:
            index += 2
            continue
        if word.dynamic or not word.text.startswith('-') or word.text == '-':
            positions.append(index)
        index += 1
    return positions


# ── Git command layout ─────────────────────────────────────────────────

def git_layout(words: Sequence[Word]) -> GitLayout:
    index = 0
    while index < len(words):
        word = words[index]
        if word.dynamic:
            return GitLayout(index, index, False)
        text = word.text
        if text in GLOBAL_VALUE_OPTIONS:
            if index + 1 >= len(words):
                return GitLayout(len(words), None, False)
            index += 2
        elif text in GLOBAL_FLAGS or text.startswith(GLOBAL_ATTACHED_PREFIXES):
            index += 1
        elif text.startswith('-'):
            return GitLayout(index, None, True)
        else:
            return GitLayout(index, index, False)
    return GitLayout(len(words), None, False)


def unsupported_global_options(words: Sequence[Word]) -> bool:
    index = 0
    while index < len(words):
        word = words[index]
        if word.dynamic:
            return True
        if word.text == '-C':
            if index + 1 < len(words) and words[index + 1].dynamic:
                return True
            index += 2
            continue
        if word.text not in ACCEPTED_GLOBAL_FLAGS:
            return True
        index += 1
    return False


def effective_directory(found: Found) -> str:
    """Apply every literal `git -C`; a dynamic value leaves the directory before it."""
    directory = found.directory
    if found.program != 'git':
        return directory
    layout = git_layout(found.words)
    index = 0
    while index < layout.globals_end:
        word = found.words[index]
        if word.text == '-C' and index + 1 < len(found.words):
            value = found.words[index + 1]
            if value.dynamic:
                break
            if value.text:
                directory = os.path.realpath(os.path.join(directory, value.text))
            index += 2
        else:
            index += 2 if word.text in GLOBAL_VALUE_OPTIONS else 1
    return directory


def rule_key(invocation: Invocation) -> str | None:
    """The dispatch-table key of a governed invocation, or None."""
    words = invocation.words
    if invocation.program == 'gh':
        command = [words[index] for index in gh_positionals(words)]
        if not command or command[0].dynamic:
            return None
        if command[0].text == 'api':
            return 'gh api'
        literal = len(command) == 2 and not command[1].dynamic
        return 'gh pr merge' if literal and [word.text for word in command] == ['pr', 'merge'] else None
    index = git_layout(words).index
    if index is None or words[index].dynamic or words[index].text not in GOVERNED_GIT_SUBCOMMANDS:
        return None
    return words[index].text


def needs_verification(invocation: Invocation) -> bool:
    """Governed, or possibly governed: a dynamic subcommand or a name that may be an alias."""
    if invocation.governed:
        return True
    words = invocation.words
    if invocation.program == 'gh':
        command = [words[index] for index in gh_positionals(words)]
        return bool(command) and (command[0].dynamic or (command[0].text == 'pr' and len(command) > 1
                                                         and command[1].dynamic))
    layout = git_layout(words)
    if layout.unknown:
        return True
    if layout.index is None:
        return False
    subcommand = words[layout.index]
    return subcommand.dynamic or subcommand.text not in GIT_BUILTINS


# ── Sanitized git reads ────────────────────────────────────────────────

class GitReadTimeout(Exception):
    """A git read exceeded its time limit."""


@dataclass(frozen=True)
class GitRead:
    returncode: int
    stdout: str


class EventEnvironment(dict[str, str]):
    """The hook environment of one event with the git reads made for it in repositories with a
    production scope. A repository does not change while an event is decided, so a repeated read
    returns the first answer; ``network`` is the time left for reads of GitHub."""

    def __init__(self: EventEnvironment, environ: Mapping[str, str]) -> None:
        super().__init__(environ)
        self.reads: dict[tuple[str, ...], GitRead] = {}
        self.network = GH_READ_SECONDS


def git_environment(environ: Mapping[str, str]) -> dict[str, str]:
    environment = {key: value for key, value in environ.items() if key not in SANITIZED_GIT_VARIABLES}
    environment['GIT_OPTIONAL_LOCKS'] = '0'
    environment['GIT_TERMINAL_PROMPT'] = '0'
    return environment


def read_git(arguments: Sequence[str], directory: str, environ: Mapping[str, str]) -> GitRead:
    """Run one read-only git command; in a repository that opted in to a production scope,
    once per event for equal arguments and directory."""
    reads = environ.reads if isinstance(environ, EventEnvironment) and opted_in(directory) else {}
    key = (directory, *arguments)
    if key not in reads:
        reads[key] = run_read(['git', '-c', 'core.fsmonitor=false', *arguments], directory,
                              git_environment(environ), GIT_READ_SECONDS)
    return reads[key]


def run_read(words: Sequence[str], directory: str, environment: Mapping[str, str], seconds: float) -> GitRead:
    """Run one read-only command; the whole process group is killed on timeout."""
    process = subprocess.Popen(list(words), cwd=directory, env=environment, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                               start_new_session=True)
    try:
        output, _ = process.communicate(timeout=seconds)
    except subprocess.TimeoutExpired:
        stop_process_group(process)
        raise GitReadTimeout(' '.join(words)) from None
    except BaseException:  # the wall-clock budget or any failure must not leave the read running
        stop_process_group(process)
        raise
    return GitRead(process.returncode, output.decode('utf-8', 'surrogateescape'))


def stop_process_group(process: subprocess.Popen[bytes]) -> None:
    """Kill the read's process group and drain its output for a bounded time only: a child
    that left the group may hold the pipe open after the group is gone."""
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        process.kill()
    try:
        process.communicate(timeout=DRAIN_SECONDS)
    except subprocess.TimeoutExpired:
        if process.stdout is not None:
            process.stdout.close()
        process.wait()


def read_repository(directory: str, environ: Mapping[str, str]) -> tuple[str, str] | None:
    """Top level and common directory, or None outside a work tree."""
    result = read_git(['rev-parse', '--path-format=absolute', '--show-toplevel', '--git-common-dir'],
                      directory, environ)
    lines = result.stdout.split('\n')
    if result.returncode != 0 or len(lines) < 2 or not lines[0] or not lines[1]:
        return None
    return lines[0], lines[1]


def is_alias(name: str, directory: str, environ: Mapping[str, str]) -> bool:
    return read_git(['config', '--get', 'alias.' + name], directory, environ).returncode == 0


# ── Resolution ─────────────────────────────────────────────────────────

def resolve(command: str, context: Context) -> Resolution:
    """Parse the command and resolve every git/gh invocation inside registered work trees."""
    registered = in_project(context.cwd, context)
    try:
        walker = walk_command_text(command, context.cwd, lambda directory: scoped_toplevel(directory, context))
    except ParseError:
        return Resolution((), unparsed_decision(command, context) if registered else NOT_APPLICABLE)
    except LimitExceeded:
        return Resolution((), denial('limit-exceeded') if registered else NOT_APPLICABLE)
    try:
        return resolve_items(walker.items, context)
    except GitReadTimeout:
        return Resolution((), denial('limit-exceeded'))
    except OSError:
        return Resolution((), denial('internal-error'))


def unparsed_decision(command: str, context: Context) -> Decision:
    try:
        return NOT_APPLICABLE if tolerated_text(command, context) else denial('unsupported-form')
    except GitReadTimeout:
        return denial('limit-exceeded')


def resolve_items(items: Sequence[Found | Opaque], context: Context) -> Resolution:
    invocations: list[Invocation] = []
    denials: list[Decision] = []
    for item in items:
        if isinstance(item, Opaque):
            if anchored(item.anchors, context) and not tolerated(item, context):
                denials.append(denial('unsupported-form'))
            continue
        result = resolve_found(item, context)
        if isinstance(result, Decision):
            denials.append(result)
        elif isinstance(result, Invocation):
            invocations.append(result)
        elif result is not None:
            invocations.extend(result)
    return Resolution(tuple(invocations), combine(denials) if denials else None)


def anchored(paths: Iterable[str], context: Context) -> bool:
    return any(in_project(path, context) for path in paths)


def resolve_found(found: Found, context: Context) -> Invocation | list[Invocation] | Decision | None:
    directory = effective_directory(found)
    project = project_for(directory, context.roots)
    draft = Invocation(found.program, found.words, directory, None, None, project or '',
                       found.environment, found.inherited, found.stdin)
    if found.uncertain:
        targets = (*found.anchors, directory, *redirect_targets(draft), *environment_targets(draft))
        verify = needs_verification(draft) and anchored(targets, context)
        return denial('unsupported-form') if verify else None
    if project is None and needs_verification(draft) and worktree_scope(directory, context) is not None:
        project = directory
        draft = replace(draft, project=directory)
    if project is None:
        return redirected(draft, found, context)
    if not os.path.isdir(directory):
        return denial('unsupported-form') if needs_verification(draft) else None
    location = read_repository(directory, context.environ)
    if location is None:
        if found.changed and needs_verification(draft):
            return denial('unsupported-form')
        return redirected(draft, found, context)
    subcommand = draft.subcommand if found.program == 'git' else None
    alias = (subcommand is not None and not draft.words[draft.layout.index or 0].dynamic
             and subcommand not in GIT_BUILTINS and is_alias(subcommand, directory, context.environ))
    draft = replace(draft, repository=location[0], common_dir=location[1], alias=alias,
                    state_changed=found.changed, pending=found.changed)
    return after_earlier_steps(draft, found, context) if scoped(draft, context) else draft


# ── Rules ──────────────────────────────────────────────────────────────

Rule = Callable[[Invocation, Context], Decision | None]

# Options of the governed subcommands, as git's parse-options declares them.
ADD_OPTIONS = (
    OptionSpec('dry-run', 'n'), OptionSpec('verbose', 'v'), OptionSpec('interactive', 'i'),
    OptionSpec('patch', 'p'), OptionSpec('unified', 'U', 'required', negatable=False),
    OptionSpec('inter-hunk-context', None, 'required', negatable=False), OptionSpec('edit', 'e'),
    OptionSpec('force', 'f'), OptionSpec('update', 'u'), OptionSpec('renormalize'),
    OptionSpec('intent-to-add', 'N'), OptionSpec('all', 'A'), OptionSpec('ignore-removal'),
    OptionSpec('refresh'), OptionSpec('ignore-errors'), OptionSpec('ignore-missing'), OptionSpec('sparse'),
    OptionSpec('chmod', None, 'required'), OptionSpec('pathspec-from-file', None, 'required'),
    OptionSpec('pathspec-file-nul'))
COMMIT_OPTIONS = (
    OptionSpec('quiet', 'q'), OptionSpec('verbose', 'v'), OptionSpec('file', 'F', 'required'),
    OptionSpec('author', None, 'required'), OptionSpec('date', None, 'required'),
    OptionSpec('message', 'm', 'required', repeatable=True), OptionSpec('reedit-message', 'c', 'required'),
    OptionSpec('reuse-message', 'C', 'required'), OptionSpec('fixup', None, 'required'),
    OptionSpec('squash', None, 'required'), OptionSpec('reset-author'),
    OptionSpec('trailer', None, 'required', repeatable=True, negatable=False), OptionSpec('signoff', 's'),
    OptionSpec('template', 't', 'required'), OptionSpec('edit', 'e'), OptionSpec('cleanup', None, 'required'),
    OptionSpec('status'), OptionSpec('gpg-sign', 'S', 'optional'), OptionSpec('all', 'a'),
    OptionSpec('include', 'i'), OptionSpec('interactive'), OptionSpec('patch', 'p'),
    OptionSpec('unified', 'U', 'required', negatable=False),
    OptionSpec('inter-hunk-context', None, 'required', negatable=False), OptionSpec('only', 'o'),
    OptionSpec('no-verify', 'n', negatable=False), OptionSpec('verify'), OptionSpec('dry-run'),
    OptionSpec('short'), OptionSpec('branch'), OptionSpec('ahead-behind'), OptionSpec('porcelain'),
    OptionSpec('long'), OptionSpec('null', 'z'), OptionSpec('amend'),
    OptionSpec('no-post-rewrite', negatable=False), OptionSpec('post-rewrite'),
    OptionSpec('untracked-files', 'u', 'optional'), OptionSpec('pathspec-from-file', None, 'required'),
    OptionSpec('pathspec-file-nul'), OptionSpec('allow-empty'), OptionSpec('allow-empty-message'))


# ── Option variants ────────────────────────────────────────────────────

def option_variants(words: Sequence[str], specs: Sequence[OptionSpec]) -> list[ParsedOptions] | None:
    """Every reading of the words: an ambiguous long prefix stands for each candidate.

    None means the readings exceed MAX_OPTION_VARIANTS and cannot all be checked.
    """
    pending, done = [list(words)], []
    while pending:
        current = pending.pop(0)
        parsed = parse_options(current, specs)
        if parsed.error != 'ambiguous-option':
            done.append(parsed)
            continue
        index = ambiguous_index(current, specs)
        pending.extend(spelled_out(current, index, name) for name in parsed.candidates)
        if len(pending) + len(done) > MAX_OPTION_VARIANTS:
            return None
    return done


def ambiguous_index(words: Sequence[str], specs: Sequence[OptionSpec]) -> int:
    """The index of the first word that parse-options reports as ambiguous."""
    for end in range(1, len(words) + 1):
        if parse_options(words[:end], specs).error == 'ambiguous-option':
            return end - 1
    return len(words) - 1


def spelled_out(words: Sequence[str], index: int, name: str) -> list[str]:
    """The words with the ambiguous prefix replaced by one full candidate name."""
    prefix, equals, value = words[index][2:].partition('=')
    option = name if name.startswith(prefix) else 'no-' + name
    return [*words[:index], '--' + option + equals + value, *words[index + 1:]]


def state_changed(invocation: Invocation) -> bool:
    """Call before reading repository or file state: an earlier part of the same command
    may have written, so the read would describe state the invocation will not see."""
    return invocation.state_changed


def usable(variants: list[ParsedOptions] | None) -> list[ParsedOptions]:
    return [parsed for parsed in variants or [] if parsed.error is None]


def asking(reason: str, rule: str, failure: str | None = None) -> Decision:
    return Decision('ask', reason, rule, failure)


# ── Path operands ──────────────────────────────────────────────────────

def operand_reason(parsed: ParsedOptions, invocation: Invocation, context: Context) -> str | None:
    """The staging reason an operand list fails with, or None when every operand is a file."""
    if '.' in parsed.operands:
        return BLANKET_STAGING
    if parsed.last('pathspec-from-file') not in (None, False):
        return STAGING_NOT_FILE
    if parsed.operands and state_changed(invocation):
        return 'unsupported-form'
    return None if literal_files(parsed.operands, invocation, context) else STAGING_NOT_FILE


def path_kind(operand: str, directory: str) -> str:
    """'file' (including any symlink), 'missing', or 'other' for directories and patterns."""
    if not operand or operand.startswith(':') or '\x00' in operand:
        return 'other'
    if any(char in GLOB_CHARACTERS for char in operand):
        return 'other'
    path = os.path.join(directory, operand)
    if os.path.islink(path):
        return 'file'
    if os.path.isdir(path):
        return 'other'
    return 'file' if os.path.lexists(path) else 'missing'


def literal_files(operands: Sequence[str], invocation: Invocation, context: Context) -> bool:
    """Every operand exists as a file or symlink, or is a tracked path deleted from the work
    tree; an earlier part of the same command may still create a missing one."""
    missing: list[str] = []
    for operand in operands:
        if creates_directory(operand, invocation):
            return False
        kind = path_kind(operand, invocation.directory)
        if kind == 'other':
            return False
        if kind == 'missing':
            missing.append(operand)
    if invocation.pending:
        missing = [operand for operand in missing if not plausible_file(operand, invocation)]
    return not missing or tracked_paths(missing, invocation, context)


# Names that programs give to files: a suffix, a dot file, or a name such as Makefile or LICENSE.
FILE_NAME = re.compile(r'.*\.[A-Za-z0-9]{1,12}|[A-Z][a-z]+file|[A-Z][A-Z0-9_-]*')


def plausible_file(operand: str, invocation: Invocation) -> bool:
    """Whether a path an earlier part of the command may create is a file and not a directory."""
    path = os.path.normpath(os.path.join(invocation.directory, operand))
    return path in invocation.touched or FILE_NAME.fullmatch(os.path.basename(path)) is not None


def creates_directory(operand: str, invocation: Invocation) -> bool:
    """Whether an earlier part of the same command makes the operand a directory."""
    path = os.path.normpath(os.path.join(invocation.directory, operand))
    return any(made == path or made.startswith(path + os.sep) for made in invocation.created)


def tracked_paths(paths: Sequence[str], invocation: Invocation, context: Context) -> bool:
    result = read_git(['--literal-pathspecs', 'ls-files', '-z', '--', *paths], invocation.directory,
                      context.environ)
    if result.returncode != 0:
        return False
    directory = invocation.directory
    listed = {os.path.normpath(os.path.join(directory, entry)) for entry in result.stdout.split('\x00') if entry}
    return all(os.path.normpath(os.path.join(directory, path)) in listed for path in paths)


# ── Staging rules ──────────────────────────────────────────────────────

def staging_options(invocation: Invocation) -> list[ParsedOptions] | None:
    return option_variants(invocation.argv, ADD_OPTIONS)


def adds_everything(parsed: ParsedOptions) -> bool:
    """--all and --ignore-removal share one setting in git; the last of them decides."""
    removal: OptionValue | None = None
    for name, value in parsed.options:
        if name == 'all':
            removal = value
        elif name == 'ignore-removal':
            removal = not value
    return removal is True or parsed.last('update') is True or parsed.last('renormalize') is True


def check_staging_options(invocation: Invocation, context: Context) -> Decision | None:
    """Options git would reject, or more readings than can be checked, cannot be verified."""
    variants = staging_options(invocation)
    if variants is None or any(parsed.error for parsed in variants):
        return denial('unsupported-form')
    return None


def check_blanket_staging(invocation: Invocation, context: Context) -> Decision | None:
    """R01: update-all flags or the current directory as an operand."""
    for parsed in usable(staging_options(invocation)):
        if adds_everything(parsed) or '.' in parsed.operands:
            return denial(BLANKET_STAGING, 'R01')
    return None


def check_staging_not_file(invocation: Invocation, context: Context) -> Decision | None:
    """R02: directories, patterns, pathspec magic, unknown paths or a pathspec file."""
    for parsed in usable(staging_options(invocation)):
        reason = operand_reason(parsed, invocation, context)
        if reason in (STAGING_NOT_FILE, 'unsupported-form'):
            return denial(reason, 'R02')
    return None


def check_interactive_staging(invocation: Invocation, context: Context) -> Decision | None:
    """R03: interactive forms choose content that cannot be checked in advance."""
    for parsed in usable(staging_options(invocation)):
        if any(parsed.last(key) is True for key in INTERACTIVE_OPTIONS):
            return denial('unsupported-form', 'R03')
    return None


def check_ignored_path(invocation: Invocation, context: Context) -> Decision | None:
    """R04: forcing a path the repository's own ignore rules exclude needs the owner."""
    for parsed in usable(staging_options(invocation)):
        if parsed.last('force') is not True or not parsed.operands:
            continue
        if state_changed(invocation):
            return denial('unsupported-form', 'R04')
        result = read_git(['check-ignore', '--', *parsed.operands], invocation.directory, context.environ)
        if result.returncode == 0:
            return asking('staging-ignored-path', 'R04')
        if result.returncode != 1:
            return denial('unsupported-form', 'R04')
    return None


# ── Commit rules ───────────────────────────────────────────────────────

def option_words(invocation: Invocation) -> list[str]:
    """Argument texts; the commit-message heredoc word becomes a NUL-led placeholder."""
    return [MESSAGE_PLACEHOLDER + str(index) if word.form == 'commit-message' else word.text
            for index, word in enumerate(invocation.arguments)]


def placeholder_messages(invocation: Invocation) -> dict[str, str | None]:
    return {MESSAGE_PLACEHOLDER + str(index): word.message
            for index, word in enumerate(invocation.arguments) if word.form == 'commit-message'}


def commit_options(invocation: Invocation) -> list[ParsedOptions] | None:
    return option_variants(option_words(invocation), COMMIT_OPTIONS)


def check_commit_options(invocation: Invocation, context: Context) -> Decision | None:
    """Rejected options, too many readings, or a message heredoc used as anything but -m."""
    variants = commit_options(invocation)
    if variants is None or any(parsed.error for parsed in variants):
        return denial('unsupported-form')
    placeholders = set(placeholder_messages(invocation))
    for parsed in variants:
        if placeholders - set(parsed.every('message')):
            return denial('unsupported-form', 'R31')
    return None


def check_commit_all(invocation: Invocation, context: Context) -> Decision | None:
    """R06: -a and --all, alone or bundled."""
    if any(parsed.last('all') is True for parsed in usable(commit_options(invocation))):
        return denial('commit-all', 'R06')
    return None


def check_commit_paths(invocation: Invocation, context: Context) -> Decision | None:
    """R07: commit path operands, with or without -i/-o, are checked like staging operands."""
    for parsed in usable(commit_options(invocation)):
        reason = operand_reason(parsed, invocation, context)
        if reason is not None:
            return denial(reason, 'R07')
    return None


def check_commit_message(invocation: Invocation, context: Context) -> Decision | None:
    """R08 and R09: the message must be readable statically and free of forbidden patterns."""
    results: list[Decision] = []
    for parsed in usable(commit_options(invocation)):
        text = commit_text(parsed, invocation, context)
        if text is None:
            results.append(denial(UNVERIFIABLE_MESSAGE, 'R08'))
        elif forbidden_message(text):
            results.append(denial('commit-message-forbidden', 'R09'))
    return combine(results) if results else None


def check_rewrite_published(invocation: Invocation, context: Context) -> Decision | None:
    """R10: amending a commit that any remote-tracking ref already contains."""
    if not any(parsed.last('amend') is True for parsed in usable(commit_options(invocation))):
        return None
    if state_changed(invocation):
        return denial('unsupported-form', 'R10')
    if own_branch(current_branch(invocation, context), invocation, context):
        return None
    if invocation.head in (UNKNOWN_HEAD, MERGED_BASE):
        return denial('unsupported-form', 'R10')
    result = read_git(['for-each-ref', '--contains', invocation.head or 'HEAD', '--format=%(refname)', 'refs/remotes/'],
                      invocation.directory, context.environ)
    if result.returncode != 0:
        return denial('unsupported-form', 'R10')
    return asking('rewrite-published', 'R10') if result.stdout.strip() else None


# ── Commit messages ────────────────────────────────────────────────────

def commit_text(parsed: ParsedOptions, invocation: Invocation, context: Context) -> str | None:
    """The full text git would record, or None when it cannot be read statically."""
    if any(parsed.last(key) not in (None, False) for key in REUSED_MESSAGE_OPTIONS):
        return fixup_text(parsed, invocation, context)
    if parsed.last('edit') is True:
        return None
    body = message_body(parsed, invocation, context)
    trailers = [str(value) for value in parsed.every('trailer')]
    if body is None or (trailers and trailers_configured(invocation, context)):
        return None
    return join_message([body], trailers)


def fixup_text(parsed: ParsedOptions, invocation: Invocation, context: Context) -> str | None:
    """In a project with a production scope, the message of --fixup <commit>, which repeats the
    subject of a commit that earlier parts of the command leave in place."""
    target = parsed.last('fixup')
    given = {name for name, value in parsed.options if value not in (None, False)}
    if invocation.files is None or not invocation.files.same_commit or invocation.head is not None:
        return None
    if not isinstance(target, str) or ':' in target or target.startswith('-') or MESSAGE_PLACEHOLDER in target:
        return None
    if given & {*REUSED_MESSAGE_OPTIONS, 'message', 'file', 'edit', 'trailer', 'amend'} != {'fixup'}:
        return None
    result = read_git(['log', '-1', '--format=%s', target, '--'], invocation.directory, context.environ)
    return 'fixup! ' + result.stdout if result.returncode == 0 and result.stdout.strip() else None


def message_body(parsed: ParsedOptions, invocation: Invocation, context: Context) -> str | None:
    """-F text, then every -m value; --amend --no-edit alone keeps the HEAD message."""
    parts: list[str | None] = []
    source = parsed.last('file')
    if isinstance(source, str):
        parts.append(message_file(source, invocation))
    known = placeholder_messages(invocation)
    parts.extend(known.get(value, value) if isinstance(value, str) else None
                 for value in parsed.every('message'))
    if not parts and parsed.last('amend') is True and parsed.last('edit') is False:
        parts.append(head_message(invocation, context))
    if not parts or any(part is None for part in parts):
        return None
    return '\n\n'.join(part for part in parts if part is not None)


def message_file(value: str, invocation: Invocation) -> str | None:
    """-F text: the literal heredoc or here-string for '-', else the file's bytes."""
    if MESSAGE_PLACEHOLDER in value:
        return None
    if value == '-':
        stdin = invocation.stdin
        return None if stdin is None or stdin.dynamic else stdin.text
    if invocation.files is not None:
        return invocation.files.text(os.path.join(invocation.directory, value))
    if invocation.pending:
        return None
    return read_message_file(os.path.join(invocation.directory, value))


def read_message_file(path: str) -> str | None:
    """A regular file of at most MAX_MESSAGE_FILE_BYTES; opening never blocks on a FIFO."""
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    except OSError:
        return None
    if not stat.S_ISREG(os.fstat(descriptor).st_mode):
        os.close(descriptor)
        return None
    with os.fdopen(descriptor, 'rb') as stream:
        data = stream.read(MAX_MESSAGE_FILE_BYTES + 1)
    if len(data) > MAX_MESSAGE_FILE_BYTES:
        return None
    return data.decode('utf-8', 'surrogateescape')


def head_message(invocation: Invocation, context: Context) -> str | None:
    if state_changed(invocation) or invocation.head in (UNKNOWN_HEAD, MERGED_BASE):
        return None
    result = read_git(['log', '-1', '--format=%B', invocation.head or 'HEAD'], invocation.directory, context.environ)
    return result.stdout if result.returncode == 0 else None


def trailers_configured(invocation: Invocation, context: Context) -> bool:
    """Trailer configuration can rename or generate trailers, so any of it is unverifiable."""
    if state_changed(invocation):
        return True
    result = read_git(['config', '--get-regexp', r'^trailer\.'], invocation.directory, context.environ)
    return result.returncode != 1


def trailer_line(value: str) -> str:
    """A --trailer value in the 'token: value' form git records."""
    cuts = [index for index in (value.find('='), value.find(':')) if index >= 0]
    if not cuts:
        return value.strip() + ':'
    cut = min(cuts)
    return f'{value[:cut].strip()}: {value[cut + 1:].strip()}'.rstrip()


def join_message(messages: Sequence[str], trailers: Sequence[str]) -> str:
    """Message values as paragraphs, as git joins repeated -m, then the trailers."""
    text = '\n\n'.join(messages)
    if trailers:
        text += '\n\n' + '\n'.join(trailer_line(value) for value in trailers)
    return text


def forbidden_message(text: str) -> bool:
    return any(pattern.search(text) for pattern in FORBIDDEN_PATTERNS)


# ── Protected refs ─────────────────────────────────────────────────────

DEFAULT_PROTECTED = ('main', 'master', 'release/*')
BRANCH_PREFIX = 'refs/heads/'
TAG_PREFIX = 'refs/tags/'
PARTIAL_PREFIXES = ('heads/', 'tags/')
COMMIT_ID = re.compile(r'[0-9a-f]{4,64}')


def protected_branches(remote: str | None, invocation: Invocation, context: Context) -> tuple[str, ...] | None:
    """Protected branch names and patterns for a target remote, or None when the remote's
    default branch is unknown. Without a remote only the fixed and configured entries apply.
    A project with a production scope protects only its production branches. Callers check
    state_changed(invocation) first."""
    scope = production_scope(invocation.directory, context.environ)
    if scope is not None:
        return scope.branches
    names: list[str] = []
    if remote is not None:
        default = remote_default_branch(remote, invocation, context)
        if default is None:
            return None
        names.append(default)
    result = read_git(['config', '--get-all', 'orchestrail.protectedBranch'], invocation.directory,
                      context.environ)
    if result.returncode not in (0, 1):
        return None
    configured = [line for line in result.stdout.split('\n') if line] if result.returncode == 0 else []
    return tuple(dict.fromkeys([*names, *DEFAULT_PROTECTED, *configured]))


def remote_default_branch(remote: str, invocation: Invocation, context: Context) -> str | None:
    """The branch refs/remotes/<remote>/HEAD points to, or None when it is not a symbolic ref."""
    prefix = f'refs/remotes/{remote}/'
    result = read_git(['symbolic-ref', '-q', prefix + 'HEAD'], invocation.directory, context.environ)
    target = result.stdout.strip()
    if result.returncode != 0 or not target.startswith(prefix) or target == prefix:
        return None
    return target[len(prefix):]


def local_protected_branches(invocation: Invocation, context: Context) -> tuple[str, ...] | None:
    """The set for operations on local branches: origin's, or the fixed and configured
    entries when origin is not configured; None when origin has no known default branch."""
    result = read_git(['config', '--get', 'remote.origin.url'], invocation.directory, context.environ)
    if result.returncode not in (0, 1):
        return None
    return protected_branches('origin' if result.returncode == 0 else None, invocation, context)


def is_protected(ref: str, patterns: Sequence[str]) -> bool:
    """A branch ref whose short name matches any protected name or pattern."""
    if not ref.startswith(BRANCH_PREFIX):
        return False
    name = ref[len(BRANCH_PREFIX):]
    return any(fnmatch.fnmatchcase(name, pattern) for pattern in patterns)


# ── Push targets ───────────────────────────────────────────────────────

PUSH_OPTIONS = (
    OptionSpec('verbose', 'v'), OptionSpec('quiet', 'q'), OptionSpec('repo', None, 'required'),
    OptionSpec('all'), OptionSpec('branches'), OptionSpec('mirror'), OptionSpec('delete', 'd'),
    OptionSpec('tags'), OptionSpec('dry-run', 'n'), OptionSpec('porcelain'), OptionSpec('force', 'f'),
    OptionSpec('force-with-lease', None, 'optional', repeatable=True), OptionSpec('force-if-includes'),
    OptionSpec('recurse-submodules', None, 'required'), OptionSpec('thin'),
    OptionSpec('receive-pack', None, 'required'), OptionSpec('exec', None, 'required'),
    OptionSpec('set-upstream', 'u'), OptionSpec('progress'), OptionSpec('prune'),
    OptionSpec('no-verify', negatable=False), OptionSpec('verify'), OptionSpec('follow-tags'),
    OptionSpec('signed', None, 'optional'), OptionSpec('atomic'),
    OptionSpec('push-option', 'o', 'required', repeatable=True), OptionSpec('ipv4', '4', negatable=False),
    OptionSpec('ipv6', '6', negatable=False))
# Options that push refs no refspec names; the first four also replace push.default.
BULK_PUSH_OPTIONS = ('all', 'branches', 'mirror', 'tags', 'follow-tags')
PROGRAM_PUSH_OPTIONS = ('receive-pack', 'exec')
SAFE_SUBMODULE_MODES = (None, False, 'check', 'no')
FALSE_CONFIG_VALUES = frozenset({'false', 'no', 'off', '0', ''})
SAFE_SUBMODULE_CONFIG = FALSE_CONFIG_VALUES | {'check'}
LEASE_SHA = re.compile(r'[0-9a-f]{40}([0-9a-f]{24})?')
SAFE_REF = re.compile(r'[^\s@:\\\x00-\x1f\x7f]+')
PUSH_TARGET_UNKNOWN = 'push-target-unknown'
LEASE_UNVERIFIED = 'push-lease-unverified'


@dataclass(frozen=True)
class PushState:
    """The configuration snapshot and the current branch (None when detached) a push reads."""
    config: Mapping[str, tuple[str, ...]]
    branch: str | None


@dataclass(frozen=True)
class Refspec:
    """One refspec: forced by '+', its source, and its destination; both empty means matching."""
    forced: bool
    source: str
    destination: str

    @property
    def matching(self: Refspec) -> bool:
        return not self.source and not self.destination

    @property
    def deletion(self: Refspec) -> bool:
        return not self.source and bool(self.destination)


@dataclass(frozen=True)
class PushPlan:
    """The resolved target remote, every refspec with a full destination ref, whether the
    remote's configuration pushes refs beyond them, and whether configuration makes the
    push run another program."""
    remote: str
    refspecs: tuple[Refspec, ...]
    bulk: bool
    programs: bool


def read_push_state(invocation: Invocation, context: Context) -> PushState | None:
    listing = read_git(['config', '-z', '--list'], invocation.directory, context.environ)
    head = read_git(['symbolic-ref', '-q', 'HEAD'], invocation.directory, context.environ)
    if listing.returncode != 0 or head.returncode not in (0, 1):
        return None
    ref = invocation.head or (head.stdout.strip() if head.returncode == 0 else '')
    branch = ref[len(BRANCH_PREFIX):] if ref.startswith(BRANCH_PREFIX) else None
    return PushState(parse_config(listing.stdout), branch)


def parse_config(text: str) -> dict[str, tuple[str, ...]]:
    """`git config -z --list` entries; a key without a value is the boolean true."""
    values: dict[str, tuple[str, ...]] = {}
    for entry in text.split('\x00'):
        if entry:
            key, newline, value = entry.partition('\n')
            values[key] = (*values.get(key, ()), value if newline else 'true')
    return values


def setting(state: PushState, key: str) -> str | None:
    """The last value of a key whose section and variable names are lower case."""
    values = state.config.get(key)
    return values[-1] if values else None


def config_true(value: str | None) -> bool:
    return value is not None and value.lower() not in FALSE_CONFIG_VALUES


def push_remote(parsed: ParsedOptions, state: PushState) -> str | None:
    """The configured remote the push targets; a URL, a path, an unknown name or a remote
    with configured push refspecs cannot be resolved."""
    name = target_name(parsed, state)
    if setting(state, f'remote.{name}.url') is None or setting(state, f'remote.{name}.push') is not None:
        return None
    return name


def target_name(parsed: ParsedOptions, state: PushState) -> str:
    """The repository the push names: the first operand, --repo, then the default remote."""
    repository = parsed.last('repo')
    if parsed.operands:
        return parsed.operands[0]
    return repository if isinstance(repository, str) else default_remote(state)


def configured_programs(parsed: ParsedOptions, state: PushState) -> bool:
    """remote.<target>.receivepack runs a program, and push.recurseSubmodules on-demand or
    only, or submodule.recurse, pushes submodules; a command-line choice replaces both."""
    if setting(state, f'remote.{target_name(parsed, state)}.receivepack') is not None:
        return True
    if parsed.last('recurse-submodules') is not None:
        return False
    mode = setting(state, 'push.recursesubmodules')
    unsafe = mode is not None and mode.lower() not in SAFE_SUBMODULE_CONFIG
    return unsafe or config_true(setting(state, 'submodule.recurse'))


def default_remote(state: PushState) -> str:
    """branch.<current>.pushRemote, remote.pushDefault, branch.<current>.remote, then origin."""
    branch = state.branch
    keys = [f'branch.{branch}.pushremote'] if branch else []
    keys += ['remote.pushdefault', *([f'branch.{branch}.remote'] if branch else [])]
    for key in keys:
        value = setting(state, key)
        if value:
            return value
    return 'origin'


def refspec_words(parsed: ParsedOptions) -> list[str] | None:
    """Refspec operands after the remote; `tag <name>` is a tag ref, and --delete names refs."""
    words: list[str] = []
    index, operands = 0, parsed.operands[1:]
    while index < len(operands):
        if operands[index] == 'tag':
            if index + 1 >= len(operands):
                return None
            words.append(TAG_PREFIX + operands[index + 1])
            index += 2
            continue
        words.append(operands[index])
        index += 1
    if parsed.last('delete') is not True:
        return words
    if any(':' in word or word.startswith('+') for word in words):
        return None
    return [':' + word for word in words]


def split_refspec(text: str, state: PushState) -> Refspec | None:
    """`[+]<src>[:<dst>]` split at the last colon, as git splits it, so a source revision may
    hold colons (`:/<text>`, `^{/<text>}`); HEAD is the current branch, and a pattern
    cannot be resolved."""
    forced = text.startswith('+')
    body = text[1:] if forced else text
    if not body or body.startswith('^') or any(char in GLOB_CHARACTERS for char in body):
        return None
    source, colon, destination = body.rpartition(':')
    if not colon:
        source = destination
    if colon and source and not destination:
        return None
    source, destination = full_name(source), full_name(destination)
    if source in ('HEAD', '@'):
        if state.branch is None:
            return None
        source = BRANCH_PREFIX + state.branch
    return Refspec(forced, source, destination if colon else source)


def full_name(name: str) -> str:
    """git matches refs/<name> first, so a short name under heads/ or tags/ names that ref.
    Where git would instead create refs/heads/heads/<name>, this reading fails closed."""
    return 'refs/' + name if name.startswith(PARTIAL_PREFIXES) else name


def default_refspecs(parsed: ParsedOptions, state: PushState) -> tuple[Refspec, ...] | None:
    """The refspec push.default (unset means simple) gives a push without refspecs."""
    if any(parsed.last(key) is True for key in BULK_PUSH_OPTIONS[:4]):
        return ()
    mode = setting(state, 'push.default') or 'simple'
    if mode == 'matching':
        return (Refspec(False, '', ''),)
    branch = state.branch
    if branch is None or mode not in ('simple', 'current', 'upstream', 'tracking'):
        return None
    current = BRANCH_PREFIX + branch
    if mode in ('simple', 'current'):
        return (Refspec(False, current, current),)
    merge = setting(state, f'branch.{branch}.merge')
    return (Refspec(False, current, full_name(merge)),) if merge else None


def requested_refspecs(parsed: ParsedOptions, state: PushState) -> tuple[Refspec, ...] | None:
    words = refspec_words(parsed)
    if words is None:
        return None
    if not words:
        return default_refspecs(parsed, state)
    specs = [split_refspec(word, state) for word in words]
    resolved = tuple(spec for spec in specs if spec is not None)
    return resolved if len(resolved) == len(specs) else None


def tag_only_sources(specs: Sequence[Refspec], invocation: Invocation, context: Context) -> frozenset[str] | None:
    """Short names that name a tag and no branch: sources and, in a project with a production
    scope, deleted names that no local or remote-tracking branch carries."""
    names = {spec.source for spec in specs if spec.source and not spec.source.startswith('refs/')}
    deleted = {spec.destination for spec in specs if spec.deletion and not spec.destination.startswith('refs/')}
    deleted = deleted if deleted and scoped(invocation, context) else set()
    if not names | deleted:
        return frozenset()
    remotes = ['refs/remotes/'] if deleted else []
    patterns = [prefix + name for name in sorted(names | deleted) for prefix in (BRANCH_PREFIX, TAG_PREFIX)]
    result = read_git(['for-each-ref', '--format=%(refname)', *patterns, *remotes], invocation.directory,
                      context.environ)
    if result.returncode != 0:
        return None
    refs = set(result.stdout.split('\n'))
    tracked = {ref.split('/', 3)[3] for ref in refs if ref.startswith('refs/remotes/') and ref.count('/') > 2}
    # After any earlier part, a name that is no known or newly created branch may be a new tag.
    branches = {name for name in names | deleted if BRANCH_PREFIX + name in refs or name in invocation.branches}
    alone = {spec.source for spec in specs if spec.source == spec.destination}
    sources = {name for name in names if TAG_PREFIX + name in refs or invocation.follows
               and (name in alone or not names_commit(name, invocation, context))}
    return frozenset((sources | deleted - tracked) - branches)


def names_commit(name: str, invocation: Invocation, context: Context) -> bool:
    """Whether a push source that is no branch or tag is an explicit commit: an ancestor
    expression, a commit id, or a remote-tracking branch."""
    if '~' in name or '^' in name:
        return True
    if CHANGED_TAGS in invocation.changed:
        return False
    if COMMIT_ID.fullmatch(name):
        found = read_git(['rev-parse', '--verify', '--quiet', name + '^{commit}'], invocation.directory,
                         context.environ)
    else:
        found = read_git(['show-ref', '--verify', '--quiet', 'refs/remotes/' + name], invocation.directory,
                         context.environ)
    return found.returncode == 0


def tag_destinations(specs: Sequence[Refspec], forced: bool, invocation: Invocation,
                     context: Context) -> frozenset[str] | None:
    """In a project with a production scope, short destinations given beside a source that name a
    known tag and no known branch: git updates that tag on the remote. After an earlier part a
    forced push may also move a tag the hook does not know."""
    names = sorted({spec.destination for spec in specs if spec.source and spec.source != spec.destination
                    and spec.destination and not spec.destination.startswith('refs/')})
    if not names or not scoped(invocation, context):
        return frozenset()
    result = read_git(['for-each-ref', '--format=%(refname)'], invocation.directory, context.environ)
    if result.returncode != 0:
        return None
    refs = set(result.stdout.split('\n'))
    tracked = {ref.split('/', 3)[3] for ref in refs if ref.startswith('refs/remotes/') and ref.count('/') > 2}
    possible = {spec.destination for spec in specs if invocation.follows and (forced or spec.forced)}
    return frozenset(name for name in names if (TAG_PREFIX + name in refs or name in possible)
                     and BRANCH_PREFIX + name not in refs and name not in (*tracked, *invocation.branches))


def qualified(spec: Refspec, tags: frozenset[str], targets: frozenset[str] = frozenset()) -> Refspec:
    """A short destination is a branch, or a tag when the source is only a tag or the destination
    itself names one."""
    destination = spec.destination
    if spec.matching or destination.startswith('refs/'):
        return spec
    tag = spec.source.startswith(TAG_PREFIX) or (destination if spec.deletion else spec.source) in tags
    tag = tag or destination in targets
    return replace(spec, destination=(TAG_PREFIX if tag else BRANCH_PREFIX) + destination)


def push_plan(parsed: ParsedOptions, invocation: Invocation, context: Context) -> PushPlan | None:
    """The target remote and every destination, or None when any cannot be resolved."""
    state = read_push_state(invocation, context)
    remote = None if state is None else push_remote(parsed, state)
    if state is None or remote is None:
        return None
    specs = requested_refspecs(parsed, state)
    tags = None if specs is None else tag_only_sources(specs, invocation, context)
    forced = any(parsed.last(key) not in (None, False) for key in ('force', 'force-with-lease'))
    targets = None if specs is None else tag_destinations(specs, forced, invocation, context)
    if specs is None or tags is None or targets is None:
        return None
    bulk = config_true(setting(state, 'push.followtags')) or config_true(setting(state, f'remote.{remote}.mirror'))
    return PushPlan(remote, tuple(qualified(spec, tags, targets) for spec in specs), bulk, configured_programs(parsed, state))


# ── Restack recovery journals ──────────────────────────────────────────

JOURNAL_DIRECTORY = 'orchestrail-restack'
JOURNAL_FILE = re.compile(r'[0-9a-f]{64}\.json')
MAX_JOURNAL_BYTES = MAX_MESSAGE_FILE_BYTES
JOURNAL_SHA = re.compile(r'[0-9a-f]{40}|[0-9a-f]{64}')
ABSENT = 'absent'
JOURNAL_MISSING = 'journal-missing'
JOURNAL_UNREADABLE = 'journal-unreadable'
INVALID_JSON = 'journal-invalid-json'
INVALID_SCHEMA = 'journal-invalid-schema'
INVALID_BRANCH = re.compile(r'(^|/)\.|\.lock(/|$)|\.\.|[\x00-\x20\x7f~^:?*\[\\]|^[-/]|/$|//|\.$|@\{')


@dataclass(frozen=True)
class JournalBranch:
    """One stacked branch as /restack recorded it."""
    original_base_commit: str
    original_tip: str
    replayed_tip: str | None
    expected_remote_tip: str | None


@dataclass(frozen=True)
class Journal:
    """A recovery journal that passed the schema and file-name checks."""
    repository: str
    task_path: str
    target: str
    publication_authorized: bool
    order: tuple[str, ...]
    branches: Mapping[str, JournalBranch]


@dataclass(frozen=True)
class JournalScan:
    """Every journal of a common directory, or the check that made the set unusable."""
    journals: tuple[Journal, ...]
    failure: str | None = None


JournalCheck = tuple[str, Callable[[Journal], bool]]


class JournalError(Exception):
    """A journal file that cannot count as evidence; the message names the failed check."""


def valid_branch_name(name: object) -> bool:
    """A branch name git accepts (check-ref-format --branch rules), never an option or HEAD."""
    return isinstance(name, str) and name not in ('', '@', 'HEAD') and INVALID_BRANCH.search(name) is None


def field_value(document: object, key: str) -> object:
    if not isinstance(document, dict) or key not in document:
        raise JournalError(INVALID_SCHEMA)
    return document[key]


def sha_value(document: object, key: str, allowed: tuple[str | None, ...] = ()) -> str | None:
    """A required SHA field; a value listed in allowed (null, "absent") is kept as it is."""
    value = field_value(document, key)
    if value is None and None in allowed:
        return None
    if isinstance(value, str) and (value in allowed or JOURNAL_SHA.fullmatch(value)):
        return value
    raise JournalError(INVALID_SCHEMA)


def required_sha(document: object, key: str) -> str:
    value = sha_value(document, key)
    if value is None:
        raise JournalError(INVALID_SCHEMA)
    return value


def path_value(document: object, key: str) -> str:
    value = field_value(document, key)
    if not isinstance(value, str) or not value.startswith('/'):
        raise JournalError(INVALID_SCHEMA)
    return value


def journal_branch(document: object) -> JournalBranch:
    return JournalBranch(required_sha(document, 'original_base_commit'), required_sha(document, 'original_tip'),
                         sha_value(document, 'replayed_tip', (None,)),
                         sha_value(document, 'expected_remote_tip', (None, ABSENT)))


def journal_order(document: object) -> tuple[str, ...]:
    value = field_value(document, 'order')
    names = [name for name in value if valid_branch_name(name)] if isinstance(value, list) else []
    if not isinstance(value, list) or len(names) != len(value) or len(set(names)) != len(names):
        raise JournalError(INVALID_SCHEMA)
    return tuple(str(name) for name in names)


def journal_branches(document: object, order: Sequence[str]) -> dict[str, JournalBranch]:
    value = field_value(document, 'branches')
    if not isinstance(value, dict) or not all(valid_branch_name(name) for name in value):
        raise JournalError(INVALID_SCHEMA)
    branches = {str(name): journal_branch(entry) for name, entry in value.items()}
    if any(name not in branches for name in order):
        raise JournalError(INVALID_SCHEMA)
    return branches


def journal_record(document: object) -> Journal:
    """The minimum schema: version 1, absolute paths, target, flag, order and branch records."""
    version = field_value(document, 'schema_version')
    target = field_value(document, 'target')
    publication = field_value(document, 'publication_authorized')
    if type(version) is not int or version != 1 or not isinstance(publication, bool):
        raise JournalError(INVALID_SCHEMA)
    if not valid_branch_name(field_value(target, 'branch')):
        raise JournalError(INVALID_SCHEMA)
    order = journal_order(document)
    return Journal(path_value(document, 'repository_common_dir'), path_value(document, 'task_path'),
                   required_sha(target, 'sha'), publication, order, journal_branches(document, order))


def reject_constant(name: str) -> object:
    raise ValueError('not a JSON number: ' + name)


def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    if len({key for key, _ in pairs}) != len(pairs):
        raise ValueError('duplicate key')
    return dict(pairs)


def read_journal_bytes(path: str) -> bytes | None:
    """A regular file, not a symbolic link, of at most MAX_JOURNAL_BYTES; opening never blocks."""
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    except OSError:
        return None
    if not stat.S_ISREG(os.fstat(descriptor).st_mode):
        os.close(descriptor)
        return None
    with os.fdopen(descriptor, 'rb') as stream:
        data = stream.read(MAX_JOURNAL_BYTES + 1)
    return data if len(data) <= MAX_JOURNAL_BYTES else None


def load_journal(directory: str, name: str) -> Journal:
    """One journal file: bounded read, strict UTF-8 JSON without duplicate keys, the schema,
    and a file name that is the SHA-256 of its task path."""
    data = read_journal_bytes(os.path.join(directory, name))
    if data is None:
        raise JournalError(JOURNAL_UNREADABLE)
    try:
        document = json.loads(data.decode('utf-8'), object_pairs_hook=unique_object, parse_constant=reject_constant)
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise JournalError(INVALID_JSON) from None
    journal = journal_record(document)
    digest = hashlib.sha256(journal.task_path.encode('utf-8', 'surrogatepass')).hexdigest()
    if name != digest + '.json':
        raise JournalError('journal-name')
    return journal


def journal_names(directory: str) -> list[str] | None:
    """Journal file names in sorted order, [] without the directory, None when unreadable."""
    try:
        if not stat.S_ISDIR(os.lstat(directory).st_mode):
            return None
        return sorted(name for name in os.listdir(directory) if JOURNAL_FILE.fullmatch(name))
    except FileNotFoundError:
        return []
    except OSError:
        return None


def command_worktree(invocation: Invocation) -> str:
    return os.path.realpath(invocation.repository or invocation.directory)


def record_scope(directory: str, invocation: Invocation) -> str:
    """The subdirectory with the records of the worktree the command runs in."""
    path = command_worktree(invocation).encode('utf-8', 'surrogateescape')
    return os.path.join(directory, hashlib.sha256(path).hexdigest())


def scan_journals(common_dir: str, invocation: Invocation) -> JournalScan:
    """Every shared journal and every journal of the command's worktree as one set; any unusable
    journal file makes the set unusable. Journals of other worktrees are not read."""
    shared = os.path.join(common_dir, JOURNAL_DIRECTORY)
    journals: list[Journal] = []
    for directory in (shared, record_scope(shared, invocation)):
        names = journal_names(directory)
        if names is None:
            return JournalScan((), JOURNAL_UNREADABLE)
        try:
            journals.extend(load_journal(directory, name) for name in names)
        except JournalError as error:
            return JournalScan((), str(error))
    return JournalScan(tuple(journals), None if journals else JOURNAL_MISSING)


def first_failure(journal: Journal, checks: Sequence[JournalCheck]) -> int:
    for index, (_, holds) in enumerate(checks):
        if not holds(journal):
            return index
    return len(checks)


def matching_failure(scan: JournalScan, checks: Sequence[JournalCheck]) -> str | None:
    """None when exactly one journal passes every check; otherwise the ambiguity, or the check
    failed by the journal that got furthest."""
    if scan.failure is not None:
        return scan.failure
    reached = [first_failure(journal, checks) for journal in scan.journals]
    matches = reached.count(len(checks))
    if matches == 1:
        return None
    return 'journal-ambiguous' if matches else checks[max(reached)][0]


def branch_tip(name: str, invocation: Invocation, context: Context) -> str | None:
    """The commit refs/heads/<name> holds, None when it is missing, symbolic or unreadable.
    Callers check state_changed(invocation) first."""
    if not valid_branch_name(name):
        return None
    ref = BRANCH_PREFIX + name
    result = read_git(['for-each-ref', '--format=%(refname)%00%(objectname)%00%(symref)', ref],
                      invocation.directory, context.environ)
    for line in result.stdout.split('\n') if result.returncode == 0 else []:
        fields = line.split('\x00')
        if len(fields) == 3 and fields[0] == ref and not fields[2]:
            return fields[1]
    return None


def object_name(revision: str, invocation: Invocation, context: Context) -> str | None:
    result = read_git(['rev-parse', '--verify', '--quiet', revision], invocation.directory, context.environ)
    name = result.stdout.strip()
    return name if result.returncode == 0 and name else None


def common_directory(invocation: Invocation) -> str:
    return os.path.realpath(invocation.common_dir or invocation.directory)


# ── Lease verification ─────────────────────────────────────────────────

@dataclass(frozen=True)
class LeaseRequest:
    """What a lease verifier checks: the target remote, every destination ref with its
    explicit expected value ('' for a ref recorded as absent), whether force is also set,
    and the source each destination is pushed from, as the refspec names it."""
    remote: str
    destinations: tuple[str, ...]
    leases: tuple[tuple[str, str], ...]
    forced: bool
    sources: tuple[str, ...] = ()


@dataclass(frozen=True)
class LeaseVerdict:
    """Whether the leased push is proven safe, and otherwise the check that failed."""
    verified: bool
    failure: str | None = None


LeaseVerifier = Callable[[LeaseRequest, Invocation, Context], LeaseVerdict]


def no_journal_verifier(request: LeaseRequest, invocation: Invocation, context: Context) -> LeaseVerdict:
    """The result without a restack journal: nothing proves a lease safe."""
    return LeaseVerdict(False, JOURNAL_MISSING)


@dataclass(frozen=True)
class LeaseTarget:
    """One leased destination as the journal checks read it: the branch, its explicit lease,
    the local tip, and the object pushed when the source names that branch itself."""
    destination: str
    branch: str
    lease: str | None
    tip: str | None
    pushed: str | None


def lease_targets(request: LeaseRequest, invocation: Invocation, context: Context) -> list[LeaseTarget] | None:
    if len(request.sources) != len(request.destinations):
        return None
    leases = dict(request.leases)
    targets: list[LeaseTarget] = []
    for destination, source in zip(request.destinations, request.sources):
        branch = destination[len(BRANCH_PREFIX):] if destination.startswith(BRANCH_PREFIX) else ''
        named = valid_branch_name(branch) and source in (branch, destination)
        pushed = object_name(source, invocation, context) if named else None
        tip = branch_tip(branch, invocation, context)
        targets.append(LeaseTarget(destination, branch, leases.get(destination), tip, pushed))
    return targets


def lease_matches(lease: str | None, expected: str | None) -> bool:
    """The explicit lease equals the captured remote tip; an empty lease means recorded absent."""
    return expected is not None and lease == ('' if expected == ABSENT else expected)


def every_target(targets: Sequence[LeaseTarget],
                 holds: Callable[[LeaseTarget, JournalBranch], bool]) -> Callable[[Journal], bool]:
    """A journal check that holds when it holds for the branch record of every destination."""
    return lambda journal: all(holds(target, journal.branches[target.branch]) for target in targets)


def lease_checks(request: LeaseRequest, invocation: Invocation, context: Context) -> list[JournalCheck] | str:
    """The publication checks, each over every destination, in the order they are reported."""
    patterns = protected_branches(request.remote, invocation, context)
    targets = lease_targets(request, invocation, context)
    if patterns is None:
        return 'protected-set'
    if targets is None:
        return 'source'
    common = common_directory(invocation)
    return [('repository', lambda journal: journal.repository == common),
            ('branch-in-order', lambda journal: all(target.branch in journal.order for target in targets)),
            ('branch-protected', lambda journal: not any(is_protected(target.destination, patterns)
                                                         for target in targets)),
            ('publication-authorized', lambda journal: journal.publication_authorized),
            ('branch-not-replayed', every_target(targets, lambda target, entry: entry.replayed_tip is not None)),
            ('branch-tip', every_target(targets, lambda target, entry: target.tip == entry.replayed_tip)),
            ('source', every_target(targets, lambda target, entry: target.pushed == entry.replayed_tip)),
            ('lease', every_target(targets, lambda target, entry: lease_matches(target.lease,
                                                                                entry.expected_remote_tip))),
            ('forced', lambda journal: not request.forced)]


def journal_lease_verifier(request: LeaseRequest, invocation: Invocation, context: Context) -> LeaseVerdict:
    """A lease is proven safe when exactly one restack journal passes every publication check."""
    scan = scan_journals(common_directory(invocation), invocation)
    if scan.failure == JOURNAL_MISSING:
        return no_journal_verifier(request, invocation, context)
    checks = lease_checks(request, invocation, context)
    failure = checks if isinstance(checks, str) else matching_failure(scan, checks)
    return LeaseVerdict(failure is None, failure)


# The lease rule calls this name at decision time, so a replacement verifier keeps the interface.
LEASE_VERIFIER: LeaseVerifier = journal_lease_verifier


def explicit_leases(values: Sequence[OptionValue]) -> tuple[tuple[str, str], ...] | None:
    """Every --force-with-lease as (ref, full sha or ''), or None when any is not explicit."""
    leases: list[tuple[str, str]] = []
    for value in values:
        if not isinstance(value, str):
            return None
        ref, colon, expected = value.partition(':')
        if not ref or not colon or (expected and not LEASE_SHA.fullmatch(expected)):
            return None
        leases.append((ref, expected))
    return tuple(leases)


def lease_for(destination: str, leases: Sequence[tuple[str, str]]) -> str | None:
    """The expected value of the one lease whose ref names the destination; None when no lease
    or several do, because git applies the first and a later one must not hide it."""
    found = [expected for ref, expected in leases
             if destination in (ref, 'refs/' + ref, TAG_PREFIX + ref, BRANCH_PREFIX + ref)]
    return found[0] if len(found) == 1 else None


# ── Push rules ─────────────────────────────────────────────────────────

@dataclass(frozen=True)
class PushView:
    """One reading of a push with its resolved plan and the target's protected set."""
    parsed: ParsedOptions
    plan: PushPlan
    protected: tuple[str, ...]
    invocation: Invocation
    context: Context

    @property
    def forced(self: PushView) -> bool:
        return self.parsed.last('force') is True or any(spec.forced for spec in self.plan.refspecs)


def lease_request(view: PushView) -> LeaseRequest | None:
    """The request for a lease covering every destination explicitly, else None."""
    leases = explicit_leases(view.parsed.every('force-with-lease'))
    destinations = tuple(spec.destination for spec in view.plan.refspecs)
    if leases is None or not destinations or '' in destinations:
        return None
    expected = [lease_for(destination, leases) for destination in destinations]
    known = [value for value in expected if value is not None]
    if len(known) != len(expected):
        return None
    sources = tuple(spec.source for spec in view.plan.refspecs)
    return LeaseRequest(view.plan.remote, destinations, tuple(zip(destinations, known)), view.forced, sources)


def check_push_bulk(view: PushView) -> Decision | None:
    """R14: bulk options or configuration, a matching push, or a tag destination."""
    flags = any(view.parsed.last(key) is True for key in BULK_PUSH_OPTIONS)
    refs = any(spec.matching or spec.destination.startswith(TAG_PREFIX) for spec in view.plan.refspecs)
    return asking('push-bulk-or-tags', 'R14') if flags or refs or view.plan.bulk else None


def check_push_delete(view: PushView) -> Decision | None:
    """R15: --delete, an empty source, or --prune, which deletes remote refs."""
    flags = any(view.parsed.last(key) is True for key in ('delete', 'prune'))
    deletes = any(spec.deletion for spec in view.plan.refspecs)
    if deletes and view.parsed.last('prune') is not True and own_destinations(view):
        return None
    return asking('push-delete', 'R15') if (flags or deletes) and not finalization_push(view) else None


def check_push_protected(view: PushView) -> Decision | None:
    """R16: any destination is a protected branch."""
    if any(is_protected(spec.destination, view.protected) for spec in view.plan.refspecs):
        return asking('push-protected-target', 'R16')
    return None


def check_push_force(view: PushView) -> Decision | None:
    """R17: --force, a '+' refspec, or --force-if-includes without any lease."""
    if own_destinations(view):
        return None
    includes = view.parsed.last('force-if-includes') is True and not view.parsed.every('force-with-lease')
    return asking('push-force', 'R17') if view.forced or includes else None


def check_push_lease(view: PushView) -> Decision | None:
    """R18: a lease is accepted only when explicit for every destination and verified."""
    if not view.parsed.every('force-with-lease') or own_destinations(view):
        return None
    request = lease_request(view)
    if request is None:
        return asking(LEASE_UNVERIFIED, 'R18', 'explicit-lease')
    if finalization_push(view):
        return None
    verdict = LEASE_VERIFIER(request, view.invocation, view.context)
    return None if verdict.verified else asking(LEASE_UNVERIFIED, 'R18', verdict.failure)


def check_push_platform(view: PushView) -> Decision | None:
    """R32: in a project with a production scope, the remote is itself a production target."""
    scope = production_scope(view.invocation.directory, view.context.environ)
    if scope is None or not production_remote(view.plan.remote, scope, view.invocation, view.context):
        return None
    return asking(PRODUCTION_TARGET, 'R32')


PUSH_ASKS: tuple[Callable[[PushView], Decision | None], ...] = (
    check_push_bulk, check_push_delete, check_push_protected, check_push_force, check_push_lease, check_push_platform)


def push_options(invocation: Invocation) -> list[ParsedOptions] | None:
    return option_variants(invocation.argv, PUSH_OPTIONS)


def runs_program(parsed: ParsedOptions) -> bool:
    """A receive-pack program, or a submodule push the rules cannot follow."""
    if any(parsed.last(key) not in (None, False) for key in PROGRAM_PUSH_OPTIONS):
        return True
    return parsed.last('recurse-submodules') not in SAFE_SUBMODULE_MODES


def check_push_options(invocation: Invocation, context: Context) -> Decision | None:
    """Options git would reject, too many readings, or options that run other programs."""
    variants = push_options(invocation)
    if variants is None or any(parsed.error or runs_program(parsed) for parsed in variants):
        return denial('unsupported-form')
    return None


def push_decision(parsed: ParsedOptions, invocation: Invocation, context: Context) -> Decision:
    """R11 to R19 for one reading of the options; matching rows apply in matrix order."""
    if parsed.last('dry-run') is True:
        return dry_run_decision(parsed, invocation, context)
    if state_changed(invocation):
        return denial(PUSH_TARGET_UNKNOWN, 'R12')
    plan = push_plan(parsed, invocation, context)
    if plan is None:
        return denial(PUSH_TARGET_UNKNOWN, 'R12')
    if plan.programs:
        return replace(denial('unsupported-form'), summary=push_summary(plan))
    protected = protected_branches(plan.remote, invocation, context)
    if protected is None:
        return replace(denial('default-branch-unknown', 'R13'), summary=push_summary(plan))
    view = PushView(parsed, plan, protected, invocation, context)
    asks = [ask for ask in (check(view) for check in PUSH_ASKS) if ask is not None]
    result = named_check(combine([ALLOW, *asks]), asks)
    return result if result.decision == 'allow' else replace(result, summary=push_summary(plan))


def dry_run_decision(parsed: ParsedOptions, invocation: Invocation, context: Context) -> Decision:
    """A dry run updates nothing but still runs a configured receive-pack or submodule push.
    After an earlier write in the same command the configuration cannot be read, and the
    dry run stays allowed."""
    if state_changed(invocation):
        return ALLOW
    state = read_push_state(invocation, context)
    if state is None or configured_programs(parsed, state):
        return denial('unsupported-form')
    return ALLOW


def named_check(result: Decision, asks: Sequence[Decision]) -> Decision:
    """With an unverified lease, an R16 ask names `branch-protected`, which fails for a protected
    destination whichever journal check fails first; an R17 ask names `forced` when the
    lease fails on that ground alone."""
    lease = next((ask for ask in asks if ask.rule_id == 'R18'), None)
    if lease is None:
        return result
    if result.rule_id == 'R16':
        return replace(result, failure='branch-protected')
    return replace(result, failure='forced') if result.rule_id == 'R17' and lease.failure == 'forced' else result


def push_summary(plan: PushPlan) -> str:
    """The destinations and the configured remote; a destination that could carry URL user
    info or a separator is counted instead of named."""
    destinations = list(dict.fromkeys(spec.destination for spec in plan.refspecs if spec.destination))
    if not destinations:
        return f'git push of matching refs on {plan.remote}'
    if all(SAFE_REF.fullmatch(name) for name in destinations):
        return f'git push to {", ".join(destinations)} on {plan.remote}'
    return f'git push to {len(destinations)} refs on {plan.remote}'


def check_push(invocation: Invocation, context: Context) -> Decision | None:
    """Every reading of the options is decided; the most severe reading wins."""
    variants = usable(push_options(invocation))
    return combine(push_decision(parsed, invocation, context) for parsed in variants) if variants else None


# ── Destructive, ref-rewrite and merge operations ──────────────────────

UNSUPPORTED = 'unsupported-form'
BRANCH_DELETE = 'branch-delete'
REWRITE = 'protected-ref-rewrite'
INTO_PROTECTED = 'merge-into-protected'
PR_MERGE = 'pr-merge'
REMOTE_PREFIX = 'refs/remotes/'
RESET_MODES = ('mixed', 'soft', 'hard', 'merge', 'keep')
REBASE_ACTIONS = ('continue', 'skip', 'abort', 'quit', 'edit-todo', 'show-current-patch')
REBASE_STATE_DIRECTORIES = ('rebase-merge', 'rebase-apply')
MAX_HEAD_NAME_BYTES = 4096


def flags(*names: str) -> tuple[OptionSpec, ...]:
    """Negatable long flags; a one-letter name is a short-only flag."""
    return tuple(OptionSpec(None, name) if len(name) == 1 else OptionSpec(name) for name in names)


def fixed(*names: str) -> tuple[OptionSpec, ...]:
    """Long flags git declares without a --no- form."""
    return tuple(OptionSpec(name, negatable=False) for name in names)


RESET_OPTIONS = (
    OptionSpec('quiet', 'q'), *flags('refresh', 'pathspec-file-nul'), *fixed(*RESET_MODES),
    OptionSpec('recurse-submodules', None, 'optional'), OptionSpec('patch', 'p'),
    OptionSpec('unified', 'U', 'required', negatable=False),
    OptionSpec('inter-hunk-context', None, 'required', negatable=False), OptionSpec('intent-to-add', 'N'),
    OptionSpec('pathspec-from-file', None, 'required'))
CLEAN_OPTIONS = (
    OptionSpec('quiet', 'q'), OptionSpec('dry-run', 'n'), OptionSpec('force', 'f'), OptionSpec('interactive', 'i'),
    *flags('d', 'x', 'X'), OptionSpec('exclude', 'e', 'required', repeatable=True, negatable=False))
BRANCH_OPTIONS = (
    OptionSpec('verbose', 'v'), OptionSpec('quiet', 'q'), OptionSpec('track', 't', 'optional'),
    OptionSpec('set-upstream-to', 'u', 'required'), *flags('unset-upstream', 'omit-empty', 'show-current'),
    OptionSpec('color', None, 'optional'), OptionSpec('remotes', 'r', negatable=False),
    *(OptionSpec(name, None, 'last', negatable=False)
      for name in ('contains', 'no-contains', 'with', 'without', 'merged', 'no-merged')),
    OptionSpec('abbrev', None, 'optional'), OptionSpec('all', 'a', negatable=False), OptionSpec('delete', 'd'),
    OptionSpec('move', 'm'), OptionSpec('copy', 'c'), OptionSpec('list', 'l'), *flags('D', 'M', 'C'),
    *flags('create-reflog', 'edit-description', 'recurse-submodules', 'set-upstream'), OptionSpec('force', 'f'),
    OptionSpec('column', None, 'optional'), OptionSpec('sort', None, 'required'),
    OptionSpec('points-at', None, 'required'), OptionSpec('ignore-case', 'i'),
    OptionSpec('format', None, 'required'))
UPDATE_REF_OPTIONS = (
    OptionSpec(None, 'm', 'required'), *flags('d', 'z', 'stdin', 'create-reflog'), *fixed('no-deref', 'deref'),
    OptionSpec('batch-updates', '0'))
BRANCH_SWITCH_OPTIONS = (
    *flags('guess', 'progress', 'overwrite-ignore', 'ignore-other-worktrees'), OptionSpec('quiet', 'q'),
    OptionSpec('recurse-submodules', None, 'optional'), OptionSpec('merge', 'm'),
    OptionSpec('conflict', None, 'required'), OptionSpec('detach', 'd'), OptionSpec('track', 't', 'optional'),
    OptionSpec('force', 'f'), OptionSpec('orphan', None, 'required'))
CHECKOUT_OPTIONS = (
    *BRANCH_SWITCH_OPTIONS, OptionSpec(None, 'b', 'required'), OptionSpec(None, 'B', 'required'),
    *flags('l', 'overlay', 'ignore-skip-worktree-bits', 'pathspec-file-nul'),
    OptionSpec('ours', '2', negatable=False), OptionSpec('theirs', '3', negatable=False), OptionSpec('patch', 'p'),
    OptionSpec('unified', 'U', 'required', negatable=False),
    OptionSpec('inter-hunk-context', None, 'required', negatable=False),
    OptionSpec('pathspec-from-file', None, 'required'))
SWITCH_OPTIONS = (
    *BRANCH_SWITCH_OPTIONS, OptionSpec('create', 'c', 'required'), OptionSpec('force-create', 'C', 'required'),
    *flags('discard-changes'))
REBASE_OPTIONS = (
    OptionSpec('onto', None, 'required'), *fixed('no-verify', 'verify', 'stat', 'no-ff', 'ff', *REBASE_ACTIONS),
    OptionSpec('quiet', 'q'), OptionSpec('verbose', 'v'), OptionSpec('no-stat', 'n', negatable=False),
    *flags('keep-base', 'signoff', 'committer-date-is-author-date', 'reset-author-date', 'ignore-date',
           'ignore-whitespace', 'rerere-autoupdate', 'autosquash', 'update-refs', 'autostash', 'fork-point',
           'root', 'reschedule-failed-exec', 'reapply-cherry-picks', 'allow-empty-message'),
    OptionSpec(None, 'C', 'required', negatable=False), OptionSpec('whitespace', None, 'required'),
    OptionSpec('force-rebase', 'f'), *fixed('apply'), OptionSpec('merge', 'm', negatable=False),
    OptionSpec('interactive', 'i', negatable=False), OptionSpec('empty', None, 'required', negatable=False),
    OptionSpec('gpg-sign', 'S', 'optional'), OptionSpec('exec', 'x', 'required'),
    OptionSpec('rebase-merges', 'r', 'optional'), OptionSpec('strategy', 's', 'required'),
    OptionSpec('strategy-option', 'X', 'required'), OptionSpec('preserve-merges', 'p'),
    OptionSpec('keep-empty', 'k'))
MERGE_TAIL_OPTIONS = (
    *flags('n', 'stat', 'summary', 'compact-summary', 'squash', 'commit', 'ff', 'rerere-autoupdate',
           'verify-signatures', 'autostash', 'allow-unrelated-histories', 'progress', 'signoff'),
    OptionSpec('log', None, 'optional'), OptionSpec('cleanup', None, 'required'), *fixed('ff-only'),
    OptionSpec('strategy', 's', 'required'), OptionSpec('strategy-option', 'X', 'required'),
    OptionSpec('gpg-sign', 'S', 'optional'), OptionSpec('verbose', 'v'), OptionSpec('quiet', 'q'))
MERGE_OPTIONS = (
    *MERGE_TAIL_OPTIONS, OptionSpec('edit', 'e'), OptionSpec('message', 'm', 'required', repeatable=True),
    OptionSpec('file', 'F', 'required', negatable=False), OptionSpec('into-name', None, 'required'),
    *flags('abort', 'quit', 'continue', 'overwrite-ignore'), *fixed('no-verify', 'verify'))
PULL_OPTIONS = (
    *(spec for spec in MERGE_TAIL_OPTIONS if spec.long != 'signoff'), *flags('edit', 'verify', 'all', 'dry-run'),
    OptionSpec('recurse-submodules', None, 'optional'), OptionSpec('rebase', 'r', 'optional'),
    OptionSpec('signoff', None, 'optional'), OptionSpec('append', 'a'),
    OptionSpec('upload-pack', None, 'required'), OptionSpec('force', 'f'), OptionSpec('tags', 't'),
    OptionSpec('prune', 'p'), OptionSpec('jobs', 'j', 'optional'), OptionSpec('keep', 'k'),
    *(OptionSpec(name, None, 'required') for name in ('depth', 'shallow-since', 'shallow-exclude', 'deepen',
                                                      'negotiation-tip')),
    *fixed('unshallow'), *flags('update-shallow', 'show-forced-updates', 'set-upstream'),
    OptionSpec('refmap', None, 'required', negatable=False), OptionSpec('server-option', 'o', 'required'),
    OptionSpec('ipv4', '4'), OptionSpec('ipv6', '6'))

ReadingDecider = Callable[[ParsedOptions, Invocation, Context], Decision | None]


def reading_rule(specs: tuple[OptionSpec, ...], decide: ReadingDecider) -> Rule:
    """A rule that rejects options git would refuse and decides every reading of the rest."""
    def check(invocation: Invocation, context: Context) -> Decision | None:
        variants = option_variants(invocation.argv, specs)
        if variants is None or any(parsed.error for parsed in variants):
            return denial(UNSUPPORTED)
        found = [result for result in (decide(parsed, invocation, context) for parsed in variants)
                 if result is not None]
        return combine(found) if found else None
    return check


def current_branch(invocation: Invocation, context: Context) -> str | None:
    """The full ref HEAD names, '' when HEAD is detached, None when it cannot be read.
    Callers check state_changed(invocation) first."""
    if invocation.head is not None:
        return None if invocation.head in (UNKNOWN_HEAD, MERGED_BASE) else invocation.head
    result = read_git(['symbolic-ref', '-q', 'HEAD'], invocation.directory, context.environ)
    if result.returncode == 1:
        return ''
    target = result.stdout.strip()
    return target if result.returncode == 0 and target else None


def local_protection(invocation: Invocation, context: Context, rule: str) -> tuple[str, ...] | Decision:
    """The local protected set, or the denial when it cannot be read."""
    if state_changed(invocation):
        return denial(UNSUPPORTED, rule)
    patterns = local_protected_branches(invocation, context)
    return denial('default-branch-unknown', rule) if patterns is None else patterns


def protected_head(invocation: Invocation, context: Context, rule: str) -> Decision | None:
    """R27/R28: ask when the current branch is protected; a detached HEAD is no branch."""
    if state_changed(invocation):
        return denial(UNSUPPORTED, rule)
    if invocation.head == MERGED_BASE and development_default(invocation, context):
        return None
    branch = current_branch(invocation, context)
    if branch is None:
        return denial(UNSUPPORTED, rule)
    if not branch:
        return None
    patterns = local_protection(invocation, context, rule)
    if isinstance(patterns, Decision):
        return patterns
    return asking(INTO_PROTECTED, rule) if is_protected(branch, patterns) else None


def rewrite_decision(refs: Sequence[str], invocation: Invocation, context: Context) -> Decision | None:
    """R24: ask when any rewritten branch ref is protected."""
    if any('@{' in ref or ref == BRANCH_PREFIX + '@' for ref in refs):
        return denial(UNSUPPORTED, 'R24')
    if not any(ref.startswith(BRANCH_PREFIX) for ref in refs):
        return None
    patterns = local_protection(invocation, context, 'R24')
    if isinstance(patterns, Decision):
        return patterns
    if scoped(invocation, context):  # shared branches keep their history as well
        branches = [ref for ref in refs if ref.startswith(BRANCH_PREFIX)]
        return None if all(own_branch(ref, invocation, context) for ref in branches) else asking(REWRITE, 'R24')
    return asking(REWRITE, 'R24') if any(is_protected(ref, patterns) for ref in refs) else None


# ── Branch-deletion exception verification ─────────────────────────────

@dataclass(frozen=True)
class DeletionRequest:
    """What a deletion exception verifier checks: every deleted ref in command order, its
    expected old value when the command names one, and whether unmerged work may be dropped."""
    refs: tuple[str, ...]
    expected: tuple[str | None, ...]
    forced: bool


@dataclass(frozen=True)
class DeletionVerdict:
    """Whether the deletion is a proven exception, and otherwise the check that failed."""
    exception: bool
    failure: str | None = None


DeletionVerifier = Callable[[DeletionRequest, Invocation, Context], DeletionVerdict]


def no_exception_verifier(request: DeletionRequest, invocation: Invocation, context: Context) -> DeletionVerdict:
    """Compatibility verifier for callers that permit no deletion exception."""
    return DeletionVerdict(False, 'no branch-deletion exception is implemented')


def composite_attempt(common: Path, branch: str, invocation: Invocation) -> tuple[str, dict] | None:
    """Every shared journal and every journal of the command's worktree must be usable, including
    those without a matching child."""
    shared = common / 'orchestrail-composite'
    scope = Path(record_scope(str(shared), invocation))
    directories = [shared, scope] if os.path.lexists(scope) else [shared]
    if not common.is_absolute() or any(path.resolve(strict=True) != path for path in directories):
        raise ValueError('journal directory')
    # Load the deployed reader by absolute path, without importing from the event checkout.
    reader = Path(__file__).resolve().parents[1] / 'scripts/composite_run.py'
    if not reader.is_file() or reader.resolve() != reader:
        raise ValueError('journal reader')
    load_journal = runpy.run_path(str(reader))['load_journal']
    matches = []
    for path in (entry for directory in directories for entry in directory.iterdir()):
        if not re.fullmatch(r'[0-9a-f]{64}\.json', path.name):
            continue
        for unit in load_journal(path, common, worktree=Path(command_worktree(invocation)))['composites']:
            for child in unit['children']:
                for attempt in child['attempts']:
                    if attempt['branch'] == branch:
                        matches.append((unit['branch'], attempt))
    return matches[0] if len(matches) == 1 else None


def integrated_child(parent: str, attempt: dict, invocation: Invocation, context: Context) -> bool:
    """Match both the original merge and any later checked repair on the same first-parent path."""
    merge = attempt['merge']
    head = branch_tip(parent, invocation, context)
    if not head or merge['checks'] != 'pass':
        return False
    history = read_git(['--no-replace-objects', 'log', '--first-parent', '--no-show-signature',
                        '--no-notes', '--format=%H %T %P', head, '^' + merge['expected_target'], '--'],
                       invocation.directory, context.environ)
    if history.returncode or not history.stdout.startswith(head + ' '):
        return False
    checked = False
    for line in history.stdout.splitlines():
        fields = line.split()
        if len(fields) < 2:
            return False
        commit, tree, *parents = fields
        if commit == merge['checked_tip']:
            checked = tree == merge['checked_tree']
        if commit == merge['commit']:
            return checked and tree == merge['tree'] and parents == [merge['expected_target'], attempt['tip']]
    return False


def composite_deletion(request: DeletionRequest, invocation: Invocation, context: Context) -> DeletionVerdict:
    """Grant only an exact compare-and-delete of a direct, accepted temporary branch."""
    unsupported = DeletionVerdict(False, 'unsupported-deletion-form')
    if (invocation.program != 'git' or invocation.global_options or invocation.subcommand != 'update-ref'
            or len(invocation.argv) != 3 or invocation.argv[0] != '-d'):
        return unsupported
    _, ref, expected = invocation.argv
    branch = ref.removeprefix(BRANCH_PREFIX)
    if (branch == ref or not valid_branch_name(branch) or not JOURNAL_SHA.fullmatch(expected)
            or request != DeletionRequest((ref,), (expected,), False)):
        return unsupported
    if state_changed(invocation):
        return DeletionVerdict(False, 'state-changed')
    context = replace(context, environ=dict(context.environ, GIT_NO_REPLACE_OBJECTS='1',
                                            GIT_GRAFT_FILE=os.devnull, GIT_NO_LAZY_FETCH='1',
                                            GIT_ALLOW_PROTOCOL=''))
    if symbolic_target(ref, invocation, context) != ref:
        return unsupported
    try:
        if not invocation.common_dir:
            raise ValueError('missing common directory')
        match = composite_attempt(Path(invocation.common_dir), branch, invocation)
    except (ImportError, OSError, ValueError, TypeError, KeyError, RuntimeError, SyntaxError):
        return DeletionVerdict(False, 'composite-journal-unusable')
    if match is None:
        return DeletionVerdict(False, 'no-matching-attempt')
    parent, attempt = match
    if attempt['stage'] != 'accepted' or not attempt['merge']['commit']:
        return DeletionVerdict(False, 'not-accepted')
    if expected != attempt['tip'] or expected != branch_tip(branch, invocation, context):
        return DeletionVerdict(False, 'tip-mismatch')
    if not integrated_child(parent, attempt, invocation, context):
        return DeletionVerdict(False, 'not-integrated')
    patterns = local_protected_branches(invocation, context)
    worktrees = read_git(['worktree', 'list', '--porcelain', '-z'], invocation.directory, context.environ)
    if (not patterns or is_protected(ref, patterns) or worktrees.returncode
            or not worktrees.stdout.startswith('worktree ') or not worktrees.stdout.endswith('\0\0')
            or 'branch ' + ref in worktrees.stdout.split('\0')):
        return DeletionVerdict(False, 'protected-or-checked-out')
    return DeletionVerdict(True)


DELETION_VERIFIER: DeletionVerifier = composite_deletion


def excepted(request: DeletionRequest, invocation: Invocation, context: Context) -> bool:
    return DELETION_VERIFIER(request, invocation, context).exception


# ── Task-finalization exceptions: exact deletion actions only ───────────

FINALIZATION_RECEIPT_FIELDS = frozenset({
    'schema_version', 'kind', 'id', 'task_path', 'project_root', 'repository', 'common_dir',
    'journal_path', 'journal_revision', 'plan_digest', 'authorization', 'integration', 'candidates', 'recovery'})
# Version 2 also binds the home branch of a specification's worktree. It is valid only there.
CHECKOUT_RECEIPT_FIELDS = FINALIZATION_RECEIPT_FIELDS | {'checkout'}


def finalization_json(path: str) -> tuple[dict, bytes]:
    """Bounded strict JSON, with no symlink component, special file or duplicate key."""
    if not os.path.isabs(path) or os.path.realpath(path) != path:
        raise JournalError('finalization-path')
    raw = read_journal_bytes(path)
    if raw is None:
        raise JournalError('finalization-unreadable')
    document = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_object, parse_constant=reject_constant)
    if not isinstance(document, dict):
        raise JournalError('finalization-schema')
    return document, raw


def finalization_require(condition: object) -> None:
    if not condition:
        raise JournalError('finalization-unverified')


def finalization_sha(value: object) -> bool:
    return isinstance(value, str) and JOURNAL_SHA.fullmatch(value) is not None


def finalization_bytes(document: dict) -> bytes:
    return (json.dumps(document, sort_keys=True, indent=2) + '\n').encode()


def finalization_pack(record: dict, journal_path: str, repository: str, tips: list[str]) -> None:
    """Rehash the exact immutable pack already verified by the journal's isolated verifier."""
    expected_path = os.path.join(os.path.dirname(journal_path), 'recovery',
                                 hashlib.sha256(repository.encode()).hexdigest()[:24] + '.pack')
    finalization_require(record.get('repository') == repository and record.get('pack_path') == expected_path
                         and os.path.realpath(expected_path) == expected_path
                         and record.get('closure_verified') is True and record.get('tips') == tips
                         and isinstance(record.get('sha256'), str) and re.fullmatch(r'[0-9a-f]{64}', record['sha256'])
                         and isinstance(record.get('verification'), str) and record['verification']
                         and record.get('restore_command') == ['git', '-C', repository, 'index-pack', '--stdin', '--strict']
                         and record.get('restore_stdin') == expected_path)
    verified_at = datetime.fromisoformat(record['verified_at'].replace('Z', '+00:00'))
    finalization_require(verified_at.tzinfo is not None)
    descriptor = os.open(expected_path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, 'rb') as stream:
        finalization_require(stat.S_ISREG(os.fstat(stream.fileno()).st_mode))
        initial = stream.read(4)
        finalization_require(initial == b'PACK')
        digest = hashlib.sha256(initial)
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
        finalization_require(digest.hexdigest() == record['sha256'])


def finalization_git(arguments: Sequence[str], invocation: Invocation, context: Context) -> GitRead:
    """Use the existing bounded read layer with replacements and lazy fetch disabled."""
    environment = dict(context.environ, GIT_NO_REPLACE_OBJECTS='1', GIT_NO_LAZY_FETCH='1')
    return read_git(['--no-replace-objects', *arguments], invocation.directory, environment)


def finalization_ancestor(source: str, target: str, invocation: Invocation, context: Context) -> bool:
    return finalization_git(['merge-base', '--is-ancestor', source, target], invocation, context).returncode == 0


def finalization_transport(invocation: Invocation, context: Context) -> dict:
    """Read configured and Git-expanded origin destinations, never network data."""
    values: dict[str, list[str]] = {}
    for field, option in (('configured_fetch_urls', 'remote.origin.url'), ('configured_push_urls', 'remote.origin.pushurl')):
        result = finalization_git(['config', '--get-all', option], invocation, context)
        finalization_require(result.returncode in (0, 1))
        values[field] = result.stdout.splitlines()
        finalization_require(len(values[field]) <= 1)
    for field, options in (('effective_fetch_urls', ['--all']), ('effective_push_urls', ['--push', '--all'])):
        result = finalization_git(['remote', 'get-url', *options, 'origin'], invocation, context)
        finalization_require(result.returncode == 0 if values['configured_fetch_urls'] else result.returncode != 0)
        values[field] = result.stdout.splitlines() if values['configured_fetch_urls'] else []
    finalization_require(not values['configured_fetch_urls'] or
                         len(values['effective_fetch_urls']) == 1 and values['effective_fetch_urls'] == values['effective_push_urls'])
    for urls in values.values():
        finalization_require(all(url and not url.startswith('-') and re.match(r'^[A-Za-z][A-Za-z0-9+.-]*::', url) is None for url in urls))
    for key in ('remote.origin.uploadpack', 'remote.origin.receivepack', 'remote.origin.vcs', 'core.sshCommand'):
        result = finalization_git(['config', '--get', key], invocation, context)
        finalization_require(result.returncode == 1 or result.returncode == 0 and not result.stdout.strip())
    return {'name': 'origin', **values}


def finalization_pr(candidate: dict, integration: dict, invocation: Invocation, context: Context, repository: dict) -> bool:
    """A journal-bound authoritative merged PR must identify the exact original delivery."""
    receipt = candidate.get('pr_receipt')
    if not isinstance(receipt, dict):
        return False
    url = receipt.get('url')
    origin = finalization_git(['config', '--get', 'remote.origin.url'], invocation, context)
    identity = re.fullmatch(r'(?:https://github\.com/|git@github\.com:)([^/]+/[^/]+?)(?:\.git)?', origin.stdout.strip())
    canonical = identity[1] if identity else None
    if identity is None:
        binding = repository.get('hosting_identity')
        configured = origin.stdout.strip()
        alias = re.fullmatch(r'(?:[^@/:]+@)?([A-Za-z0-9][A-Za-z0-9.-]*):([^/]+/[^/]+?)(?:\.git)?', configured)
        if alias is None:
            parsed = urllib.parse.urlsplit(configured)
            if parsed.scheme == 'ssh' and parsed.hostname and not parsed.query and not parsed.fragment:
                alias = re.fullmatch(r'([A-Za-z0-9][A-Za-z0-9.-]*):([^/]+/[^/]+?)(?:\.git)?',
                                     parsed.hostname + ':' + parsed.path.lstrip('/'))
        if alias is None or not isinstance(binding, dict) or receipt.get('hosting_identity') != binding:
            return False
        canonical = alias[2]
        resolution = binding.get('resolution', {})
        metadata = resolution.get('repository_response', {})
        if not (binding.get('host') == 'github.com' and binding.get('configured_origin') == configured
                and binding.get('repository') == canonical and binding.get('remote_identity') == repository.get('remote_identity')
                and resolution.get('kind') == 'ssh-alias' and resolution.get('ssh_argv') == ['ssh', '-G', alias[1]]
                and type(resolution.get('ssh_exit_code')) is int and resolution['ssh_exit_code'] == 0
                and resolution.get('resolved_hostname') in {'github.com', 'ssh.github.com'}
                and resolution.get('repository_argv') == ['gh', 'repo', 'view', 'https://github.com/' + canonical, '--json', 'url,nameWithOwner']
                and type(resolution.get('repository_exit_code')) is int and resolution['repository_exit_code'] == 0
                and isinstance(metadata, dict) and isinstance(metadata.get('url'), str)
                and metadata['url'].casefold() == ('https://github.com/' + canonical).casefold()
                and isinstance(metadata.get('nameWithOwner'), str) and metadata['nameWithOwner'].casefold() == canonical.casefold()
                and isinstance(resolution.get('provenance'), str) and resolution['provenance']):
            return False
    if canonical is None or not isinstance(url, str):
        return False
    match = re.fullmatch(r'https://github\.com/([^/]+/[^/]+)/pull/[1-9][0-9]*', url)
    merged_at = datetime.fromisoformat(str(receipt.get('merged_at')).replace('Z', '+00:00'))
    return bool(origin.returncode == 0 and match and match[1].casefold() == canonical.casefold()
                and receipt.get('repository') == invocation.repository and receipt.get('state') == 'MERGED'
                and receipt.get('head_ref') == candidate['branch'] and receipt.get('head_sha') == candidate['original_tip']
                and receipt.get('base_ref') == integration['branch'] and merged_at.tzinfo is not None
                and isinstance(receipt.get('provenance'), str) and receipt['provenance']
                and finalization_sha(receipt.get('merge_commit'))
                and finalization_ancestor(receipt['merge_commit'], integration['tip'], invocation, context))


def linked_worktree(invocation: Invocation, context: Context) -> bool:
    """Whether the command runs in a linked worktree of its common directory, not in the main checkout."""
    result = finalization_git(['rev-parse', '--absolute-git-dir'], invocation, context)
    directory = os.path.dirname(os.path.realpath(result.stdout.strip()))
    return result.returncode == 0 and directory == os.path.join(common_directory(invocation), 'worktrees')


def names_directory(path: object, own: str) -> bool:
    """Whether a recorded path is a normalised absolute one and no other spelling of the command's directory."""
    if not isinstance(path, str) or not os.path.isabs(path) or os.path.normpath(path) != path or path.startswith('//'):
        return False
    try:
        return path == own or not os.path.samefile(path, own)
    except (FileNotFoundError, NotADirectoryError):
        return True  # the directory of another run may be gone


def finalization_names(path: str, name: str, invocation: Invocation) -> bool:
    """Whether a well-formed receipt names this repository. The journal of another one may be gone."""
    receipt, _ = finalization_json(path)
    version = receipt.get('schema_version')
    finalization_require(type(version) is int and version in (1, 2)
                         and set(receipt) == (CHECKOUT_RECEIPT_FIELDS if version == 2 else FINALIZATION_RECEIPT_FIELDS)
                         and receipt['kind'] == 'task-finalization' and receipt['id'] + '.json' == name
                         and names_directory(receipt['repository'], str(invocation.repository))
                         and names_directory(receipt['common_dir'], common_directory(invocation)))
    return receipt['repository'] == invocation.repository


def finalization_checkout(receipt: dict, invocation: Invocation, context: Context) -> dict:
    """The home branch that a version 2 receipt binds, after the checks of the place it is used in."""
    checkout, base = receipt['checkout'], receipt['integration']['branch']
    finalization_require(set(checkout) == {'branch', 'ref'} and valid_branch_name(checkout['branch'])
                         and checkout['ref'] == BRANCH_PREFIX + checkout['branch'] and checkout['branch'] != base
                         and checkout['branch'] not in [row['branch'] for row in receipt['candidates']])
    finalization_require(receipt['project_root'] == invocation.repository and linked_worktree(invocation, context)
                         and project_for(str(invocation.repository), context.roots) is not None)
    return checkout


def home_is_current(checkout: dict, integration: dict, invocation: Invocation, context: Context) -> bool:
    """The conditions of the home branch that a later command can change."""
    patterns = local_protected_branches(invocation, context)
    finalization_require(patterns is not None)
    return (not is_protected(checkout['ref'], (*patterns, integration['branch']))
            and finalization_ancestor(integration['tip'], 'refs/remotes/origin/' + integration['branch'],
                                      invocation, context))


def finalization_bound(path: str, name: str, kind: str, scoped: bool, invocation: Invocation, context: Context) -> bool:
    receipt, _ = finalization_json(path)
    version = 2 if scoped and 'checkout' in receipt else 1
    finalization_require(set(receipt) == (CHECKOUT_RECEIPT_FIELDS if version == 2 else FINALIZATION_RECEIPT_FIELDS)
                         and type(receipt['schema_version']) is int and receipt['schema_version'] == version
                         and receipt['kind'] == 'task-finalization' and receipt['id'] + '.json' == name
                         and receipt['repository'] == invocation.repository
                         and receipt['common_dir'] == common_directory(invocation))
    checkout = finalization_checkout(receipt, invocation, context) if version == 2 else None
    root, task = receipt['project_root'], receipt['task_path']
    finalization_require(isinstance(root, str) and isinstance(task, str) and os.path.isabs(root)
                         and os.path.realpath(root) == root and os.path.realpath(task) == task
                         and os.path.commonpath([root, task]) == root and task != root
                         and (checkout or root == invocation.project or root == os.path.dirname(invocation.repository or '')))
    identifier = hashlib.sha256((root + '\0' + os.path.relpath(task, root)).encode()).hexdigest()
    finalization_require(identifier == receipt['id'])
    journal_path = os.path.join(root, '.ai', 'context', 'finalization', identifier, 'journal.json')
    finalization_require(receipt['journal_path'] == journal_path)
    journal, raw = finalization_json(journal_path)
    authorization = {'invocation': 'phase-finalize', 'task_path': task, 'cleanup': True}
    finalization_require(type(journal.get('schema_version')) is int and journal['schema_version'] == 1
                         and journal.get('id') == identifier and journal.get('project_root') == root
                         and journal.get('task_original') == task and receipt['authorization'] == authorization
                         and journal.get('authorization') == authorization
                         and receipt['journal_revision'] == hashlib.sha256(raw).hexdigest())
    plan = {key: journal[key] for key in ('repositories', 'actions')}
    finalization_require(receipt['plan_digest'] == journal.get('plan_digest')
                         == hashlib.sha256(finalization_bytes(plan)).hexdigest()
                         and journal.get('outcomes', {}).get('recovery') == 'verified')
    repositories = [row for row in journal['repositories'] if row['path'] == invocation.repository]
    finalization_require(len(repositories) == 1)
    repository = repositories[0]
    finalization_require(repository['common_dir'] == receipt['common_dir'] and repository['integration'] == receipt['integration']
                         and repository['candidates'] == receipt['candidates'] and repository['candidates']
                         and repository.get('checkout') == checkout)
    transport = repository.get('remote_identity')
    transport_fields = {'name', 'configured_fetch_urls', 'configured_push_urls', 'effective_fetch_urls', 'effective_push_urls'}
    finalization_require(isinstance(transport, dict) and set(transport) == transport_fields and transport['name'] == 'origin')
    for field in transport_fields - {'name'}:
        finalization_require(isinstance(transport[field], list) and len(transport[field]) <= 1
                             and all(isinstance(url, str) and url and not url.startswith('-')
                                     and re.match(r'^[A-Za-z][A-Za-z0-9+.-]*::', url) is None for url in transport[field]))
    finalization_require(transport['effective_fetch_urls'] == transport['effective_push_urls']
                         and (bool(transport['configured_fetch_urls']) == bool(transport['effective_fetch_urls']))
                         and (not transport['configured_push_urls'] or transport['configured_fetch_urls']))
    integration = repository['integration']
    finalization_require(valid_branch_name(integration['branch']) and integration['ref'] == BRANCH_PREFIX + integration['branch']
                         and finalization_sha(integration['tip']))
    candidates = repository['candidates']
    finalization_require(len({row['branch'] for row in candidates}) == len(candidates))
    for candidate in candidates:
        branch, original = candidate['branch'], candidate['original_tip']
        finalization_require(valid_branch_name(branch) and branch != integration['branch']
                             and candidate['local_ref'] == BRANCH_PREFIX + branch and finalization_sha(original)
                             and candidate['expected_tip'] == original
                             and finalization_sha(candidate['base_commit'])
                             and isinstance(candidate['original_commits'], list) and candidate['original_commits']
                             and candidate['original_commits'][-1] == original
                             and all(finalization_sha(sha) for sha in candidate['original_commits']))
    recovery = [row for row in journal['recovery'] if row['repository'] == invocation.repository]
    finalization_require(len(recovery) == 1 and receipt['recovery'] == recovery[0])
    finalization_pack(recovery[0], journal_path, str(invocation.repository),
                      list(dict.fromkeys(row['original_tip'] for row in candidates)))
    finalization_require(recovery[0]['branch_recovery_commands'] == [row['recovery_command'] for row in candidates]
                         and all(row['recovery_command'] == ['git', '-C', invocation.repository, 'branch', row['branch'], row['original_tip']]
                                 for row in candidates))
    # Every loaded binding and recovery pack is validated above. A valid older
    # generation is a contextual nonmatch, not a malformed journal that vetoes
    # another task. Never suppress binding/schema/hash/recovery errors here.
    home = checkout or integration
    if (repository.get('remote_identity') != finalization_transport(invocation, context)
            or branch_tip(home['branch'], invocation, context) != integration['tip']
            or current_branch(invocation, context) != home['ref']
            or checkout and not home_is_current(checkout, integration, invocation, context)):
        return False
    patterns = local_protected_branches(invocation, context)
    finalization_require(patterns is not None)
    worktrees = finalization_git(['worktree', 'list', '--porcelain'], invocation, context)
    dirty = finalization_git(['status', '--porcelain', '--untracked-files=no'], invocation, context)
    finalization_require(worktrees.returncode == 0 and dirty.returncode == 0)
    if dirty.stdout.strip():
        return False
    for candidate in candidates:
        branch, original = candidate['branch'], candidate['original_tip']
        if (is_protected(candidate['local_ref'], (*patterns, integration['branch']))
                or 'branch ' + candidate['local_ref'] in worktrees.stdout.splitlines()
                or branch_tip(branch, invocation, context) not in (None, original)
                or not all(finalization_ancestor(candidate['base_commit'], sha, invocation, context)
                           for sha in candidate['original_commits'])):
            return False
        ancestry = all(finalization_ancestor(sha, integration['tip'], invocation, context)
                       for sha in candidate['original_commits'])
        if not (ancestry or finalization_pr(candidate, integration, invocation, context, repository)):
            return False
    matching: list[dict] = []
    for candidate in candidates:
        branch, original = candidate['branch'], candidate['original_tip']
        if kind == 'local-delete':
            arguments = ['branch', '-d', branch]
            valid_tip = branch_tip(branch, invocation, context) == original
            leased = original
        else:
            remote_ref, tip = candidate['remote_ref'], candidate['expected_remote_tip']
            arguments = ['push', '--force-with-lease=' + str(remote_ref) + ':' + str(tip), 'origin', ':' + str(remote_ref)]
            valid_tip = candidate['remote'] == 'origin' and remote_ref == BRANCH_PREFIX + branch and finalization_sha(tip)
            leased = tip
            # The explicit full-SHA lease protects against a concurrently changed server tip;
            # this read-only hook never contacts a remote or substitutes tracking-ref evidence.
        if valid_tip and [invocation.subcommand, *invocation.argv] == arguments:
            # Only the candidate whose planned command is this invocation is verified further.
            if leased != original and not finalization_stack_merge(
                    leased, original, [row['original_tip'] for row in candidates if row is not candidate],
                    integration['tip'], invocation, context):
                continue
            expected = ['git', '-C', invocation.repository, *arguments]
            matching.extend(row for row in journal['actions'] if row.get('kind') == kind
                            and row.get('repository') == invocation.repository and row.get('branch') == branch
                            and row.get('expected_tip') == leased and row.get('command') == expected
                            and (kind != 'remote-delete' or row.get('remote_ref') == candidate['remote_ref']))
    return len(matching) == 1


def finalization_stack_merge(head: str, original: str, others: list[str], integration_tip: str,
                             invocation: Invocation, context: Context) -> bool:
    """Independently decide that a leased remote tip only merges recorded stack branches.

    The head must exist locally, reach the original tip through first parents of two-parent
    commits only, have every such merge bring in another candidate's original tip, contain no
    commit with other than two parents outside the recorded tips, and be integrated. Evidence
    is local read-only Git and the bound candidates, never a journal classification. The
    reads are 4 + N for N chain merges; any failed read or unmet condition is a refusal.

    The head is already a validated full SHA. Keeping --end-of-options is redundant,
    and verification fails closed if an older Git cannot parse that option.
    Each per-merge rev-list prints every commit brought in, with no output size limit.
    GIT_READ_SECONDS bounds elapsed time only. A timeout prevents the exception.
    """
    found = finalization_git(['rev-parse', '--verify', '--quiet', '--end-of-options', head + '^{commit}'],
                             invocation, context)
    if found.returncode != 0 or found.stdout.strip() != head:
        return False
    walk = finalization_git(['rev-list', '--first-parent', '--parents', original + '..' + head], invocation, context)
    path = [line.split() for line in walk.stdout.splitlines()]
    if (walk.returncode != 0 or not path or any(len(row) != 3 for row in path)
            or any(row[1] != below[0] for row, below in zip(path, path[1:])) or path[0][0] != head
            or path[-1][1] != original):
        return False
    for _, first, second in path:
        brought = finalization_git(['rev-list', second, '--not', first], invocation, context)
        if brought.returncode != 0 or not set(brought.stdout.split()) & set(others):
            return False
    unrecorded = finalization_git(['rev-list', '--topo-order', '--parents', head, '--not', original, *others],
                                  invocation, context)
    if unrecorded.returncode != 0 or any(len(row.split()) != 3 for row in unrecorded.stdout.splitlines()):
        return False
    return finalization_ancestor(head, integration_tip, invocation, context)


def finalization_exception(kind: str, invocation: Invocation, context: Context) -> bool:
    """Never trust a marker or receipt alone; exactly one fully bound journal must match."""
    if state_changed(invocation):
        return False
    shared = os.path.join(common_directory(invocation), 'orchestrail-finalize')
    scope = record_scope(shared, invocation)
    # Only a linked worktree with its own directory of receipts tolerates those of other repositories.
    scoped = os.path.lexists(scope) and linked_worktree(invocation, context)
    matches = 0
    try:
        for directory in (shared, scope) if scoped else (shared,):
            if os.path.realpath(directory) != directory:
                return False
            names = journal_names(directory)
            if names is None or len(names) > 64:
                return False
            for name in names:
                path = os.path.join(directory, name)
                if not scoped or finalization_names(path, name, invocation):
                    matches += finalization_bound(path, name, kind, scoped, invocation, context)
        return matches == 1
    except (JournalError, OSError, ValueError, TypeError, KeyError, RecursionError):
        return False


def finalization_local(parsed: ParsedOptions, invocation: Invocation, context: Context) -> bool:
    return (invocation.argv[:1] == ('-d',) and len(parsed.operands) == 1
            and finalization_exception('local-delete', invocation, context))


def finalization_push(view: PushView) -> bool:
    """Only the helper's single empty-source, explicit full-SHA compare/delete form."""
    request = lease_request(view)
    return bool(request and len(request.destinations) == 1 and request.sources == ('',) and not request.forced
                and len(view.invocation.argv) == 3 and request.remote == 'origin'
                and finalization_exception('remote-delete', view.invocation, view.context))


# ── Rebase replay verification ─────────────────────────────────────────

@dataclass(frozen=True)
class ReplayRequest:
    """What a replay verifier checks: the rebase arguments as written, the (new, old, branch)
    operands when they are exactly --onto <new> <old> <branch>, the rebase action, whether a
    rebase is in progress with the branch its head-name records, and the canonical common dir."""
    arguments: tuple[str, ...]
    replay: tuple[str, str, str] | None
    action: str | None
    in_progress: bool
    rebase_head: str | None
    common_dir: str


@dataclass(frozen=True)
class ReplayVerdict:
    """Whether the rebase is a verified replay, and otherwise the check that failed."""
    verified: bool
    failure: str | None = None


ReplayVerifier = Callable[[ReplayRequest, Invocation, Context], ReplayVerdict]


def no_journal_replay_verifier(request: ReplayRequest, invocation: Invocation, context: Context) -> ReplayVerdict:
    """The result without a restack journal: nothing proves a replay."""
    return ReplayVerdict(False, JOURNAL_MISSING)


def expected_base(journal: Journal, branch: str) -> str | None:
    """The first branch of the order replays onto the target; every later one onto the
    replayed tip of the branch before it."""
    index = journal.order.index(branch)
    return journal.target if index == 0 else journal.branches[journal.order[index - 1]].replayed_tip


def pending_checks(common: str, branch: str, patterns: Sequence[str]) -> list[JournalCheck]:
    """The branch belongs to this repository's stack, is unprotected and is not yet replayed."""
    return [('repository', lambda journal: journal.repository == common),
            ('branch-in-order', lambda journal: branch in journal.order),
            ('branch-protected', lambda journal: not is_protected(BRANCH_PREFIX + branch, patterns)),
            ('branch-replayed', lambda journal: journal.branches[branch].replayed_tip is None)]


def updates_refs(invocation: Invocation, context: Context) -> bool:
    """Whether rebase.updateRefs, read as git reads it, may make a rebase move other branches;
    an invalid value counts as set. Callers check state_changed(invocation) first."""
    result = read_git(['config', '--type=bool', '--get', 'rebase.updateRefs'], invocation.directory,
                      context.environ)
    if result.returncode == 1:
        return False
    return result.returncode != 0 or result.stdout.strip() != 'false'


def stored_update_refs(invocation: Invocation, context: Context) -> bool:
    """Whether the stopped rebase recorded other branches to move (rebase-merge/update-refs is
    not empty); an unreadable git dir or state file counts as recorded."""
    result = read_git(['rev-parse', '--path-format=absolute', '--git-dir'], invocation.directory, context.environ)
    git_dir = result.stdout.strip()
    if result.returncode != 0 or not git_dir:
        return True
    try:
        info = os.lstat(os.path.join(git_dir, 'rebase-merge', 'update-refs'))
    except FileNotFoundError:
        return False
    except OSError:
        return True
    return not stat.S_ISREG(info.st_mode) or info.st_size > 0


def replay_checks(request: ReplayRequest, invocation: Invocation, context: Context) -> list[JournalCheck] | str:
    """The exact replay, or --continue/--skip while a rebase of a stack branch is in progress."""
    head = request.rebase_head or ''
    if request.replay is None and request.arguments not in (('--continue',), ('--skip',)):
        return 'replay-form'
    if request.replay is None and not (request.in_progress and head.startswith(BRANCH_PREFIX)):
        return 'rebase-head'
    if updates_refs(invocation, context) or (request.replay is None and stored_update_refs(invocation, context)):
        return 'update-refs'
    patterns = local_protected_branches(invocation, context)
    if patterns is None:
        return 'protected-set'
    if request.replay is None:
        return pending_checks(request.common_dir, head[len(BRANCH_PREFIX):], patterns)
    new, old, branch = request.replay
    tip = branch_tip(branch, invocation, context)
    return [*pending_checks(request.common_dir, branch, patterns),
            ('old-sha', lambda journal: journal.branches[branch].original_base_commit == old),
            ('branch-tip', lambda journal: journal.branches[branch].original_tip == tip),
            ('new-sha', lambda journal: expected_base(journal, branch) == new)]


def journal_replay_verifier(request: ReplayRequest, invocation: Invocation, context: Context) -> ReplayVerdict:
    """A rebase is a verified replay when exactly one restack journal passes every replay check."""
    scan = scan_journals(request.common_dir, invocation)
    if scan.failure == JOURNAL_MISSING:
        return no_journal_replay_verifier(request, invocation, context)
    checks = replay_checks(request, invocation, context)
    failure = checks if isinstance(checks, str) else matching_failure(scan, checks)
    return ReplayVerdict(failure is None, failure)


# The rebase rule calls this name at decision time, so a replacement verifier keeps the interface.
# It is never called after a same-command state change; that rebase is denied first.
REPLAY_VERIFIER: ReplayVerifier = journal_replay_verifier


def read_head_name(directory: str) -> str | None:
    path = os.path.join(directory, 'head-name')
    if not os.path.isfile(path):
        return None
    with open(path, 'rb') as handle:
        text = handle.read(MAX_HEAD_NAME_BYTES).decode('utf-8', 'surrogateescape').strip()
    return text or None


def rebase_state(invocation: Invocation, context: Context) -> tuple[bool, str | None] | None:
    """Whether a rebase is in progress and its head-name, or None when the git dir is unreadable."""
    return stopped_rebase(invocation.directory, context)


def stopped_rebase(directory: str, context: Context) -> tuple[bool, str | None] | None:
    result = read_git(['rev-parse', '--path-format=absolute', '--git-dir'], directory, context.environ)
    git_dir = result.stdout.strip()
    if result.returncode != 0 or not git_dir:
        return None
    in_progress, head = False, None
    try:
        for name in REBASE_STATE_DIRECTORIES:
            state = os.path.join(git_dir, name)
            if os.path.isdir(state):
                in_progress, head = True, head or read_head_name(state)
    except OSError:
        return None
    return in_progress, head


def rebase_actions(parsed: ParsedOptions) -> list[str]:
    return [name for name, value in parsed.options if name in REBASE_ACTIONS and value is True]


def replay_request(parsed: ParsedOptions, invocation: Invocation, context: Context) -> ReplayRequest | None:
    state = rebase_state(invocation, context)
    if state is None:
        return None
    words = invocation.argv
    replay = (words[1], words[2], words[3]) if len(words) == 4 and words[0] == '--onto' else None
    actions = rebase_actions(parsed)
    return ReplayRequest(words, replay, actions[-1] if actions else None, state[0], state[1],
                         os.path.realpath(invocation.common_dir or invocation.directory))


# ── Reading deciders ───────────────────────────────────────────────────

def reset_reading(parsed: ParsedOptions, invocation: Invocation, context: Context) -> Decision | None:
    """R20: the last mode option decides, as in git."""
    modes = [name for name, value in parsed.options if name in RESET_MODES and value is True]
    return asking('reset-hard', 'R20') if modes and modes[-1] == 'hard' else None


def clean_reading(parsed: ParsedOptions, invocation: Invocation, context: Context) -> Decision | None:
    """R21: interactive cleaning cannot be checked; anything but a dry run removes files."""
    if parsed.last('interactive') is True:
        return denial(UNSUPPORTED, 'R21')
    return None if parsed.last('dry-run') is True else asking('clean', 'R21')


def branch_deletion(parsed: ParsedOptions) -> DeletionRequest | None:
    forced = parsed.last('D') is True
    if parsed.last('delete') is not True and not forced:
        return None
    prefix = REMOTE_PREFIX if parsed.last('remotes') is True else BRANCH_PREFIX
    refs = tuple(prefix + name for name in parsed.operands)
    return DeletionRequest(refs, (None,) * len(refs), forced or parsed.last('force') is True)


def renamed_refs(parsed: ParsedOptions, invocation: Invocation, context: Context) -> list[str] | Decision:
    """The source and destination of a move or copy; one operand renames the current branch."""
    refs = [BRANCH_PREFIX + name for name in parsed.operands]
    if len(refs) != 1:
        return refs
    if state_changed(invocation):
        return denial(UNSUPPORTED, 'R24')
    current = current_branch(invocation, context)
    if current is None:
        return denial(UNSUPPORTED, 'R24')
    return [current, *refs] if current else refs


def branch_reading(parsed: ParsedOptions, invocation: Invocation, context: Context) -> Decision | None:
    """R22 deletion through the exception verifier, else R24 for moved or copied branches (the
    symbolic ref itself) and forced ones (the branch a symbolic ref points to)."""
    request = branch_deletion(parsed)
    if request is not None:
        allowed = excepted(request, invocation, context) or finalization_local(parsed, invocation, context)
        own = all(ref.startswith(REMOTE_PREFIX) or own_branch(ref, invocation, context) for ref in request.refs)
        return None if allowed or own and scoped(invocation, context) else asking(BRANCH_DELETE, 'R22')
    if any(parsed.last(key) is True for key in ('move', 'M', 'copy', 'C')):
        refs = renamed_refs(parsed, invocation, context)
        if isinstance(refs, Decision):
            return refs
        moves = any(parsed.last(key) is True for key in ('move', 'M'))
        if not moves and scoped(invocation, context):
            refs = refs[-1:]  # a copy leaves its source unchanged
        return rewrite_decision(refs, invocation, context)
    if parsed.last('force') is True:
        return forced_rewrite([BRANCH_PREFIX + name for name in parsed.operands[:1]], invocation, context)
    return None


def dereferences(parsed: ParsedOptions) -> bool:
    """update-ref follows a symbolic ref unless the last of --no-deref/--deref is --no-deref."""
    choice = [name for name, value in parsed.options if name in ('no-deref', 'deref') and value is True]
    return not choice or choice[-1] == 'deref'


def symbolic_target(ref: str, invocation: Invocation, context: Context) -> str | None:
    """The ref a write to ref reaches after following symbolic refs; None when unreadable.
    Callers check state_changed(invocation) first."""
    if ref.startswith('-') or ref == 'HEAD' and invocation.head in (UNKNOWN_HEAD, MERGED_BASE):
        return None
    if ref == 'HEAD' and invocation.head is not None:
        return invocation.head
    result = read_git(['symbolic-ref', '-q', ref], invocation.directory, context.environ)
    if result.returncode == 1:
        return ref
    target = result.stdout.strip()
    return target if result.returncode == 0 and target else None


def update_target(parsed: ParsedOptions, invocation: Invocation, context: Context) -> str | None:
    """The ref update-ref writes or deletes, after following symbolic refs unless --no-deref."""
    ref = parsed.operands[0]
    return symbolic_target(ref, invocation, context) if dereferences(parsed) else ref


def forced_rewrite(refs: list[str], invocation: Invocation, context: Context) -> Decision | None:
    """R24 for forced creation, which writes the branch a symbolic branch ref points to."""
    if not refs or any('@{' in ref for ref in refs):
        return rewrite_decision(refs, invocation, context)
    if state_changed(invocation):
        return denial(UNSUPPORTED, 'R24')
    targets = [symbolic_target(ref, invocation, context) for ref in refs]
    resolved = [target for target in targets if target is not None]
    if len(resolved) != len(targets):
        return denial(UNSUPPORTED, 'R24')
    return rewrite_decision(resolved, invocation, context)


def update_ref_reading(parsed: ParsedOptions, invocation: Invocation, context: Context) -> Decision | None:
    """R23 deletion of a branch through the exception verifier, --stdin unsupported; R24 writes."""
    if parsed.last('stdin') is True:
        return denial(UNSUPPORTED, 'R23')
    if not parsed.operands:
        return None
    rule = 'R23' if parsed.last('d') is True else 'R24'
    if dereferences(parsed) and state_changed(invocation):
        return denial(UNSUPPORTED, rule)
    target = update_target(parsed, invocation, context)
    if target is None:
        return denial(UNSUPPORTED, rule)
    if rule == 'R24':
        return rewrite_decision([target], invocation, context)
    if not target.startswith(BRANCH_PREFIX):
        return None
    expected = parsed.operands[1] if len(parsed.operands) > 1 else None
    request = DeletionRequest((target,), (expected,), False)
    allowed = excepted(request, invocation, context) or own_branch(target, invocation, context)
    return None if allowed else asking(BRANCH_DELETE, 'R23')


def forced_creation(parsed: ParsedOptions, key: str) -> list[str]:
    value = parsed.last(key)
    return [BRANCH_PREFIX + value] if isinstance(value, str) else []


def checkout_reading(parsed: ParsedOptions, invocation: Invocation, context: Context) -> Decision | None:
    """R24: checkout -B resets the named branch, or the branch a symbolic one points to."""
    return forced_rewrite(forced_creation(parsed, 'B'), invocation, context)


def switch_reading(parsed: ParsedOptions, invocation: Invocation, context: Context) -> Decision | None:
    """R24: switch -C/--force-create resets the named branch, or the one it points to."""
    return forced_rewrite(forced_creation(parsed, 'force-create'), invocation, context)


def rebase_reading(parsed: ParsedOptions, invocation: Invocation, context: Context) -> Decision | None:
    """R25 abort and show-current-patch; R26 every other rebase through the replay verifier."""
    if set(rebase_actions(parsed)) in ({'abort'}, {'show-current-patch'}):
        return None
    if state_changed(invocation):
        return denial(UNSUPPORTED, 'R26')
    request = replay_request(parsed, invocation, context)
    if request is None:
        return denial(UNSUPPORTED, 'R26')
    if scoped(invocation, context):
        return scoped_rebase(parsed, request, invocation, context)
    verdict = REPLAY_VERIFIER(request, invocation, context)
    return None if verdict.verified else asking('rebase-outside-restack', 'R26', verdict.failure)


def merge_reading(parsed: ParsedOptions, invocation: Invocation, context: Context) -> Decision | None:
    """R27: every merge form except --abort changes a protected current branch."""
    return None if parsed.last('abort') is True else protected_head(invocation, context, 'R27')


def fast_forward_only(parsed: ParsedOptions) -> bool:
    """--ff, --no-ff and --ff-only share one setting in git; the last of them decides."""
    choice = [name for name, _ in parsed.options if name in ('ff', 'ff-only')]
    return bool(choice) and choice[-1] == 'ff-only'


def pull_reading(parsed: ParsedOptions, invocation: Invocation, context: Context) -> Decision | None:
    """R28: only --ff-only from the configured upstream leaves a protected branch unrewritten;
    --upload-pack runs a program, and pull configuration is read as well."""
    if parsed.last('upload-pack') not in (None, False):
        return denial(UNSUPPORTED)
    head = None if fast_forward_only(parsed) and not parsed.operands else protected_head(invocation, context, 'R28')
    if head is not None and takes_own_upstream(parsed, invocation, context):
        head = None
    found = [result for result in (head, pull_configuration(parsed, invocation, context)) if result is not None]
    return combine(found) if found else None


def own_upstream(name: str, state: PushState) -> str | None:
    """The remote a branch pulls from, when its upstream is the branch of the same name there."""
    remote = setting(state, f'branch.{name}.remote')
    if remote is None or state.config.get(f'branch.{name}.merge') != (BRANCH_PREFIX + name,):
        return None
    return remote if f'remote.{remote}.url' in state.config else None


def takes_own_upstream(parsed: ParsedOptions, invocation: Invocation, context: Context) -> bool:
    """In a project with a production scope, whether a pull only brings a branch what its own
    upstream already holds and rewrites no published commit."""
    scope = production_scope(invocation.directory, context.environ)
    changed = state_changed(invocation) or CHANGED_UPSTREAM in invocation.changed
    state = None if scope is None or changed else read_push_state(invocation, context)
    if scope is None or state is None:
        return False
    branch = current_branch(invocation, context)
    if branch is None:
        return any_branch_takes_own_upstream(parsed, state, scope)
    name = branch.removeprefix(BRANCH_PREFIX)
    remote = own_upstream(name, state)
    if remote is None or parsed.operands and list(parsed.operands) not in ([remote, name], [remote, branch]):
        return False
    if invocation.files is not None and invocation.files.pushed:
        return not pull_rebases(parsed, state)
    return not pull_rebases(parsed, state) or ahead_is_unpublished(branch, remote, invocation, context)


def any_branch_takes_own_upstream(parsed: ParsedOptions, state: PushState, scope: ProductionScope) -> bool:
    """The same for a branch the hook does not know: it must hold for every production branch, and
    nothing may rebase or fetch in a way that is configured for one branch."""
    rebase = parsed.last('rebase')
    keys = [key for key in state.config if key == 'pull.rebase' or re.fullmatch(r'branch\..*\.rebase', key)]
    if rebase not in (None, False) or rebase is None and any(config_true(setting(state, key)) for key in keys):
        return False
    if parsed.operands or any(key.startswith('remote.') and (
            key.endswith('.uploadpack') or key.endswith('.fetch') and not all('*' in value for value in values))
            for key, values in state.config.items()):
        return False
    names = {key[len('branch.'):].rpartition('.')[0] for key in state.config
             if key.startswith('branch.') and key.endswith(('.merge', '.remote'))}
    return all(own_upstream(name, state) is not None for name in names
               if is_protected(BRANCH_PREFIX + name, scope.branches))


def ahead_is_unpublished(branch: str, remote: str, invocation: Invocation, context: Context) -> bool:
    """Whether no commit a rebase onto the upstream would rewrite is on any remote."""
    upstream = f'refs/remotes/{remote}/{branch.removeprefix(BRANCH_PREFIX)}'
    counts = [read_git(['rev-list', '--count', branch, '--not', known], invocation.directory, context.environ)
              for known in (upstream, '--remotes')]
    return all(count.returncode == 0 for count in counts) and counts[0].stdout == counts[1].stdout


def pull_configuration(parsed: ParsedOptions, invocation: Invocation, context: Context) -> Decision | None:
    """A configured upload-pack program on a fetched remote is unsupported; a rebasing pull
    under rebase.updateRefs may move other branches, protected ones included. After an
    earlier write the configuration cannot be read: every reading but --ff-only from the
    upstream is already denied by R28, and that one stays allowed."""
    if state_changed(invocation):
        return None
    state = read_push_state(invocation, context)
    if state is None:
        return denial(UNSUPPORTED, 'R28')
    if fetch_programs(parsed, state):
        return denial(UNSUPPORTED)
    if pull_rebases(parsed, state) and updates_refs(invocation, context):
        return asking(REWRITE, 'R28')
    return None


def fetch_programs(parsed: ParsedOptions, state: PushState) -> bool:
    """remote.<r>.uploadpack for the fetched remote; with --all, a remote group, a URL or a
    path, any configured remote counts."""
    branch_remote = setting(state, f'branch.{state.branch}.remote') if state.branch else None
    name = parsed.operands[0] if parsed.operands else branch_remote or 'origin'
    if parsed.last('all') is not True and setting(state, f'remote.{name}.url') is not None:
        return setting(state, f'remote.{name}.uploadpack') is not None
    return any(key.startswith('remote.') and key.endswith('.uploadpack') for key in state.config)


def pull_rebases(parsed: ParsedOptions, state: PushState) -> bool:
    """--ff-only never rebases; --rebase/-r, else branch.<current>.rebase, else pull.rebase."""
    if fast_forward_only(parsed):
        return False
    value = parsed.last('rebase')
    if value is None:
        keys = [*([f'branch.{state.branch}.rebase'] if state.branch else []), 'pull.rebase']
        value = next((found for found in (setting(state, key) for key in keys) if found is not None), None)
    return value is True or (isinstance(value, str) and config_true(value))


# ── gh ─────────────────────────────────────────────────────────────────

GH_API_SHORT_VALUES = {'X': 'method', 'H': 'header', 'f': 'raw-field', 'F': 'field', 'q': 'jq', 't': 'template',
                       'p': 'preview'}
GH_API_LONG_VALUES = frozenset({*GH_API_SHORT_VALUES.values(), 'input', 'cache', 'hostname'})
GH_API_SHORT_FLAGS = frozenset('ih')
GH_API_LONG_FLAGS = frozenset({'include', 'paginate', 'slurp', 'silent', 'verbose', 'help'})
MERGE_ENDPOINT = re.compile(r'/pulls/[0-9]+/merge$|/merges$')
GRAPHQL_ENDPOINT = re.compile(r'/+(api/)?graphql')
# GraphQL string literals (block and quoted) and comments, which never name a field.
GRAPHQL_INERT_TEXT = re.compile(r'"""[\s\S]*?(?<!\\)"""|"(?:\\.|[^"\\\n])*"|#[^\n]*')
GRAPHQL_NAME = re.compile(r'[_A-Za-z][_0-9A-Za-z]*')
GRAPHQL_MERGE_FIELDS = frozenset({'mergepullrequest', 'enablepullrequestautomerge', 'mergebranch',
                                  'enqueuepullrequest'})


@dataclass(frozen=True)
class GhApiCall:
    """The endpoint operands of gh api and its value flags as (long name, value)."""
    endpoints: tuple[str, ...]
    values: tuple[tuple[str, str], ...]


def gh_long(words: Sequence[str], index: int, values: list[tuple[str, str]]) -> int:
    """Words consumed by one long flag, 0 for an unknown flag or a missing value."""
    name, equals, value = words[index][2:].partition('=')
    if name in GH_API_LONG_FLAGS:
        return 1
    if name not in GH_API_LONG_VALUES or (not equals and index + 1 >= len(words)):
        return 0
    values.append((name, value if equals else words[index + 1]))
    return 1 if equals else 2


def gh_short(words: Sequence[str], index: int, values: list[tuple[str, str]]) -> int:
    """Words consumed by one shorthand bundle, 0 for an unknown letter or a missing value."""
    letters = words[index][1:]
    for position, letter in enumerate(letters):
        if letter in GH_API_SHORT_FLAGS:
            continue
        name = GH_API_SHORT_VALUES.get(letter)
        rest = letters[position + 1:]
        if name is None or (not rest and index + 1 >= len(words)):
            return 0
        values.append((name, rest.removeprefix('=') if rest else words[index + 1]))
        return 1 if rest else 2
    return 1


def parse_gh_api(words: Sequence[str]) -> GhApiCall | None:
    """gh api arguments read the way gh's flag parser reads them; flags may follow operands."""
    endpoints: list[str] = []
    values: list[tuple[str, str]] = []
    index = 0
    while index < len(words):
        word = words[index]
        if word == '--':
            endpoints.extend(words[index + 1:])
            break
        if word.startswith('--'):
            consumed = gh_long(words, index, values)
        elif word.startswith('-') and word != '-':
            consumed = gh_short(words, index, values)
        else:
            endpoints.append(word)
            consumed = 1
        if consumed == 0:
            return None
        index += consumed
    return GhApiCall(tuple(endpoints), tuple(values))


def api_path(endpoint: str) -> str:
    """The decoded, normalized, lower-case request path of an endpoint or URL."""
    path = urllib.parse.urlsplit(endpoint).path if '://' in endpoint else endpoint.partition('?')[0]
    return posixpath.normpath('/' + urllib.parse.unquote(path.partition('#')[0]).lower())


def merge_mutation(query: str) -> bool:
    """A merge mutation named as a field of the document, outside strings and comments."""
    names = GRAPHQL_NAME.findall(GRAPHQL_INERT_TEXT.sub(' ', query))
    return any(name.lower() in GRAPHQL_MERGE_FIELDS for name in names)


def graphql_decision(call: GhApiCall) -> Decision | None:
    """R30 for GraphQL: a body or query read from a file cannot be checked."""
    fields = [(name, value.partition('=')) for name, value in call.values if name in ('field', 'raw-field')]
    if any(name == 'input' for name, _ in call.values):
        return denial(UNSUPPORTED, 'R30')
    if any(name == 'field' and value.startswith('@') for name, (_, _, value) in fields):
        return denial(UNSUPPORTED, 'R30')
    if any(key == 'query' and merge_mutation(value) for _, (key, _, value) in fields):
        return asking(PR_MERGE, 'R30')
    return None


def check_pr_merge(invocation: Invocation, context: Context) -> Decision | None:
    """R29: merging a pull request needs the owner, except into a development branch of a
    project with a production scope."""
    return scoped_pr_merge(invocation, context) if scoped(invocation, context) else asking(PR_MERGE, 'R29')


def check_gh_api(invocation: Invocation, context: Context) -> Decision | None:
    """R30: a pull-request or branch merge endpoint, or a GraphQL merge mutation."""
    if scoped(invocation, context):
        return scoped_gh_api(invocation, context)
    call = parse_gh_api(invocation.argv)
    if call is None:
        return denial(UNSUPPORTED)
    paths = [api_path(endpoint) for endpoint in call.endpoints]
    if any(MERGE_ENDPOINT.search(path) for path in paths):
        return asking(PR_MERGE, 'R30')
    if any(GRAPHQL_ENDPOINT.fullmatch(path) for path in paths):
        return graphql_decision(call)
    return None


# ── Production scope ───────────────────────────────────────────────────
# A project opts in with `git config --local orchestrail.productionBranch <pattern>`, once per
# pattern, or `none` when it has no production branch of its own. The strict rules then follow
# the environment a command reaches: development branches are free, production asks, and
# operations that lose shared history or uncommitted work still ask.

PRODUCTION_DEFAULTS = ('prod', 'production', 'release/*')
SHARED_DEFAULTS = ('main', 'master')
NO_PRODUCTION_BRANCH = 'none'
PRODUCTION_TARGET = 'production-target'
SETTING_NAME = b'productionbranch'
MAX_CONFIG_BYTES = 1024 * 1024
PRODUCTION_WORD = re.compile(r'(?<![A-Za-z0-9_.-])(' + '|'.join(sorted(PRODUCTION_PROGRAMS)) + r')(?![A-Za-z0-9_.-])')
GIT_RELEVANT = re.compile(r'(?<![A-Za-z0-9_.-])(git|gh)(?![A-Za-z0-9_.-])|capture-output\.sh')
REPOSITORY_SLUG = re.compile(r'[:/]([^/:\s]+/[^/:\s]+?)(?:\.git)?/?\Z')
PULL_URL = re.compile(r'https://github\.com/([^/]+/[^/]+)/pull/([0-9]+)/?')
MALFORMED_PATTERN = re.compile(r'[\s,\x00-\x1f\x7f]|\[[^\]]*$')


@dataclass(frozen=True)
class ProductionScope:
    """The production branch patterns and extra production target names of one project."""
    branches: tuple[str, ...]
    targets: tuple[str, ...]


def read_text_file(path: str) -> bytes:
    """The start of a regular file, empty when it cannot be read."""
    try:
        return (read_regular_file(path) or b'')[:MAX_CONFIG_BYTES]
    except OSError:
        return b''


def git_config_file(directory: str) -> str | None:
    """The shared configuration file of the nearest repository, found without running git."""
    while True:
        entry = os.path.join(directory, '.git')
        if os.path.isdir(entry):
            return os.path.join(entry, 'config')
        if os.path.isfile(entry):
            location = os.fsdecode(read_text_file(entry)).strip().removeprefix('gitdir:').strip()
            git_dir = os.path.join(directory, location)
            common = os.fsdecode(read_text_file(os.path.join(git_dir, 'commondir'))).strip()
            return os.path.join(git_dir, common, 'config')
        parent = os.path.dirname(directory)
        if parent == directory:
            return None
        directory = parent


def opted_in(directory: str) -> bool:
    """Whether the repository's own configuration names the setting at all. Repositories without
    it are recognised here, so they cost no git read and keep every earlier result."""
    path = git_config_file(directory)
    return path is not None and SETTING_NAME in read_text_file(path).lower()


def production_patterns(recorded: Sequence[str], config: Mapping[str, tuple[str, ...]]) -> list[str] | None:
    """The recorded branch patterns, or None when a value is blank or can never name a branch."""
    patterns: list[str] = []
    for value in recorded:
        name = value.strip().removeprefix(BRANCH_PREFIX)
        remote = name.partition('/')[0]
        if not name or MALFORMED_PATTERN.search(name) or f'remote.{remote}.url' in config:
            return None
        if name.lower() != NO_PRODUCTION_BRANCH:
            patterns.append(name)
    return patterns


def production_scope(directory: str, environ: Mapping[str, str]) -> ProductionScope | None:
    """The scope the repository's own configuration records. Global configuration never opts a
    project in, and a blank or malformed value keeps the strict rules."""
    while not os.path.isdir(directory) and os.path.dirname(directory) != directory:
        directory = os.path.dirname(directory)
    if not opted_in(directory):
        return None
    listing = read_git(['config', '--local', '-z', '--list'], directory, environ)
    if listing.returncode != 0:
        return None
    config = parse_config(listing.stdout)
    recorded = config.get('orchestrail.productionbranch', ())
    named = production_patterns(recorded, config) if recorded else None
    shared = read_git(['config', '--get-all', 'orchestrail.protectedBranch'], directory, environ)
    if named is None or shared.returncode not in (0, 1):
        return None
    extra = [line for line in shared.stdout.split('\n') if line]
    targets = tuple(value.strip() for value in config.get('orchestrail.productiontarget', ()) if value.strip())
    return ProductionScope(tuple(dict.fromkeys([*PRODUCTION_DEFAULTS, *named, *extra])), targets)


def scoped(invocation: Invocation, context: Context) -> bool:
    return production_scope(invocation.directory, context.environ) is not None


def scoped_toplevel(directory: str, context: Context) -> str | None:
    """The top directory of the repository, read only in a project with a production scope."""
    if not os.path.isdir(directory) or not opted_in(directory):
        return None
    try:
        known = in_project(directory, context) and production_scope(directory, context.environ) is not None
        location = read_repository(directory, context.environ) if known else None
    except (GitReadTimeout, OSError):
        return None
    return location[0] if location else None


def worktree_scope(directory: str, context: Context) -> ProductionScope | None:
    """The scope of a linked worktree that lies outside the registered root of its project."""
    if not os.path.isdir(directory) or not opted_in(directory):
        return None
    try:
        location = read_repository(directory, context.environ)
        if location is None or project_for(os.path.realpath(location[1]), context.roots) is None:
            return None
        return production_scope(directory, context.environ)
    except (GitReadTimeout, OSError):  # an unregistered directory keeps its earlier result
        return None


def in_project(directory: str, context: Context) -> bool:
    return project_for(directory, context.roots) is not None or worktree_scope(directory, context) is not None


def scoped_everywhere(paths: Iterable[str], context: Context) -> bool:
    """Whether every project the paths reach has a production scope, and at least one does."""
    reached = [path for path in dict.fromkeys(paths) if in_project(path, context)]
    return bool(reached) and all(production_scope(path, context.environ) is not None for path in reached)


# Commands inside text the rules cannot verify: they pass only when known to be harmless.

GH_READS = frozenset({
    ('pr', 'view'), ('pr', 'list'), ('pr', 'status'), ('pr', 'checks'), ('pr', 'diff'), ('issue', 'view'),
    ('issue', 'list'), ('issue', 'status'), ('run', 'view'), ('run', 'list'), ('run', 'watch'),
    ('run', 'download'), ('workflow', 'view'), ('workflow', 'list'), ('repo', 'view'), ('repo', 'list'),
    ('release', 'view'), ('release', 'list'), ('label', 'list'), ('cache', 'list'), ('secret', 'list'),
    ('variable', 'list'), ('variable', 'get'), ('ruleset', 'view'), ('ruleset', 'list'), ('auth', 'status'),
    ('search', 'prs'), ('search', 'issues'), ('search', 'commits'), ('search', 'code'), ('search', 'repos')})
GH_DISCUSSION = frozenset({('pr', 'comment'), ('issue', 'comment'), ('pr', 'create'), ('pr', 'review')})
# Work on issues, labels and test runs; none of it changes a branch or the base of a pull request.
GH_HOUSEKEEPING = frozenset({('issue', 'create'), ('issue', 'close'), ('issue', 'reopen'), ('issue', 'edit'),
                             ('pr', 'ready'), ('run', 'rerun')})
CONFIG_READS = frozenset({'--get', '--get-all', '--get-regexp', '--get-urlmatch', '--list', '-l', 'get', 'list'})
BRANCH_WRITES = ('delete', 'D', 'move', 'M', 'copy', 'C', 'force', 'set-upstream-to', 'unset-upstream',
                 'set-upstream', 'edit-description')
BRANCH_LISTS = ('list', 'contains', 'no-contains', 'merged', 'no-merged', 'points-at')
TAG_READS = frozenset({'-l', '--list', '-v', '--verify', '--contains', '--merged', '--points-at'})


def operands_of(texts: Sequence[str]) -> list[str]:
    return [text for text in texts if not text.startswith('-')]


def reading_git(subcommand: str, texts: Sequence[str]) -> bool:
    """Whether a git subcommand with these arguments only reads."""
    operands = operands_of(texts)
    if any(text.startswith(WRITING_GIT_OPTIONS) for text in texts):
        return False
    if subcommand in READ_ONLY_GIT_SUBCOMMANDS or subcommand == 'ls-remote':
        return True
    if subcommand == 'fetch':
        return not any(':' in text or text.startswith(('--upload-pack', '--set-u')) for text in texts)
    if subcommand == 'branch':
        parsed = parse_options(texts, BRANCH_OPTIONS)
        writes = parsed.error or any(parsed.last(key) not in (None, False) for key in BRANCH_WRITES)
        return not writes and (not parsed.operands or any(parsed.last(key) is not None for key in BRANCH_LISTS))
    if subcommand == 'config':
        return bool(CONFIG_READS & set(texts)) or len(operands) == len(texts) == 1
    if subcommand == 'remote':
        return not operands or operands[0] in ('show', 'get-url')
    if subcommand == 'tag':
        return not operands or bool(TAG_READS & set(texts))
    return subcommand in ('stash', 'worktree') and operands[:1] in (['list'], ['show'])


def gh_command(words: Sequence[Word]) -> tuple[str, ...]:
    positions = gh_positionals(words)
    return tuple('' if words[index].dynamic else words[index].text for index in positions)


def api_method(call: GhApiCall) -> str:
    values = dict(call.values)
    sends = any(name in ('field', 'raw-field', 'input') for name in values)
    return unquoted(values.get('method', 'POST' if sends else 'GET')).upper()


# Loops may post comments and answer review threads; the endpoint is fixed around the number.
COMMENT_ENDPOINT = re.compile(r'/?repos/[^/]+/[^/]+/((issues|pulls)/[^/]+/comments|pulls/[^/]+/comments/[^/]+/replies)')
HARMLESS_MUTATIONS = frozenset({'addcomment', 'addpullrequestreviewthreadreply', 'resolvereviewthread',
                                'unresolvereviewthread', '__typename'})


def harmless_graphql(words: Sequence[Word], call: GhApiCall) -> bool:
    """A literal GraphQL query that reads, comments or resolves review threads."""
    if any(word.dynamic and 'query=' in word.text for word in words) or graphql_decision(call) is not None:
        return False
    query = api_fields(call).get('query', '')
    if not query or query.startswith(('$', '`', '@')):
        return False
    document = graphql_document(call, query)
    if 'mutation' not in GRAPHQL_NAME.findall(document):
        return True
    fields = mutation_fields(document[document.index('mutation'):])
    return bool(fields) and set(fields) <= HARMLESS_MUTATIONS


def harmless_api(words: Sequence[Word]) -> bool:
    """A gh api call that reads, or a new comment on an issue or pull request. An unquoted
    expansion that is a whole argument could add options, unless it is the endpoint."""
    arguments = words[gh_positionals(words)[0] + 1:]
    call = parse_gh_api([word.text for word in arguments])
    if call is None:
        return False
    if any(word.dynamic and word.text.startswith(('$', '`')) and word.text not in call.endpoints[:1]
           for word in arguments):
        return False
    paths = [api_path(unquoted(endpoint)) for endpoint in call.endpoints]
    if any(GRAPHQL_ENDPOINT.fullmatch(path) for path in paths):
        return harmless_graphql(arguments, call)
    if api_method(call) in ('GET', 'HEAD'):
        return True
    return api_method(call) == 'POST' and len(paths) == 1 and COMMENT_ENDPOINT.fullmatch(paths[0]) is not None


def harmless_command(program: str, words: Sequence[Word]) -> bool:
    """A git or gh command that is known to read, or a gh comment, review or new pull request."""
    if program == 'gh':
        command = gh_command(words)
        if command[:1] == ('api',):
            return harmless_api(words)
        if command == ('pr', 'edit'):
            return not any(word.text.startswith(('--base', '-B')) for word in words)
        return not command or command in GH_READS | GH_DISCUSSION | GH_HOUSEKEEPING
    layout = git_layout(words)
    if layout.index is None:
        return not layout.unknown
    if words[layout.index].dynamic:
        return False
    return reading_git(words[layout.index].text, [word.text for word in words[layout.index + 1:]])


def unwrapped(word: Word) -> str:
    """The text a shell would receive, with the outer quotes of a dynamic word removed."""
    text = word.text
    return text[1:-1] if word.dynamic and len(text) > 1 and text[0] == text[-1] == '"' else text


def command_text(arguments: Sequence[Word]) -> Word | None:
    """The command string that a shell's options select, in any bundle that holds c."""
    previous = ''
    for index, word in enumerate(arguments):
        text = word.text
        if text.startswith(('-', '+')):
            if not text.startswith('--') and 'c' in text[1:]:
                return arguments[index + 1] if index + 1 < len(arguments) else None
        elif not previous.endswith(('o', 'O', 'file')):
            return None
        previous = text
    return None


def harmless_text(text: str, context: Context, depth: int) -> bool:
    """Whether every git and gh command of a shell text is harmless; unreadable text is not."""
    if depth > MAX_DEPTH:
        return False
    try:
        walker = walk_loosely(text, context.cwd)
    except (ParseError, LimitExceeded):
        return not GIT_RELEVANT.search(text)
    return all(harmless_item(item, context, depth) for item in walker.items)


def harmless_shell_string(string: Word, context: Context, depth: int) -> bool:
    text = unwrapped(string)
    return not text.startswith(('$', '`')) and harmless_text(text, context, depth + 1)


# Programs that run the command their arguments name, with the short options that take a value.
RUNNER_VALUES = {
    'sudo': 'ughpCrtTUDR', 'doas': 'uC', 'env': 'uCSP', 'nice': 'n', 'ionice': 'cnpPu', 'stdbuf': 'ioe',
    'timeout': 'ks', 'watch': 'n', 'xargs': 'ILnPsdEaRSJ', 'parallel': 'jNaSLnIPdE', 'exec': 'a', 'time': 'fo',
    'caffeinate': 'tw', 'setsid': '', 'nohup': '', 'command': '', 'builtin': '', 'coproc': '', 'busybox': '',
    'unbuffer': ''}
RUNNER_LONG_VALUES = frozenset({
    '--user', '--group', '--host', '--prompt', '--chdir', '--unset', '--split-string', '--adjustment', '--signal',
    '--kill-after', '--interval', '--max-args', '--max-procs', '--max-lines', '--max-chars', '--delimiter',
    '--arg-file', '--jobs', '--class', '--classdata', '--input', '--output', '--error', '--close-from', '--role',
    '--type', '--other-user', '--command-timeout', '--colsep'})
# Those that add words from standard input, and those that start a shell when no command follows.
INPUT_RUNNERS = frozenset({'xargs', 'parallel'})
SHELL_STARTERS = frozenset({'su', 'runuser', 'script', 'unshare', 'nsenter', 'chroot'})
LOGIN_OPTION = re.compile(r'-[A-Za-z]*[si]|--shell|--login')
BARE_EXPANSION = re.compile(r'"?\$(?:[A-Za-z_]\w*|[@*0-9]|\{[^{}]*\})"?')


def base_name(word: Word) -> str:
    return word.text.rsplit('/', 1)[-1]


def runner_operand(words: Sequence[Word]) -> int:
    """Where the command starts that a runner at the first word runs; the length when none follows."""
    name = base_name(words[0])
    index, durations = 1, int(name == 'timeout')
    while index < len(words):
        text = words[index].text
        if text == '--':
            return index + 1
        if len(text) > 1 and text.startswith('-') and not words[index].dynamic:
            valued = next((at for at, letter in enumerate(text[1:], 1) if letter in RUNNER_VALUES[name]), None)
            takes = text in RUNNER_LONG_VALUES if text.startswith('--') else valued == len(text) - 1
            index += 1 + takes
        elif ASSIGNMENT.match(text) or durations and DURATION.fullmatch(text):
            durations -= not ASSIGNMENT.match(text)
            index += 1
        else:
            return index
    return len(words)


def carried_command(words: Sequence[Word]) -> tuple[int, bool]:
    """Where the command behind any runners starts, and whether standard input adds words to it."""
    start, fed = 0, False
    while start < len(words) and not words[start].dynamic and base_name(words[start]) in RUNNER_VALUES:
        fed = fed or base_name(words[start]) in INPUT_RUNNERS
        start += runner_operand(words[start:])
    return min(start, len(words)), fed


def placeholders(runners: Sequence[Word]) -> tuple[str, ...]:
    """The texts xargs or parallel replaces with its input."""
    names = ['{}']
    for index, word in enumerate(runners):
        if re.match(r'-[IJ]', word.text):
            names.append(word.text[2:] or ''.join(item.text for item in runners[index + 1:index + 2]))
    return tuple(name for name in names if name)


def harmless_without_command(runners: Sequence[Word]) -> bool:
    """Runners with no visible command: xargs alone prints, but sudo may open a shell and any
    other runner behind xargs or parallel runs what standard input names."""
    names = [base_name(word) for word in runners]
    if names[0] in INPUT_RUNNERS:
        return names[0] == 'xargs' and not any(name in RUNNER_VALUES for name in names[1:])
    return not ({'sudo', 'doas'} & set(names) and any(LOGIN_OPTION.fullmatch(word.text) for word in runners))


def runs_input(string: Word, tokens: Sequence[str], context: Context) -> bool:
    """Whether a shell string given to xargs or parallel runs the added words as a program."""
    programs = [step.words[0] for step in command_steps(unwrapped(string), context.cwd)]
    return any(word.dynamic or any(token in word.text for token in tokens) for word in programs)


def harmless_shell(rest: Sequence[Word], position: str, tokens: Sequence[str], context: Context, depth: int) -> bool:
    """A shell with these arguments. ``position`` says how it stands: as the program, as one that
    gets words from standard input, or as an operand that may not run at all."""
    string = command_text(rest)
    if string is not None:
        if position == 'fed' and runs_input(string, tokens, context):
            return False
        return harmless_shell_string(string, context, depth)
    if position == 'operand':
        return True
    if position == 'fed' and any(re.fullmatch(r'-[a-z]*n', word.text) for word in rest):
        return not shell_runs_string(rest)  # a syntax check of the listed files
    return not (shell_runs_string(rest) or shell_reads_stdin(rest))


QUOTED_VARIABLE = re.compile(r'"\$(?:[A-Za-z_]\w*|\{[A-Za-z_]\w*\})"')
VERSION_QUESTIONS = frozenset({'--version', '-V', '--help'})
# gh commands that neither change a repository nor decide which pull request a merge finds.
FREE_GH_WORDS = frozenset({'run', 'help', 'status', 'version', 'preview', 'search', 'completion', 'browse'})


def harmless_variable_program(words: Sequence[Word], context: Context, depth: int) -> bool:
    """A program that only a variable names passes when its arguments would be harmless even if
    it were git, gh, a shell or a runner such as sudo."""
    program, rest = words[0], words[1:]
    if len(rest) == 1 and rest[0].text in VERSION_QUESTIONS and QUOTED_VARIABLE.fullmatch(program.text):
        return True
    operands = [index for index, word in enumerate(rest) if not word.text.startswith('-')]
    if not operands and BARE_EXPANSION.fullmatch(program.text):
        return False  # the variable may hold a whole command, or a shell that reads its input
    if any(word.text == 'exec' for word in rest):
        return False
    if operands and rest[operands[0]].dynamic and BARE_EXPANSION.fullmatch(program.text):
        return False
    index = git_layout(rest).index
    if index is not None and not rest[index].dynamic:
        name, arguments = rest[index].text, [word.text for word in rest[index + 1:]]
        if name in GIT_BUILTINS and not reading_git(name, arguments):
            return False
        if name not in GIT_BUILTINS and is_alias(name, context.cwd, context.environ):
            return False
    command = gh_command(rest)
    if command and command[0] in GH_COMMANDS - FREE_GH_WORDS and command not in GH_READS:
        if command[0] != 'api' or not harmless_api(rest):
            return False
    return harmless_as_shell(rest, operands, context, depth)


def harmless_as_shell(rest: Sequence[Word], operands: Sequence[int], context: Context, depth: int) -> bool:
    """The arguments of an unknown program, read as those of a shell and of a runner."""
    string = command_text(rest)
    if string is not None and not harmless_shell_string(string, context, depth):
        return False
    options = rest[:operands[0]] if operands else rest
    if any(re.fullmatch(r'[-+][A-Za-z]*s[A-Za-z]*', word.text) and set(word.text[1:]) <= SHELL_LETTERS
           for word in options):
        return False
    special = COMMAND_SHELLS | OTHER_SHELLS | SHELL_STARTERS | set(RUNNER_VALUES) | {'eval', 'source'}
    for index in operands:
        if base_name(rest[index]) in special and not harmless_words(rest[index:], context, depth):
            return False
        if index == 0 or not rest[index - 1].text.startswith('-'):
            break  # a word after an option may be its value, so the next one counts as well
    return True


def harmless_program(words: Sequence[Word], context: Context, depth: int) -> bool:
    """Whether the first word of a command names a program the later checks can judge."""
    first = base_name(words[0])
    if words[0].dynamic:
        governed = len(words) > 1 and words[1].text in GOVERNED_GIT_SUBCOMMANDS | {'pr', 'api', 'co'}
        name = unquoted(words[0].text).rsplit('/', 1)[-1]
        risky = {'git', 'gh'} | COMMAND_SHELLS | OTHER_SHELLS | SHELL_STARTERS | set(RUNNER_VALUES)
        known = not dynamic_text(name) and name not in risky
        return not governed and (known or harmless_variable_program(words, context, depth))
    if first == 'eval':
        text = ' '.join(word.text for word in words[1:])
        return not any(word.dynamic for word in words) and harmless_text(text, context, depth + 1)
    if first in ('source', '.'):  # a process substitution or an open descriptor supplies the commands
        return len(words) > 1 and not words[1].text.startswith('/dev/')
    if first in SHELL_STARTERS:
        shells = COMMAND_SHELLS | OTHER_SHELLS
        return any(GIT_RELEVANT.search(word.text) or base_name(word) in shells for word in words[1:])
    return True


def harmless_words(words: Sequence[Word], context: Context, depth: int) -> bool:
    """Whether a command the walk cannot follow runs no git or gh command beyond the harmless
    ones, wherever the program word stands and inside the shell strings it passes on."""
    start, fed = carried_command(words)
    if start == len(words):
        texts = [word.text for word in words if ' ' in word.text and GIT_RELEVANT.search(word.text)]
        return harmless_without_command(words) and all(harmless_text(text, context, depth + 1) for text in texts)
    tokens = placeholders(words[:start]) if fed else ()
    program = words[start]
    if fed and (program.dynamic or any(token in program.text for token in tokens)):
        return False
    if not harmless_program(words[start:], context, depth):
        return False
    first = base_name(program)
    follows = first == 'find' or first in OPAQUE_PROGRAMS  # its command may stand at any later word
    for index, word in enumerate(words):
        if index > start and first in DATA_PROGRAMS:
            break  # its operands are data
        if word.dynamic:
            continue
        base, rest = base_name(word), words[index + 1:]
        if base in ('git', 'gh'):
            added = (Word('x:y'),) if fed else ()
            if not harmless_command(base, rest) or added and not harmless_command(base, (*rest, *added)):
                return False
            if added and base == 'gh' and gh_command(rest) == ('api',):
                return False
        if base in COMMAND_SHELLS | OTHER_SHELLS:
            position = 'fed' if fed and index == start else 'program' if index == start or follows else 'operand'
            if not harmless_shell(rest, position, tokens, context, depth):
                return False
        elif (start or first in OPAQUE_PROGRAMS or program.dynamic) and ' ' in word.text and GIT_RELEVANT.search(word.text):
            if not harmless_text(ASSIGNMENT.sub('', word.text, count=1), context, depth + 1):
                return False
    return True


def harmless_item(item: Found | Opaque, context: Context, depth: int = 0) -> bool:
    if isinstance(item, Opaque):
        hidden = any(GIT_RELEVANT.search(text) for text in item.hidden)
        return not hidden and (not item.words or harmless_words(item.words, context, depth))
    names = (*item.inherited, *(assignment_name(word) for word in item.environment))
    return not any(is_sensitive_name(name) for name in names) and harmless_command(item.program, item.words)


def tolerated(item: Opaque, context: Context) -> bool:
    """An opaque construct passes when every project it may touch has a production scope and
    every git or gh command in it is harmless."""
    return scoped_everywhere(item.anchors, context) and harmless_item(item, context)


def tolerated_text(command: str, context: Context) -> bool:
    """The same test for a command outside the supported grammar, such as a loop."""
    try:
        walker = walk_loosely(command, context.cwd)
    except (ParseError, LimitExceeded):
        return False
    reached = [*walker.anchors, *(effective_directory(item) for item in walker.items if isinstance(item, Found))]
    return scoped_everywhere(reached, context) and all(harmless_item(item, context) for item in walker.items)


# What earlier parts of the same command change before a later part runs.

UNKNOWN_HEAD = '?'
PREVIOUS_HEAD = '-'
# The base branch of a pull request this command merged. The merge itself asks unless that base is
# outside production.
MERGED_BASE = 'merged base'
CHANGED_CONFIG, CHANGED_TAGS, CHANGED_PULL = 'config', 'tags', 'pull'
CHANGED_OPEN_PULLS, CHANGED_NAME, CHANGED_UPSTREAM = 'open pulls', 'branch name', 'upstream'


@dataclass(frozen=True)
class NewPull:
    """A pull request an earlier part opens: its literal base, or None for the default one, and the
    branch it is opened from (None is the one checked out now)."""
    base: str | None
    head: str | None


@dataclass(frozen=True)
class StepEffect:
    """The branch a command leaves checked out (None when it does not move HEAD), whether that
    is certain once it succeeds, the kinds of repository state it changes and a branch it creates."""
    head: str | None = None
    certain: bool = True
    changed: frozenset[str] = frozenset()
    branch: str | None = None
    pull: NewPull | None = None


UNKNOWN_EFFECT = StepEffect(UNKNOWN_HEAD, False,
                            frozenset({CHANGED_CONFIG, CHANGED_TAGS, CHANGED_PULL, CHANGED_OPEN_PULLS}))
CONFIG_EFFECT = StepEffect(changed=frozenset({CHANGED_CONFIG}))
PULL_EFFECT = StepEffect(changed=frozenset({CHANGED_PULL, CHANGED_OPEN_PULLS}))
OPEN_PULLS_EFFECT = StepEffect(changed=frozenset({CHANGED_OPEN_PULLS}))


def moved_to(name: str, dynamic: frozenset[str], certain: bool = True) -> StepEffect:
    if name in ('-', '@{-1}') and name not in dynamic:
        return StepEffect(PREVIOUS_HEAD)
    unknown = name in dynamic or name == '-' or '@{' in name
    return StepEffect(UNKNOWN_HEAD if unknown else BRANCH_PREFIX + name, certain)


def switch_effect(subcommand: str, words: Sequence[Word], directory: str, context: Context) -> StepEffect | None:
    texts = [word.text for word in words]
    dynamic = frozenset(word.text for word in words if word.dynamic)
    if '--' in texts[:-1]:
        return None  # paths follow, so HEAD stays
    variants = usable(option_variants(texts, CHECKOUT_OPTIONS if subcommand == 'checkout' else SWITCH_OPTIONS))
    if not variants:
        return StepEffect(UNKNOWN_HEAD, False)
    parsed = variants[0]
    for key in ('b', 'B', 'create', 'force-create', 'orphan'):
        created = parsed.last(key)
        if isinstance(created, str):
            return moved_to(created, dynamic)
    if parsed.last('detach') is True:
        return StepEffect(UNKNOWN_HEAD)
    if not parsed.operands or subcommand == 'checkout' and len(parsed.operands) > 1:
        return None
    name = parsed.operands[0]
    if parsed.last('track') not in (None, False):
        return moved_to(name.partition('/')[2] or name, dynamic)
    if subcommand == 'switch' or name in dynamic:
        return moved_to(name, dynamic)
    known = read_git(['show-ref', '--verify', '--quiet', BRANCH_PREFIX + name], directory, context.environ)
    return moved_to(name, dynamic, known.returncode == 0)


def branch_effect(words: Sequence[Word]) -> StepEffect | None:
    parsed = parse_options([word.text for word in words], BRANCH_OPTIONS)
    options = {name for name, value in parsed.options if value not in (None, False)}
    fixed = not parsed.error and not any(word.dynamic for word in words)
    if options & {'move', 'M'}:
        if fixed and len(parsed.operands) == 1:  # the current branch keeps its commits under a new name
            return StepEffect(BRANCH_PREFIX + parsed.operands[0], True, frozenset({CHANGED_NAME}), parsed.operands[0])
        return StepEffect(UNKNOWN_HEAD, False, frozenset({CHANGED_CONFIG}))
    if parsed.error or options & {'set-upstream-to', 'unset-upstream', 'set-upstream', 'track'}:
        return CONFIG_EFFECT
    created = fixed and parsed.operands and options <= {'quiet', 'force'}
    return StepEffect(branch=parsed.operands[0]) if created else None


def rebase_effect(words: Sequence[Word], directory: str, context: Context) -> StepEffect | None:
    parsed = parse_options([word.text for word in words], REBASE_OPTIONS)
    if set(rebase_actions(parsed)) & {'continue', 'skip', 'abort'}:  # the stopped rebase returns to its branch
        state = stopped_rebase(directory, context)
        return StepEffect(state[1] or UNKNOWN_HEAD) if state is not None and state[0] else None
    dynamic = frozenset(word.text for word in words if word.dynamic)
    return moved_to(parsed.operands[1], dynamic) if len(parsed.operands) > 1 else None


def worktree_effect(texts: Sequence[str]) -> StepEffect | None:
    """git worktree add -b creates a branch."""
    named = [following for option, following in zip(texts, texts[1:]) if option in ('-b', '-B')]
    return StepEffect(branch=named[0]) if texts[:1] == ['add'] and named else None


def sets_other_upstream(texts: Sequence[str]) -> bool:
    """Whether a push records an upstream of another name, under which gh then looks for the branch."""
    records = any(re.match(r'-[A-Za-z]*u|--set-u', text) for text in texts)
    pairs = [text.lstrip('+').split(':', 1) for text in texts if ':' in text]
    return records and any(source != target.removeprefix(BRANCH_PREFIX) for source, target in pairs)


def git_effect(words: Sequence[Word], directory: str, context: Context) -> StepEffect | None:
    layout = git_layout(words)
    if layout.index is None:
        return UNKNOWN_EFFECT if layout.unknown else None
    name, arguments = words[layout.index].text, words[layout.index + 1:]
    texts = [word.text for word in arguments]
    if words[layout.index].dynamic or name not in GIT_BUILTINS:
        return UNKNOWN_EFFECT
    if name in ('checkout', 'switch'):
        return switch_effect(name, arguments, directory, context)
    if name == 'rebase':
        return rebase_effect(arguments, directory, context)
    if reading_git(name, texts):
        return None
    if name == 'branch':
        return branch_effect(arguments)
    if name == 'worktree':
        return worktree_effect(texts)
    if name == 'config':
        return None if any(text.startswith('user.') for text in texts) else CONFIG_EFFECT
    if name == 'remote':
        return None if operands_of(texts)[:1] in (['update'], ['prune']) else CONFIG_EFFECT
    if name == 'tag':
        return StepEffect(changed=frozenset({CHANGED_TAGS}))
    if name == 'push':
        return StepEffect(changed=frozenset({CHANGED_UPSTREAM})) if sets_other_upstream(texts) else None
    if name in ('fetch', 'pull') and any(text.startswith('--set-u') for text in texts):
        return CONFIG_EFFECT
    moves = name == 'bisect' or name == 'symbolic-ref' and len(operands_of(texts)) > 1
    return StepEffect(UNKNOWN_HEAD, False) if moves or name == 'stash' and texts[:1] == ['branch'] else None


# The commands gh itself has; any other name is an extension or alias with unknown effects.
GH_COMMANDS = frozenset((
    'accessibility agent-task alias api attestation auth browse cache co codespace completion config copilot '
    'extension gist gpg-key help issue label licenses org pr preview project release repo ruleset run search secret '
    'skill ssh-key status variable version workflow').split())
# Pull-request commands that change which one gh finds for a branch.
OPEN_PULL_VERBS = frozenset({'create', 'new', 'reopen', 'close', 'revert', 'merge'})
PULL_ENDPOINT = re.compile(r'(^|/)pulls(/[^/]+)?/?$')


def gh_api_effect(words: Sequence[Word]) -> StepEffect | None:
    if harmless_api(words):
        return None
    texts = [unquoted(word.text).lower() for word in words]
    if any('base' in text or text.startswith('--input') for text in texts):
        return PULL_EFFECT
    pulls = any(PULL_ENDPOINT.search(text) or 'pullrequest' in text for text in texts)
    return OPEN_PULLS_EFFECT if pulls else None


PR_CREATE_OPTIONS = (
    *(OptionSpec(name, letter, 'required', negatable=False) for name, letter in (
        ('assignee', 'a'), ('base', 'B'), ('body', 'b'), ('body-file', 'F'), ('head', 'H'), ('label', 'l'),
        ('milestone', 'm'), ('project', 'p'), ('recover', None), ('reviewer', 'r'), ('repo', 'R'), ('template', 'T'),
        ('title', 't'))),
    *(OptionSpec(name, letter, negatable=False) for name, letter in (
        ('draft', 'd'), ('dry-run', None), ('editor', 'e'), ('fill', 'f'), ('fill-first', None),
        ('fill-verbose', None), ('no-maintainer-edit', None), ('web', 'w'))))


def splits(word: Word) -> bool:
    """Whether an expansion outside quotes may turn the word into several arguments."""
    if not word.dynamic or word.form is not None or word.text[:1] == word.text[-1:] == '"':
        return False
    return dynamic_text(re.sub(r'"[^"]*"', '', word.text))


def new_pull(words: Sequence[Word]) -> NewPull | None:
    """The pull request `gh pr create` opens, or None when its repository, base or head is unclear."""
    parsed = parse_options([word.text for word in words], PR_CREATE_OPTIONS)
    options = [parsed.last(name) for name in ('repo', 'recover', 'web', 'base', 'head')]
    if parsed.error or len(parsed.operands) != 2 or any(splits(word) for word in words) or options[:3] != [None] * 3:
        return None
    base, head = (value if isinstance(value, str) else None for value in options[3:])
    if any(value is not None and (not value or dynamic_text(value) or ':' in value) for value in (base, head)):
        return None
    return NewPull(base, None if head is None else BRANCH_PREFIX + head)


def gh_effect(words: Sequence[Word]) -> StepEffect | None:
    command, texts = gh_command(words), [word.text for word in words]
    if command in (('pr', 'create'), ('pr', 'new')):
        pull = new_pull(words)
        return OPEN_PULLS_EFFECT if pull is None else StepEffect(pull=pull)
    if command and command[0] not in GH_COMMANDS or command == ('extension', 'exec'):
        return UNKNOWN_EFFECT
    if command == ('pr', 'checkout') or command[:1] == ('co',):
        return StepEffect(UNKNOWN_HEAD)
    if command == ('issue', 'develop'):
        return StepEffect(UNKNOWN_HEAD, False)
    if command == ('pr', 'edit'):
        return PULL_EFFECT if any(text.startswith(('--base', '-B', '$')) for text in texts) else None
    if command[:1] == ('pr',) and command[1:2] and command[1] in OPEN_PULL_VERBS:
        deletes = any(re.match(r'--delete|-[a-zA-Z]*d', text) for text in texts)
        moved = MERGED_BASE if command[1] == 'merge' else UNKNOWN_HEAD
        return replace(OPEN_PULLS_EFFECT, head=moved if deletes and command[1] in ('merge', 'close') else None,
                       certain=False)
    if command[:1] == ('repo',):
        return None if command in GH_READS else PULL_EFFECT
    return gh_api_effect(words) if command[:1] == ('api',) else None


@dataclass(frozen=True)
class Earlier:
    """The branches that may be checked out when an invocation runs (None is the one checked
    out now), the kinds of state changed before it, and the directories, files and branches
    created before it."""
    heads: tuple[str | None, ...]
    changed: frozenset[str]
    directories: tuple[str, ...]
    files: tuple[str, ...]
    branches: tuple[str, ...]
    pulls: tuple[NewPull, ...]
    trail: FileTrail


# Programs that write nothing by themselves, and those that change only the paths they name.
STILL_PROGRAMS = DATA_PROGRAMS - {'less', 'more', 'man', 'file'} | {
    'cd', 'pushd', 'popd', 'true', 'false', ':', 'sleep', 'pwd', 'date', 'basename', 'dirname', 'cut', 'tr', 'jq',
    'set', 'export'}
NAMING_PROGRAMS = frozenset({'touch', 'mkdir', 'chmod', 'rm', 'cp', 'mv', 'tee'})
# Options of these programs that neither name another file nor run a program.
PLAIN_OPTIONS = {'cp': re.compile(r'-[HLPRafinprvx]+'), 'mv': re.compile(r'-[finv]+'),
                 'tee': re.compile(r'-[ai]+|--append'), 'rg': re.compile(r'(?!--pre|--hostname-bin)-.*')}
# Statements after which text shown by a later command may also go elsewhere.
REDIRECTING_BUILTINS = frozenset({'exec', 'eval', 'source', '.', 'builtin', 'trap', 'alias', 'enable'})
STILL_GIT = frozenset({'add', 'stage', 'commit', 'push', 'fetch', 'branch', 'tag', 'config', 'rm'})
SHELL_PATTERN = re.compile(r'[*?\[{~]')
FILE_ON_DISK = '\x00disk'


def shown_text(step: Step, words: Sequence[Word]) -> str | None:
    """What a command writes to standard output, when its text shows it."""
    program, operands = base_name(words[0]), [word.text for word in words[1:]]
    if any(word.dynamic for word in words):
        return None
    if program == 'cat' and operands in ([], ['-']):
        return None if step.stdin is None or step.stdin.dynamic else step.stdin.text
    if any(SHELL_PATTERN.search(text) for text in operands) or operands[:1] and operands[0].startswith('-'):
        return None
    if program == 'echo':
        return None if any('\\' in text for text in operands) else ' '.join(operands) + '\n'
    if program == 'printf' and len(operands) == 1:
        text = operands[0].replace('\\n', '\n')
        return None if '%' in text or '\\' in text else text
    return None


class FileTrail:
    """What earlier parts of a command do to files, step after step: the possible texts of written
    files, the files they certainly make, whether every other file is as it is on disk, whether no
    unknown program may have made a directory, whether HEAD still names the same commit, and
    whether anything was pushed."""

    def __init__(self: FileTrail) -> None:
        self.written: dict[str, list[str | None]] = {}
        self.untouched = self.no_directories = self.same_commit = True
        self.pushed = self.unreadable = False
        self.files: list[str] = []

    def follow(self: FileTrail, step: Step, words: Sequence[Word], sure: bool, carried: bool) -> None:
        """``carried`` marks a command behind a runner, which may add names or run it elsewhere."""
        program = base_name(words[0])
        self.unreadable |= words[0].dynamic or program in REDIRECTING_BUILTINS
        if carried:
            self.pushed |= program == 'git'
            self.lose()
        elif program == 'git':
            self.follow_git(words[1:])
        elif words[0].dynamic or not self.is_still(program, words):
            self.lose()
        elif program in NAMING_PROGRAMS:
            operands = [os.path.realpath(os.path.join(step.directory, word.text)) for word in words[1:]
                        if not word.text.startswith('-')]
            self.follow_names(step, program, words[1:], operands, sure)
        if step.unsure and (step.outputs or program in NAMING_PROGRAMS):
            self.lose()
            return
        for output in step.outputs:
            self.write(step, output, shown_text(step, words) if len(step.outputs) == 1 else None, sure)

    def is_still(self: FileTrail, program: str, words: Sequence[Word]) -> bool:
        plain = PLAIN_OPTIONS.get(program)
        if plain and any(word.text.startswith('-') and not plain.fullmatch(word.text) for word in words[1:]):
            return False
        if program in NAMING_PROGRAMS:
            return not any(word.dynamic or SHELL_PATTERN.search(word.text) for word in words)
        if program == 'gh':
            command = gh_command(words[1:])
            return command in GH_READS | GH_DISCUSSION | GH_HOUSEKEEPING and command != ('run', 'download')
        return program in STILL_PROGRAMS or program in COMMAND_SHELLS and exact_command_string(words[1:])

    def lose(self: FileTrail) -> None:
        self.written.clear()
        self.files.clear()
        self.untouched = self.no_directories = self.same_commit = False

    def follow_git(self: FileTrail, words: Sequence[Word]) -> None:
        index = git_layout(words).index
        name = '' if index is None or words[index].dynamic else words[index].text
        texts = [] if index is None else [word.text for word in words[index + 1:]]
        if name and reading_git(name, texts) and name != 'fetch' or name in ('add', 'stage'):
            return
        self.same_commit = False
        self.pushed |= name == 'push'
        starts = name in ('switch', 'checkout') and len(texts) == 2 and texts[0] in ('-c', '-b')
        names_file = name == 'config' and any(text.startswith(('-f', '--f')) for text in texts)
        if names_file or name not in STILL_GIT and not starts:
            self.lose()

    def follow_names(self: FileTrail, step: Step, program: str, words: Sequence[Word], operands: Sequence[str],
                     sure: bool) -> None:
        """A program that changes only the files it names, or files below a directory it names."""
        if program == 'tee':
            text = None if step.stdin is None or step.stdin.dynamic else step.stdin.text
            for path in operands:
                self.record(path, text, any(word.text in ('-a', '--append') for word in words), sure)
            return
        for path in operands if program in ('cp', 'mv') else ():
            self.written = {known: texts for known, texts in self.written.items()
                            if not known.startswith(path + os.sep)}
            self.written[path] = [None]
        if program in ('rm', 'mv'):
            self.files = [known for known in self.files
                          if not any(known == path or known.startswith(path + os.sep) for path in operands)]

    def write(self: FileTrail, step: Step, output: Output, text: str | None, sure: bool) -> None:
        if output.target.dynamic or SHELL_PATTERN.search(output.target.text):
            self.lose()
            return
        plain = output.operator in ('>', '>|', '>>') and output.descriptor in ('', '1')
        path = os.path.realpath(os.path.join(step.directory, output.target.text))
        self.record(path, text if plain else None, output.operator in ('>>', '&>>'), sure)

    def record(self: FileTrail, path: str, text: str | None, appends: bool, sure: bool) -> None:
        """One write. A write that may not have happened leaves the earlier texts possible, and one
        that fails on a directory leaves no file."""
        before = self.texts(path)
        after = [text]
        if appends:
            known = [(self.disk_text(path, '') if old == FILE_ON_DISK else old) for old in before]
            after = [None if text is None or old is None else old + text for old in known]
        self.written[path] = after if sure else [*before, *after]
        if sure or self.no_directories:
            self.files.append(path)

    def texts(self: FileTrail, path: str) -> list[str | None]:
        if self.unreadable:
            return [None]
        if path in self.written:
            return self.written[path]
        parents = [known for known, texts in self.written.items() if path.startswith(known + os.sep)]
        return [FILE_ON_DISK] if self.untouched and not parents else [None]

    def disk_text(self: FileTrail, path: str, missing: str | None) -> str | None:
        return read_message_file(path) if os.path.lexists(path) else missing

    def text(self: FileTrail, path: str) -> str | None:
        """Every text the file may hold when it is read, joined; None when one of them is unknown."""
        known = self.texts(os.path.realpath(path))
        missing = '' if len(known) > 1 else None
        found = [self.disk_text(path, missing) if text == FILE_ON_DISK else text for text in known]
        return None if any(text is None for text in found) else '\n\n'.join(text for text in found if text)

    def copies_file(self: FileTrail, step: Step, words: Sequence[Word]) -> list[str]:
        """The destination of a two-operand cp or mv of one regular file to a path that no directory
        occupies now or after any earlier part."""
        if any(word.dynamic or SHELL_PATTERN.search(word.text) for word in words) or not self.no_directories:
            return []
        options = [word.text for word in words[1:] if word.text.startswith('-')]
        operands = [word.text for word in words[1:] if not word.text.startswith('-')]
        if len(operands) != 2 or operands[1].endswith('/'):
            return []
        if any(not re.fullmatch(r'-[fnpv]+', text) for text in options):
            return []
        source, target = (os.path.normpath(os.path.join(step.directory, text)) for text in operands)
        return [target] if os.path.isfile(source) and not os.path.isdir(target) else []


def made_paths(step: Step, words: Sequence[Word], trail: FileTrail) -> tuple[list[str], list[str]]:
    """The directories and files a command certainly makes, among those its words name."""
    program = base_name(words[0])
    if program == 'git' and words[1:2] and words[1].text == 'mv':
        words = words[1:]
        program = 'mv'
    copied = trail.copies_file(step, words) if program in ('cp', 'mv') else []
    paths = [os.path.normpath(os.path.join(step.directory, word.text)) for word in words[1:]
             if not word.dynamic and not word.text.startswith('-')]
    if program == 'mkdir':
        return paths, []
    if program == 'touch':
        return [], paths
    if program == 'git' and [word.text for word in words[1:2]] == ['clone']:
        program, paths = 'clone', paths[1:]
    if program == 'clone':
        return paths[1:], []
    if program in ('cp', 'mv', 'rsync') and any(os.path.isdir(path) for path in paths[:-1]):
        return paths[-1:], []
    return [], copied


def previous_head(location: tuple[str, str], context: Context) -> str:
    """The branch `git switch -` returns to, as the repository records it now."""
    result = read_git(['rev-parse', '--symbolic-full-name', '@{-1}'], location[0], context.environ)
    name = result.stdout.strip()
    return name if result.returncode == 0 and name.startswith(BRANCH_PREFIX) else UNKNOWN_HEAD


class HeadTrail:
    """The branches that may be checked out, and those `-` may return to, step after step."""

    def __init__(self: HeadTrail, location: tuple[str, str], context: Context) -> None:
        self.location, self.context = location, context
        self.heads: list[str | None] = [None]
        self.previous: list[str | None] | None = None

    def move(self: HeadTrail, head: str, sure: bool, switched: bool) -> None:
        """Only a checkout or switch records where it came from; after any other move the
        previous branch is unknown."""
        known: list[str | None] = (self.previous if self.previous is not None
                                   else [previous_head(self.location, self.context)])
        reached = known if head == PREVIOUS_HEAD else [head]
        left = self.heads if switched else [UNKNOWN_HEAD]
        self.previous = left if sure else [*known, *left]
        self.heads = list(reached) if sure else [*self.heads, *reached]


def hidden_pull_changes(words: Sequence[Word], fed: bool) -> frozenset[str]:
    """What a command may do to pull requests in text it runs when it is not itself git or gh, or
    with arguments that standard input adds."""
    text = ' '.join(word.text for word in words)
    program = base_name(words[0])
    if program in DATA_PROGRAMS or program == 'gh' and not fed:
        return frozenset()
    if re.search(r'\bgh\b.*\bpr\b.*\bedit\b', text):
        return PULL_EFFECT.changed
    return OPEN_PULLS_EFFECT.changed if re.search(r'\bgh\b.*\bpr\b.*\b(create|new)\b', text) else frozenset()


def earlier_effects(found: Found, location: tuple[str, str], context: Context) -> Earlier:
    """Follow the git and gh commands before this one that act on the same repository. A branch
    change counts as done only when `&&` alone joins it to the invocation; otherwise the
    earlier branch stays possible too."""
    trail, written = HeadTrail(location, context), FileTrail()
    changed: set[str] = set()
    pulls: list[NewPull] = []
    directories: list[str] = []
    branches: list[str] = []
    for step in found.earlier:
        start, fed = carried_command(step.words)
        words = step.words[start:] or step.words
        sure = step.chain == found.chain and not step.optional
        if start:
            written.lose()
        made = made_paths(step, words, written)
        written.follow(step, words, sure and not fed, start > 0)
        directories += made[0]
        written.files += made[1]  # a later unknown program ends this knowledge too
        program = base_name(words[0])
        changed |= hidden_pull_changes(words, fed)
        if program not in ('git', 'gh') or words[0].dynamic:
            continue
        directory = effective_directory(Found(program, words[1:], (), step.directory, (), None))
        if not os.path.isdir(directory):
            continue
        effect = git_effect(words[1:], directory, context) if program == 'git' else gh_effect(words[1:])
        other = read_repository(directory, context.environ) if effect is not None else None
        if effect is None or other is None or other[1] != location[1]:
            continue
        changed |= effect.changed
        if not step.optional:
            branches += [name for name in (effect.branch, (effect.head or '').removeprefix(BRANCH_PREFIX)) if name]
        if effect.pull is not None:
            head = effect.pull.head or (trail.heads[0] if len(trail.heads) == 1 else UNKNOWN_HEAD)
            redirected = any(assignment_name(word) in GH_REDIRECTS for word in step.environment)
            pulls.append(replace(effect.pull, head=UNKNOWN_HEAD if redirected or other[0] != location[0] else head))
        if effect.head is not None and other[0] == location[0]:
            subcommand = git_layout(words[1:]).index if program == 'git' else None
            switched = subcommand is not None and words[1 + subcommand].text in ('checkout', 'switch')
            trail.move(effect.head, sure and effect.certain, switched)
    return Earlier(tuple(dict.fromkeys(trail.heads)), frozenset(changed), tuple(directories),
                   tuple(written.files), tuple(branches), tuple(pulls), written)


def with_current_branch(invocation: Invocation, found: Found, stays: bool, context: Context) -> Invocation:
    """A push argument that is exactly a substitution of the current branch name stands for that
    name, and so does a variable assigned from it when the branch stays the same all along. The
    shell reads it in its own directory, so a push into another one keeps it unread, as does a
    branch that is detached or unknown."""
    if invocation.program != 'git' or invocation.subcommand != 'push' or invocation.directory != found.directory:
        return invocation
    held = {name for name, value in found.known if stays and value.branch and value.directory == found.directory}
    replaced = {word.text for word in invocation.words
                if word.dynamic and (CURRENT_BRANCH_TEXT.fullmatch(word.text) or variable_name(word) in held)}
    if not replaced:
        return invocation
    branch = current_branch(invocation, context)
    if not branch:
        return invocation
    name = Word(branch.removeprefix(BRANCH_PREFIX))
    return replace(invocation, words=tuple(name if word.text in replaced else word for word in invocation.words))


SILENT_EDITORS = frozenset({'true', ':', 'cat', '/bin/true', '/usr/bin/true', '/bin/cat'})


def without_silent_editor(invocation: Invocation) -> Invocation:
    """Drop an editor setting that names a program which changes nothing: it only keeps git from
    opening an editor."""
    def silent(word: Word, names: tuple[str, ...]) -> bool:
        name, _, value = word.text.partition('=')
        return not word.dynamic and name.lower() in names and value in SILENT_EDITORS

    if invocation.program != 'git':
        return invocation
    environment = tuple(word for word in invocation.environment
                        if not silent(word, ('git_editor', 'git_sequence_editor')))
    words, end = invocation.words, invocation.layout.globals_end
    index = 0
    while index + 1 < end:
        if words[index].text == '-c' and silent(words[index + 1], ('core.editor', 'sequence.editor')):
            words, end = (*words[:index], *words[index + 2:]), end - 2
        else:
            index += 2 if words[index].text in GLOBAL_VALUE_OPTIONS else 1
    return replace(invocation, environment=environment, words=words)


def names_remote_and_branch(invocation: Invocation) -> bool:
    """A push whose remote and refspecs are all given reads nothing recorded for its branch."""
    if invocation.program != 'git' or invocation.subcommand != 'push':
        return False
    return all(len(parsed.operands) > 1 for parsed in usable(push_options(invocation)))


def after_earlier_steps(draft: Invocation, found: Found, context: Context) -> list[Invocation]:
    """In a scoped project, one reading of the invocation for every branch it may run on."""
    location = (draft.repository or '', draft.common_dir or '')
    earlier = earlier_effects(found, location, context)
    stale = CHANGED_CONFIG in earlier.changed or (
        CHANGED_NAME in earlier.changed and draft.subcommand == 'push' and not names_remote_and_branch(draft))
    draft = replace(without_silent_editor(draft), state_changed=stale, changed=earlier.changed,
                    created=earlier.directories, touched=earlier.files, branches=earlier.branches,
                    follows=bool(found.earlier), files=earlier.trail, pulls=earlier.pulls)
    stays = earlier.heads == (None,)
    return [with_current_branch(replace(draft, head=head), found, stays, context) for head in earlier.heads]


# Branches of a scoped project.

def remote_names(invocation: Invocation, context: Context) -> list[str]:
    listing = read_git(['config', '-z', '--list'], invocation.directory, context.environ)
    keys = parse_config(listing.stdout) if listing.returncode == 0 else {}
    return [key[len('remote.'):-len('.url')] for key in keys if key.startswith('remote.') and key.endswith('.url')]


def shared_branches(remote: str | None, invocation: Invocation, context: Context) -> tuple[str, ...] | None:
    """main, master and the default branch of the pushed remote, or of every remote for a local
    operation. None when the pushed remote, origin, or every remote has no known default."""
    names = [remote] if remote is not None else remote_names(invocation, context)
    defaults = {name: remote_default_branch(name, invocation, context) for name in names}
    known = [default for default in defaults.values() if default is not None]
    if names and (not known or defaults.get('origin', '') is None):
        return None
    return (*SHARED_DEFAULTS, *known)


def own_branch(ref: str | None, invocation: Invocation, context: Context, remote: str | None = None,
               fold: bool = False) -> bool:
    """In a project with a production scope, a branch that is neither production nor shared. An
    unknown remote default branch makes every branch shared; fold compares without case."""
    scope = production_scope(invocation.directory, context.environ)
    if scope is None or not ref or not ref.startswith(BRANCH_PREFIX):
        return False
    shared = shared_branches(remote, invocation, context)
    if shared is None:
        return False
    patterns = (*scope.branches, *shared)
    if fold:
        return not is_protected(ref.lower(), [pattern.lower() for pattern in patterns])
    return not is_protected(ref, patterns)


def own_destinations(view: PushView) -> bool:
    refs = [spec.destination for spec in view.plan.refspecs]
    return bool(refs) and all(own_branch(ref, view.invocation, view.context, view.plan.remote) for ref in refs)


# Hosts that deploy what is pushed, and ordinary Git hosts, where a repository name is no evidence.
DEPLOY_HOST = re.compile(r'(?i)(^|\.)(heroku|gigalixir|scalingo|clever-cloud|azurewebsites)\.(com|net)$')
GIT_HOST = re.compile(r'(?i)(^|[.-])(github|gitlab|bitbucket|gitea|forgejo|codeberg|azure)([.-]|$)|^git\.sr\.ht$')
REMOTE_ADDRESS = re.compile(r'(?:[A-Za-z][A-Za-z0-9+.-]*://([^/]*)|((?:[^@/:]*@)?[^:/]+):)(.*)', re.DOTALL)


def production_remote(remote: str, scope: ProductionScope, invocation: Invocation, context: Context) -> bool:
    """Whether a push remote is production by its name, by a configured target in its address, or
    by its server. A repository path counts only for a remote other than origin and upstream on
    a server that is no known Git host, and on Dokku, where it names the deployed application."""
    if names_production(remote, scope) and '/' not in remote and ':' not in remote:
        return True
    result = read_git(['remote', 'get-url', '--push', '--all', remote], invocation.directory, context.environ)
    for url in result.stdout.split('\n') if result.returncode == 0 else [remote]:
        match = REMOTE_ADDRESS.fullmatch(url)
        server, path = ((match[1] or match[2] or '', match[3]) if match else ('', url))
        host = re.sub(r':\d*$', '', server.rpartition('@')[2])
        if DEPLOY_HOST.search(host) or any(target.lower() in url.lower() for target in scope.targets):
            return True
        if PRODUCTION_EVIDENCE.search(server) and not GIT_HOST.search(host):
            return True
        judged = remote not in ('origin', 'upstream') and not GIT_HOST.search(host) or server.startswith('dokku@')
        if judged and PRODUCTION_EVIDENCE.search(path):
            return True
    return False


def development_default(invocation: Invocation, context: Context) -> bool:
    """Whether the default branch, where older gh releases return after a merge, is known to be
    outside production."""
    scope = production_scope(invocation.directory, context.environ)
    default = remote_default_branch('origin', invocation, context)
    return scope is not None and default is not None and not is_protected(BRANCH_PREFIX + default, scope.branches)


def moves_production(parsed: ParsedOptions, branch: str, patterns: Sequence[str], invocation: Invocation,
                     context: Context) -> bool:
    """Whether a rebase that updates refs replays a commit some production branch points to."""
    choice = parsed.last('update-refs')
    if choice is False or choice is None and not updates_refs(invocation, context):
        return False
    upstream = [f'--no-merged={parsed.operands[0]}'] if parsed.operands else []
    result = read_git(['for-each-ref', '--format=%(refname)', f'--merged={branch}', *upstream, BRANCH_PREFIX],
                      invocation.directory, context.environ)
    return result.returncode != 0 or any(is_protected(ref, patterns) for ref in result.stdout.split('\n'))


def scoped_rebase(parsed: ParsedOptions, request: ReplayRequest, invocation: Invocation,
                  context: Context) -> Decision | None:
    """R26: only a rebase that rewrites a production branch asks. The rebased branch is the second
    operand, the branch of the stopped rebase, or the current one."""
    command = parsed.last('exec')
    if isinstance(command, str) and not harmless_shell_string(Word(command, command.startswith('"')), context, 0):
        return denial(UNSUPPORTED, 'R26')
    if request.action is not None:
        branch = request.rebase_head
    elif len(parsed.operands) > 1:
        branch = BRANCH_PREFIX + parsed.operands[1].removeprefix(BRANCH_PREFIX)
    else:
        branch = current_branch(invocation, context)
    patterns = local_protection(invocation, context, 'R26')
    if isinstance(patterns, Decision):
        return patterns
    asks = branch is None or is_protected(branch, patterns)
    if not asks and request.action is None:
        asks = moves_production(parsed, branch or 'HEAD', patterns, invocation, context)
    return asking('rebase-outside-restack', 'R26') if asks else None


def scoped_dynamic(invocation: Invocation, context: Context) -> Decision | None:
    """For a governed command whose only unverifiable part is an argument: not_applicable lets the
    remaining rules decide, None keeps the denial."""
    layout = invocation.layout
    fixed_words = (*invocation.environment, *invocation.words[:layout.globals_end])
    if invocation.alias or layout.unknown or any(word.dynamic for word in fixed_words):
        return None
    if not invocation.governed or not scoped(invocation, context):
        return None
    if invocation.program == 'gh':
        return NOT_APPLICABLE
    if unsupported_global_options(invocation.words[:layout.globals_end]):
        return None
    dynamic = {word.text for word in invocation.arguments if word.dynamic}
    if invocation.subcommand == 'rebase':
        return None if dynamic & set(parse_options(invocation.argv, REBASE_OPTIONS).operands[1:]) else NOT_APPLICABLE
    if invocation.subcommand == 'merge':
        return NOT_APPLICABLE
    if invocation.subcommand == 'pull':
        return protected_head(invocation, context, 'R28') or ALLOW
    if invocation.subcommand not in ('checkout', 'switch', 'branch'):
        return None
    return None if any(may_force(word.text) for word in invocation.arguments) else ALLOW


FORCING_OPTIONS = ('force', 'force-create', 'delete', 'move', 'copy', 'discard-changes')


def may_force(text: str) -> bool:
    """Whether an option of branch, checkout or switch may force, delete, move or copy, in full or
    shortened as git accepts it."""
    if not text.startswith('--'):
        return re.match(r'-\w*[BCfdDmM]', text) is not None
    name = text[2:].partition('=')[0]
    return bool(name) and any(option.startswith(name) for option in FORCING_OPTIONS)


# Pull-request and API writes.

PR_MERGE_OPTIONS = (
    OptionSpec('body', 'b', 'required'), OptionSpec('body-file', 'F', 'required'),
    OptionSpec('subject', 't', 'required'), OptionSpec('author-email', 'A', 'required'),
    OptionSpec('match-head-commit', None, 'required'), OptionSpec('repo', 'R', 'required'),
    OptionSpec('merge', 'm'), OptionSpec('squash', 's'), OptionSpec('rebase', 'r'),
    OptionSpec('delete-branch', 'd'), *flags('auto', 'admin', 'disable-auto', 'help'))
OWN_PLACEHOLDERS = ('{owner}/{repo}', ':owner/:repo')


def read_gh(arguments: Sequence[str], invocation: Invocation, context: Context) -> object:
    """The JSON gh prints, or None. These are the only network reads, made only to decide a merge
    in a scoped project; all of them share one time limit per event."""
    environment = dict(git_environment(context.environ), GH_PROMPT_DISABLED='1', GH_NO_UPDATE_NOTIFIER='1')
    event = context.environ if isinstance(context.environ, EventEnvironment) else EventEnvironment({})
    if event.network <= 0:
        return None
    started = time.monotonic()
    try:
        result = run_read(['gh', *arguments], invocation.directory, environment, event.network)
        return json.loads(result.stdout) if result.returncode == 0 else None
    except (GitReadTimeout, OSError, ValueError):
        return None
    finally:
        event.network -= time.monotonic() - started


PULL_FIELDS = 'baseRefName,headRefName,url'


def pull_branches(document: object, invocation: Invocation, context: Context) -> tuple[str, str] | None:
    """The base and head branch of one pull request, when it belongs to the repository origin names."""
    if not isinstance(document, dict):
        return None
    base, head, url = (document.get(key) for key in PULL_FIELDS.split(','))
    if not all(isinstance(value, str) and value for value in (base, head, url)):
        return None
    answered = '/'.join(urllib.parse.urlsplit(str(url)).path.split('/')[1:3])
    return (str(base), str(head)) if own_repository(answered, invocation, context) else None


def read_pull(selector: str | None, slug: str | None, invocation: Invocation,
              context: Context) -> tuple[str, str] | None:
    """The base and head branch GitHub reports for a pull request of this repository, else None.
    gh resolves the repository exactly as the merge itself would, and the answer counts only
    when it comes from the repository origin names."""
    words = ['pr', 'view', *([selector] if selector else []), *(['-R', slug] if slug else []), '--json', PULL_FIELDS]
    return pull_branches(read_gh(words, invocation, context), invocation, context)


def github_default_branch(invocation: Invocation, context: Context) -> str | None:
    """The default branch GitHub reports for the repository origin names."""
    document = read_gh(['repo', 'view', '--json', 'defaultBranchRef,url'], invocation, context)
    if not isinstance(document, dict):
        return None
    default, url = document.get('defaultBranchRef'), document.get('url')
    name = default.get('name') if isinstance(default, dict) else None
    if not isinstance(name, str) or not name or not isinstance(url, str):
        return None
    answered = '/'.join(urllib.parse.urlsplit(url).path.split('/')[1:3])
    return name if own_repository(answered, invocation, context) else None


def open_pull_bases(head: str, invocation: Invocation, context: Context) -> list[str] | None:
    """The bases of all open pull requests from a branch; None when GitHub gives no clear answer."""
    words = ['pr', 'list', '--head', head, '--state', 'open', '--json', PULL_FIELDS]
    document = read_gh(words, invocation, context)
    if not isinstance(document, list):
        return None
    found = [pull_branches(item, invocation, context) for item in document]
    return None if any(item is None for item in found) else [item[0] for item in found if item is not None]


def own_repository(slug: str, invocation: Invocation, context: Context) -> bool:
    """Whether owner/name is the repository origin points to."""
    result = read_git(['config', '--get', 'remote.origin.url'], invocation.directory, context.environ)
    match = REPOSITORY_SLUG.search(result.stdout.strip())
    return match is not None and match[1].casefold() == slug.casefold()


def redirected_gh(invocation: Invocation) -> bool:
    """GH_REPO or GH_HOST, set for this command or earlier, selects another repository."""
    return any(name in GH_REDIRECTS for name in (*invocation.assignments, *invocation.inherited))


def merge_decision(selector: str | None, slug: str | None, deletes_head: bool, rule: str, invocation: Invocation,
                   context: Context) -> Decision | None:
    """A merge passes only when GitHub confirms a base of this repository outside production."""
    scope = production_scope(invocation.directory, context.environ)
    numbered = selector is not None and selector.isdigit()
    if selector is None and invocation.head is not None:
        selector = invocation.head.removeprefix(BRANCH_PREFIX)
    unsettled = (state_changed(invocation) or CHANGED_PULL in invocation.changed
                 or not numbered and not {CHANGED_OPEN_PULLS, CHANGED_UPSTREAM}.isdisjoint(invocation.changed)
                 or selector in (UNKNOWN_HEAD, MERGED_BASE))
    if scope is None or unsettled or redirected_gh(invocation):
        return asking(PR_MERGE, rule)
    if invocation.pulls and not numbered:
        passes = slug is None and merges_new_pull(selector, deletes_head, scope, invocation, context)
        return None if passes else asking(PR_MERGE, rule)
    pull = read_pull(selector, slug, invocation, context)
    if pull is None or is_protected(BRANCH_PREFIX + pull[0], scope.branches):
        return asking(PR_MERGE, rule)
    if deletes_head and not own_branch(BRANCH_PREFIX + pull[1], invocation, context, 'origin'):
        return asking(PR_MERGE, rule)
    return None


def merges_new_pull(selector: str | None, deletes_head: bool, scope: ProductionScope, invocation: Invocation,
                    context: Context) -> bool:
    """Whether a merge by branch, after the same command opened a pull request for that branch, can
    only reach a base outside production: the base the new one gets and the base of every pull
    request GitHub already has open for the branch."""
    state = read_push_state(invocation, context)
    current = read_git(['symbolic-ref', '-q', '--short', 'HEAD'], invocation.directory, context.environ).stdout.strip()
    head = selector or current
    if state is None or not head or gh_default_elsewhere(invocation, context):
        return False
    if state.config.get(f'branch.{head}.merge', (BRANCH_PREFIX + head,)) != (BRANCH_PREFIX + head,):
        return False  # gh would look for the branch under its name on the remote
    for pull in invocation.pulls:
        opened = current if pull.head is None else pull.head.removeprefix(BRANCH_PREFIX)
        base = pull.base or setting(state, f'branch.{opened}.gh-merge-base')
        # The clone may record an outdated default branch, so GitHub is asked as well.
        bases = [base] if base else [remote_default_branch('origin', invocation, context),
                                     github_default_branch(invocation, context)]
        if opened != head or any(name is None or is_protected(BRANCH_PREFIX + name, scope.branches) for name in bases):
            return False
    existing = open_pull_bases(head, invocation, context)
    if existing is None or any(is_protected(BRANCH_PREFIX + base, scope.branches) for base in existing):
        return False
    return not deletes_head or own_branch(BRANCH_PREFIX + head, invocation, context, 'origin')


def scoped_pr_merge(invocation: Invocation, context: Context) -> Decision | None:
    parsed = parse_options([word.text for word in invocation.words], PR_MERGE_OPTIONS)
    if parsed.error or parsed.last('admin') is True or len(parsed.operands) > 3:
        return asking(PR_MERGE, 'R29')
    if parsed.last('disable-auto') is True or parsed.last('help') is True:
        return None
    selector = parsed.operands[2] if len(parsed.operands) == 3 else None
    if selector is not None and any(word.dynamic and word.text == selector for word in invocation.words):
        return denial(UNSUPPORTED, 'R29')
    url = PULL_URL.fullmatch(selector) if selector else None
    if selector and (selector.startswith('-') or '://' in selector and url is None):
        return asking(PR_MERGE, 'R29')
    slugs = [value.removeprefix('github.com/') for value in (parsed.last('repo'), url[1] if url else None)
             if isinstance(value, str)]
    if not all(own_repository(slug, invocation, context) for slug in slugs):
        return asking(PR_MERGE, 'R29')
    return merge_decision(url[2] if url else selector, slugs[0] if slugs else None,
                          parsed.last('delete-branch') is True, 'R29', invocation, context)


def unquoted(text: str) -> str:
    return text.replace('"', '').replace("'", '')


def dynamic_text(text: str) -> bool:
    return '$' in text or '`' in text


def scoped_gh_api(invocation: Invocation, context: Context) -> Decision | None:
    """R30 and R32: reads pass; a write passes only when its endpoint is known to stay outside
    production. An unquoted expansion could add options, so it is unsupported; a quoted one is a
    single value."""
    if any(word.dynamic and word.text.startswith(('$', '`')) for word in invocation.arguments):
        return denial(UNSUPPORTED, 'R30')
    call = parse_gh_api(invocation.argv)
    if call is None:
        return denial(UNSUPPORTED)
    method = api_method(call)
    decisions = []
    for endpoint in call.endpoints:
        path = api_path(unquoted(endpoint))
        if GRAPHQL_ENDPOINT.fullmatch(path):
            decisions.append(scoped_graphql(call))
        elif method not in ('GET', 'HEAD'):
            decisions.append(api_write(path, call, invocation, context))
    found = [decision for decision in decisions if decision is not None]
    return combine(found) if found else None


def api_fields(call: GhApiCall) -> dict[str, str]:
    """The body fields. With --input the file is the body and fields go to the address, so none count."""
    if any(name == 'input' for name, _ in call.values):
        return {}
    pairs = [unquoted(value).partition('=') for name, value in call.values if name in ('field', 'raw-field')]
    return {key: value for key, _, value in pairs}


# GraphQL mutations that only discuss, label or edit issues and pull requests.
FREE_MUTATIONS = frozenset(name.lower() for name in (
    'addComment', 'updateIssueComment', 'deleteIssueComment', 'minimizeComment', 'unminimizeComment',
    'addReaction', 'removeReaction', 'addPullRequestReview', 'updatePullRequestReview',
    'submitPullRequestReview', 'dismissPullRequestReview', 'deletePullRequestReview',
    'addPullRequestReviewComment', 'updatePullRequestReviewComment', 'deletePullRequestReviewComment',
    'addPullRequestReviewThread', 'addPullRequestReviewThreadReply', 'resolveReviewThread',
    'unresolveReviewThread', 'requestReviews', 'createIssue', 'updateIssue', 'closeIssue', 'reopenIssue',
    'createPullRequest', 'updatePullRequest', 'closePullRequest', 'reopenPullRequest',
    'markPullRequestReadyForReview', 'convertPullRequestToDraft', 'addLabelsToLabelable',
    'removeLabelsFromLabelable', 'clearLabelsFromLabelable', 'addAssigneesToAssignable',
    'removeAssigneesFromAssignable', '__typename'))
GRAPHQL_TOKEN = re.compile(r'[_A-Za-z][_0-9A-Za-z]*|[(){}:]')


def mutation_fields(document: str) -> list[str]:
    """The top-level field names of a mutation, aliases resolved."""
    braces = parentheses = 0
    fields: list[str] = []
    alias = False
    for token in GRAPHQL_TOKEN.findall(document):
        braces += (token == '{') - (token == '}')
        parentheses += (token == '(') - (token == ')')
        if token in '(){}' or braces != 1 or parentheses:
            continue
        if token == ':':
            alias = True
        elif alias and fields:
            fields[-1], alias = token.lower(), False
        else:
            fields.append(token.lower())
    return fields


def graphql_document(call: GhApiCall, query: str) -> str:
    """The query without strings and comments; a shell-quoted value has lost its quotes."""
    literal = next((value.partition('=')[2] for name, value in call.values
                    if name in ('field', 'raw-field') and value.startswith('query=')), '"')
    return GRAPHQL_INERT_TEXT.sub(' ', query if literal.startswith(('"', "'")) else literal)


def scoped_graphql(call: GhApiCall) -> Decision | None:
    query = api_fields(call).get('query', '')
    if query.startswith(('$', '`', '@')):
        return denial(UNSUPPORTED, 'R30')
    decision = graphql_decision(call)
    if decision is not None:
        return decision
    document = graphql_document(call, query)
    if 'mutation' not in GRAPHQL_NAME.findall(document):
        return None
    fields = mutation_fields(document[document.index('mutation'):])
    return None if fields and set(fields) <= FREE_MUTATIONS else asking(PRODUCTION_TARGET, 'R32')


API_RESOURCES = frozenset({'issues', 'pulls', 'comments', 'labels', 'commits', 'git', 'contents', 'merges',
                           'branches', 'actions', 'deployments', 'environments', 'rulesets'})


def api_target(path: str) -> tuple[str | None, list[str]] | None:
    """The owner/name (None when an expansion hides it) and the segments below it; None for a
    path outside /repos. One expansion may hold both owner and name."""
    parts = path.strip('/').split('/')
    if parts[0] != 'repos' or len(parts) < 2:
        return None
    if dynamic_text(parts[1]) and len(parts) > 2 and parts[2] in API_RESOURCES:
        return None, parts[2:]
    slug = '/'.join(parts[1:3])
    return (None if dynamic_text(slug) else slug), parts[3:]


def api_write(path: str, call: GhApiCall, invocation: Invocation, context: Context) -> Decision | None:
    """One write to a REST path: discussion, pull requests, own refs and files on a branch outside
    production pass, a merge follows its base, and every other write asks."""
    target = api_target(path)
    if target is None:
        return asking(PRODUCTION_TARGET, 'R32')
    slug, tail = target
    fields = api_fields(call)
    own = slug is not None and own_api_repository(slug, invocation, context)
    if tail and dynamic_text(tail[0]):
        return denial(UNSUPPORTED, 'R30')
    if tail == ['merges']:
        return None if own and api_branch(fields.get('base'), invocation, context) else asking(PR_MERGE, 'R30')
    if tail[:1] == ['pulls'] and len(tail) > 2:
        return api_pull_write(slug, tail, own, invocation, context)
    if tail[:1] in (['issues'], ['pulls'], ['labels'], ['comments']):
        return None
    if tail[:1] == ['commits'] and tail[2:] == ['comments']:
        return None
    if tail[:2] in (['git', 'refs'], ['git', 'ref']):
        if own and dynamic_text('/'.join(tail[2:])):
            return denial(UNSUPPORTED, 'R30')
        allowed = own and own_api_ref('/'.join(tail[2:]), fields, invocation, context)
    elif tail[:1] == ['contents']:
        allowed = own and api_branch(fields.get('branch'), invocation, context)
    elif tail[-1:] == ['dispatches']:
        scope = production_scope(invocation.directory, context.environ)
        hidden = any(name == 'input' for name, _ in call.values)
        allowed = scope is not None and not hidden and not names_production(' '.join(invocation.argv), scope)
    else:
        allowed = False
    return None if allowed else asking(PRODUCTION_TARGET, 'R32')


def api_pull_write(slug: str | None, tail: Sequence[str], own: bool, invocation: Invocation,
                   context: Context) -> Decision | None:
    """A write below one pull request: its merge follows the base, and update-branch asks."""
    action = tail[2]
    if dynamic_text(action) or action == 'merge' and own and not tail[1].isdigit():
        return denial(UNSUPPORTED, 'R30')
    if action == 'merge':
        named = None if slug in OWN_PLACEHOLDERS else slug
        return merge_decision(tail[1], named, False, 'R30', invocation, context) if own else asking(PR_MERGE, 'R30')
    return asking(PRODUCTION_TARGET, 'R32') if action == 'update-branch' else None


def own_api_repository(slug: str, invocation: Invocation, context: Context) -> bool:
    if redirected_gh(invocation) or state_changed(invocation):
        return False
    if slug not in OWN_PLACEHOLDERS:
        return own_repository(slug, invocation, context)
    return not gh_default_elsewhere(invocation, context)


def gh_default_elsewhere(invocation: Invocation, context: Context) -> bool:
    """Whether gh resolves its default repository through another remote than origin: a remote
    recorded by gh repo set-default, or upstream, github or another remote gh prefers."""
    listing = read_git(['config', '-z', '--list'], invocation.directory, context.environ)
    config = parse_config(listing.stdout) if listing.returncode == 0 else {}
    recorded = [key for key in config if key.startswith('remote.') and key.endswith('.gh-resolved')]
    if recorded:
        return recorded != ['remote.origin.gh-resolved'] or config[recorded[0]][-1] != 'base'
    return any(f'remote.{name}.url' in config for name in ('upstream', 'github'))


def api_branch(name: str | None, invocation: Invocation, context: Context) -> bool:
    """A literal branch outside production; a missing name is not verified."""
    scope = production_scope(invocation.directory, context.environ)
    if scope is None or not name or dynamic_text(name) or name.startswith('@'):
        return False
    return not is_protected(BRANCH_PREFIX + name.removeprefix(BRANCH_PREFIX), scope.branches)


def own_api_ref(name: str, fields: Mapping[str, str], invocation: Invocation, context: Context) -> bool:
    """Creating a branch outside production, or changing the caller's own branch. The normalized
    path is lower case, so its branch is compared without case."""
    if name:
        return name.startswith('heads/') and own_branch('refs/' + name, invocation, context, 'origin', fold=True)
    ref = fields.get('ref', '')
    return ref.startswith(BRANCH_PREFIX) and api_branch(ref, invocation, context)


# Deployments and databases.

PRODUCTION_EVIDENCE = re.compile(r'(?i)(?<![a-z0-9])prod(?:uction)?(?:db)?(?![a-z])')
PACKAGE_ALIASES = {'@railway/cli': 'railway'}
# Runners whose program follows directly, and those whose program follows one of these verbs.
DIRECT_RUNNERS = frozenset({
    'npx', 'pnpx', 'bunx', 'uvx', 'yarn', 'pnpm', 'bun', 'corepack', 'sudo', 'doas', 'env', 'nice', 'ionice',
    'timeout', 'nohup', 'command', 'exec', 'time', 'stdbuf', 'setsid', 'watch', 'xargs', 'dotenv'})
EXEC_VERBS: dict[str, frozenset[str]] = {
    'npm': frozenset({'exec', 'x'}), 'pnpm': frozenset({'exec', 'dlx', 'x'}),
    'yarn': frozenset({'exec', 'dlx', 'run'}), 'bun': frozenset({'x', 'run'}), 'uv': frozenset({'run'}),
    'poetry': frozenset({'run'}), 'pipenv': frozenset({'run'}), 'pipx': frozenset({'run'}),
    'docker': frozenset({'exec', 'run'}), 'docker-compose': frozenset({'exec', 'run'}),
    'mise': frozenset({'exec', 'x'}), 'doppler': frozenset({'run'}), 'op': frozenset({'run'}),
    'infisical': frozenset({'run'}), 'aws-vault': frozenset({'exec'}), 'direnv': frozenset({'exec'})}
# Their verb is followed by a container, profile or directory before the program.
NAMING_RUNNERS = frozenset({'docker', 'docker-compose', 'aws-vault', 'direnv'})
# Verbs that only read or stay local, alone or with their next word; for railway every other
# verb changes or enters the linked environment.
READ_VERBS: dict[str, frozenset[str]] = {
    'alembic': frozenset({'current', 'history', 'heads', 'show', 'check', 'branches', 'revision'}),
    'railway': frozenset({'status', 'logs', 'list', 'whoami', 'link', 'unlink', 'login', 'logout', 'init', 'open',
                          'docs', 'help', 'completion', 'upgrade', 'variables', 'domain', 'service list',
                          'environment list'}),
    'vercel': frozenset({'ls', 'list', 'logs', 'inspect', 'whoami', 'login', 'logout', 'link', 'help', 'build',
                         'dev', 'pull', 'env ls', 'env list', 'env pull', 'domains ls', 'alias ls', 'project ls'}),
    'kubectl': frozenset({'get', 'describe', 'logs', 'version', 'explain', 'top', 'config', 'diff'}),
    'terraform': frozenset({'plan', 'validate', 'fmt', 'show', 'output', 'version', 'init', 'providers', 'graph',
                            'state list', 'state show', 'workspace list', 'workspace show'}),
    'heroku': frozenset({'logs', 'ps', 'releases', 'config', 'status', 'apps', 'info', 'login', 'whoami',
                         'pg:info', 'config:get'}),
    'flyctl': frozenset({'status', 'logs', 'version', 'releases', 'apps list', 'secrets list', 'auth'}),
    'netlify': frozenset({'status', 'dev', 'build', 'login', 'link', 'env:list', 'sites:list', 'logs'}),
    'supabase': frozenset({'status', 'init', 'start', 'stop', 'login', 'link', 'gen', 'projects list', 'db diff',
                           'migration list', 'migration new'}),
    'wrangler': frozenset({'dev', 'tail', 'whoami', 'login', 'types', 'deployments list', 'secret list'}),
    'prisma': frozenset({'generate', 'format', 'validate', 'version', 'init', 'migrate status', 'migrate diff'}),
    'neonctl': frozenset({'projects list', 'branches list', 'me', 'auth'}),
}
READ_VERBS['fly'] = READ_VERBS['flyctl']
PROMOTING_VERBS = {'vercel': frozenset({'promote', 'rollback'}), 'terraform': frozenset({'apply', 'destroy'})}
VARIABLE_WRITES = ('--set', '--remove', '--unset')
VARIABLE_VERBS = frozenset({'variables set', 'variables delete', 'variables remove', 'variables unset'})
# Options whose value is a query, which names tables and not a target.
QUERY_OPTIONS = frozenset({'-c', '--command', '-e', '--execute', '--eval'})
QUERY_PROGRAMS = frozenset({'psql', 'mysql', 'mongosh'})
QUOTED_TEXT = re.compile(r'\'[^\']*\'|"(?:\\.|[^"\\])*"')
SEGMENT_BREAK = re.compile(r'&&|\|\||[;|\n(){}]')
WORKFLOW_RUN = re.compile(r'\bworkflow\s+run\b')


def names_production(text: str, scope: ProductionScope) -> bool:
    lowered = text.lower()
    return PRODUCTION_EVIDENCE.search(text) is not None or any(target.lower() in lowered for target in scope.targets)


def program_name(word: Word) -> str:
    """The program a word names, without its directory, package scope or version."""
    text = unquoted(word.text)
    package = text[:1] + text[1:].partition('@')[0]
    return PACKAGE_ALIASES.get(package, package.rsplit('/', 1)[-1])


def program_after(words: Sequence[Word], start: int) -> int | None:
    """The program among a runner's remaining words: options, their possible values, assignments
    and durations are skipped, and the first other word must lead to it."""
    after_option = False
    for index in range(start, len(words)):
        text = words[index].text
        if text.startswith('-') and text != '--':
            after_option = '=' not in text
            continue
        if text == '--' or ASSIGNMENT.match(text) or DURATION.fullmatch(text):
            after_option = False
            continue
        found = program_index(words[index:])
        if found is not None:
            return index + found
        if not after_option:
            return None
        after_option = False
    return None


def program_index(words: Sequence[Word]) -> int | None:
    """Where the deployment or database program stands, directly or behind known runners."""
    if not words:
        return None
    base = program_name(words[0])
    texts = [word.text for word in words]
    if base in PRODUCTION_PROGRAMS:
        return 0
    if base == 'find':
        runs = [index for index, text in enumerate(texts) if text in FIND_EXECUTION]
        return program_after(words, runs[0] + 1) if runs else None
    if re.fullmatch(r'python[0-9.]*', base):
        module = texts.index('-m') + 1 if '-m' in texts[:-1] else 0
        return module if module and program_name(words[module]) in PRODUCTION_PROGRAMS else None
    verb = next((index for index, text in enumerate(texts) if index and text in EXEC_VERBS.get(base, ())), None)
    if verb is not None and base in NAMING_RUNNERS:
        return next((index for index in range(verb + 1, len(words))
                     if program_name(words[index]) in PRODUCTION_PROGRAMS), None)
    if verb is not None:
        return program_after(words, verb + 1)
    return program_after(words, 1) if base in DIRECT_RUNNERS else None


def text_steps(text: str, directory: str) -> list[Step]:
    """Simple commands of a text no parser reads, with quoted text left out of the program words
    and the whole text kept as evidence."""
    steps = []
    for segment in SEGMENT_BREAK.split(QUOTED_TEXT.sub(' ', text)):
        words = segment.split()
        while words and (words[0] in RESERVED_WORDS or ASSIGNMENT.match(words[0])):
            words.pop(0)
        if words:
            steps.append(Step(tuple(Word(word) for word in words), (), directory, (Word(text, True),)))
    return steps


def command_steps(text: str, directory: str) -> list[Step]:
    """Every simple command of a shell text, loops and conditions included."""
    for walk in (walk_command_text, walk_loosely):
        try:
            return walk(text, directory).steps
        except ParseError:
            continue
        except LimitExceeded:
            break
    return text_steps(text, directory)


def expanded(step: Step, depth: int = 0) -> list[Step]:
    """The step, and the commands of a shell string or eval text it hides."""
    base = step.words[0].text.rsplit('/', 1)[-1]
    shell = next((index for index, word in enumerate(step.words) if not word.dynamic
                  and word.text.rsplit('/', 1)[-1] in COMMAND_SHELLS | OTHER_SHELLS), None)
    string = command_text(step.words[shell + 1:]) if shell is not None else None
    if base == 'eval':
        string = Word(' '.join(unwrapped(word) for word in step.words[1:]))
    if string is None or depth >= MAX_DEPTH:
        return [step]
    around = tuple(word for word in step.words if word is not string)
    known = (*step.values, *step.environment, *around)
    inner = [replace(item, values=(*known, *item.values)) for item in command_steps(unwrapped(string), step.directory)]
    return [step, *(found for item in inner for found in expanded(item, depth + 1))]


def evidence_text(step: Step, program: str) -> str:
    """What may name the target: the command without its query text, its assignments, and the
    variables and environment files set before it."""
    kept: list[str] = []
    queries = program in QUERY_PROGRAMS
    skip = False
    for word in step.words:
        if not skip and not (queries and word.text.startswith(('--command=', '--execute='))):
            kept.append(word.text)
        skip = queries and word.text in QUERY_OPTIONS
    return ' '.join([*kept, *(word.text for word in (*step.environment, *step.values))])


def verb_phrases(program: str, arguments: Sequence[str]) -> tuple[str, str]:
    """The verb and the verb with its next word. A word after an option may be that option's
    value, so it counts only when it is a known verb or nothing else is left."""
    candidates = [(index, text) for index, text in enumerate(arguments) if not text.startswith('-')]
    known = READ_VERBS.get(program, frozenset())
    for index, text in candidates:
        following = next((word for position, word in candidates if position > index), '')
        phrase = f'{text} {following}'.strip()
        previous = arguments[index - 1] if index else ''
        if not previous.startswith('-') or '=' in previous or text in known or phrase in known:
            return text, phrase
    return (candidates[0][1], candidates[0][1]) if candidates else ('', '')


def names_environment(arguments: Sequence[str]) -> bool:
    """Whether railway is given a literal environment."""
    for index, word in enumerate(arguments):
        match = re.fullmatch(r'(?:-e|--environment)(?:=(.*))?', word)
        if match:
            value = match[1] if match[1] is not None else ''.join(arguments[index + 1:index + 2])
            return bool(value) and not dynamic_text(value)
    return False


def reaches_production(words: Sequence[Word], evidence: bool) -> bool:
    """Whether one deployment or database program may change production."""
    program, arguments = program_name(words[0]), [unquoted(word.text) for word in words[1:]]
    if '--help' in arguments or '--version' in arguments:
        return False
    verb, phrase = verb_phrases(program, arguments)
    writes = phrase in VARIABLE_VERBS or any(word.startswith(VARIABLE_WRITES) for word in arguments)
    if {verb, phrase} & READ_VERBS.get(program, frozenset()) and not writes:
        return False
    if verb in PROMOTING_VERBS.get(program, frozenset()) or program == 'netlify' and '-p' in arguments:
        return True
    if program == 'railway' and verb:
        return evidence or not names_environment(arguments)
    return evidence


def step_reaches_production(step: Step, scope: ProductionScope) -> str | None:
    """The program of a step that may change production."""
    if step.words[0].text.rsplit('/', 1)[-1] == 'gh' and gh_command(step.words[1:]) == ('workflow', 'run'):
        return 'gh workflow run' if names_production(evidence_text(step, 'gh'), scope) else None
    index = program_index(step.words)
    if index is None:
        return None
    program = program_name(step.words[index])
    evidence = names_production(evidence_text(step, program), scope)
    return program if reaches_production(step.words[index:], evidence) else None


# Verbs that choose the target of later commands of the same program.
SELECTING_VERBS = {
    'kubectl': frozenset({'config use-context', 'config set-context', 'config set-cluster'}),
    'supabase': frozenset({'link'}), 'railway': frozenset({'link', 'environment'}), 'vercel': frozenset({'link'}),
    'netlify': frozenset({'link'}), 'terraform': frozenset({'workspace select', 'init'}),
    'heroku': frozenset({'git:remote'}), 'neonctl': frozenset({'set-context'})}
SELECTING_PROGRAMS = {'kubectx': 'kubectl'}


def selected_target(step: Step) -> tuple[str, str] | None:
    """The program whose target a step chooses, with the text that may name the target."""
    chosen = SELECTING_PROGRAMS.get(program_name(step.words[0]))
    if chosen is not None:
        return chosen, evidence_text(step, chosen)
    index = program_index(step.words)
    if index is None:
        return None
    program = program_name(step.words[index])
    phrases = verb_phrases(program, [unquoted(word.text) for word in step.words[index + 1:]])
    return (program, evidence_text(step, program)) if set(phrases) & SELECTING_VERBS.get(program, set()) else None


def with_selected_targets(steps: Iterable[Step]) -> Iterator[Step]:
    """Each step, with the targets that earlier steps chose for its program among its values."""
    chosen: dict[str, tuple[Word, ...]] = {}
    for step in steps:
        index = program_index(step.words)
        program = '' if index is None else program_name(step.words[index])
        yield replace(step, values=(*step.values, *chosen.get(program, ())))
        selected = selected_target(step)
        if selected is not None:
            chosen[selected[0]] = (*chosen.get(selected[0], ()), Word(selected[1]))


def production_decision(context: Context) -> Decision:
    """R32: ask before a deployment or database command that may reach production, decided by
    the project of the directory each command runs in."""
    if not PRODUCTION_WORD.search(context.command) and not WORKFLOW_RUN.search(context.command):
        return NOT_APPLICABLE
    steps = (step for outer in command_steps(context.command, context.cwd) for step in expanded(outer))
    for step in with_selected_targets(steps):
        if not in_project(step.directory, context):
            continue
        scope = production_scope(step.directory, context.environ)
        program = None if scope is None else step_reaches_production(step, scope)
        if program is not None:
            return replace(asking(PRODUCTION_TARGET, 'R32'), summary=f'{program} command that may reach production')
    return NOT_APPLICABLE


STAGING_RULES: tuple[Rule, ...] = (check_staging_options, check_blanket_staging, check_staging_not_file,
                                   check_interactive_staging, check_ignored_path)
COMMIT_RULES: tuple[Rule, ...] = (check_commit_options, check_commit_all, check_commit_paths,
                                  check_commit_message, check_rewrite_published)
PUSH_RULES: tuple[Rule, ...] = (check_push_options, check_push)


# Per-subcommand rules, evaluated after the opaque-invocation rule has passed. Every
# governed key is present; an empty tuple means the invocation is allowed.
RULES: dict[str, tuple[Rule, ...]] = {
    **{name: () for name in sorted(GOVERNED_GIT_SUBCOMMANDS)},
    'add': STAGING_RULES,
    'stage': STAGING_RULES,
    'commit': COMMIT_RULES,
    'push': PUSH_RULES,
    'reset': (reading_rule(RESET_OPTIONS, reset_reading),),
    'clean': (reading_rule(CLEAN_OPTIONS, clean_reading),),
    'branch': (reading_rule(BRANCH_OPTIONS, branch_reading),),
    'update-ref': (reading_rule(UPDATE_REF_OPTIONS, update_ref_reading),),
    'checkout': (reading_rule(CHECKOUT_OPTIONS, checkout_reading),),
    'switch': (reading_rule(SWITCH_OPTIONS, switch_reading),),
    'rebase': (reading_rule(REBASE_OPTIONS, rebase_reading),),
    'merge': (reading_rule(MERGE_OPTIONS, merge_reading),),
    'pull': (reading_rule(PULL_OPTIONS, pull_reading),),
    'gh pr merge': (check_pr_merge,),
    'gh api': (check_gh_api,),
}


def check_opaque_invocation(invocation: Invocation) -> Decision | None:
    """R31: a git environment assignment, unsupported global option, alias or dynamic word."""
    names = (*invocation.assignments, *invocation.inherited)
    if any(is_sensitive_name(name) for name in names):
        return denial('opaque-environment', 'R31')
    unsupported = denial('unsupported-form', 'R31')
    if any(word.dynamic for word in invocation.environment):
        return unsupported
    layout = invocation.layout
    if any(word.dynamic for word in invocation.words[:layout.globals_end]):
        return unsupported
    if invocation.program == 'git' and (layout.unknown or
                                        unsupported_global_options(invocation.words[:layout.globals_end])):
        return unsupported
    if invocation.alias or (invocation.program == 'git' and not invocation.governed
                            and needs_verification(invocation) and state_changed(invocation)):
        return unsupported
    if layout.index is not None and invocation.words[layout.index].dynamic:
        return unsupported
    if invocation.program == 'gh' and needs_verification(invocation) and not invocation.governed:
        return unsupported
    if invocation.governed and any(word.dynamic and not exempt_word(invocation, word)
                                   for word in invocation.arguments):
        return unsupported
    return None


def redirected(draft: Invocation, found: Found, context: Context) -> Decision | None:
    """Outside a registered work tree, deny only options and variables that point back in."""
    targets = (*found.anchors, *redirect_targets(draft), *environment_targets(draft))
    if not needs_verification(draft) or not anchored(targets, context):
        return None
    if any(is_git_name(name) for name in (*draft.assignments, *draft.inherited)):
        return denial('opaque-environment', 'R31')
    if draft.program == 'git' and redirect_targets(draft, every=True):
        return denial('unsupported-form', 'R31')
    return None


def redirect_targets(invocation: Invocation, every: bool = False) -> tuple[str, ...]:
    """Literal --git-dir/--work-tree values, a relative one resolved where git runs (after
    every -C); with every=True, any such option at all."""
    if invocation.program != 'git':
        return ()
    words = invocation.words[:invocation.layout.globals_end]
    targets: list[str] = []
    for index, word in enumerate(words):
        name, equals, value = word.text.partition('=')
        if name not in REDIRECTING_GLOBAL_OPTIONS:
            continue
        if not equals:
            value = words[index + 1].text if index + 1 < len(words) else ''
        targets.append(os.path.realpath(os.path.join(invocation.directory, value)) if value else value)
    return tuple(targets) if every else tuple(target for target in targets if target)


def environment_targets(invocation: Invocation) -> tuple[str, ...]:
    """Literal GIT_DIR, GIT_WORK_TREE, GIT_COMMON_DIR and GIT_INDEX_FILE prefix values,
    a relative one resolved where git runs (after every -C)."""
    targets: list[str] = []
    for word in invocation.environment:
        value = word.text.partition('=')[2]
        if not word.dynamic and value and assignment_name(word) in SANITIZED_GIT_VARIABLES:
            targets.append(os.path.realpath(os.path.join(invocation.directory, value)))
    return tuple(targets)


def exempt_word(invocation: Invocation, word: Word) -> bool:
    """The commit-message heredoc is the only dynamic word a governed invocation accepts."""
    return invocation.program == 'git' and invocation.subcommand == 'commit' and word.form == 'commit-message'


# Git subcommands that run a command given on their own command line.
FILTER_BRANCH_RUNNERS = ('--setup', '--tree-filter', '--index-filter', '--msg-filter', '--env-filter',
                         '--commit-filter', '--parent-filter', '--tag-name-filter')
EXTCMD = 'extcmd'


def first_word(words: Sequence[str]) -> str | None:
    """The action word of git submodule or git bisect, after any leading options."""
    return next((word for word in words if not word.startswith('-')), None)


def difftool_runner(words: Sequence[str]) -> bool:
    """-x in any short bundle, or --extcmd or a prefix of it, before --."""
    for word in words:
        if word == '--':
            return False
        name = word[2:].partition('=')[0]
        if word.startswith('--') and name and EXTCMD.startswith(name):
            return True
        if not word.startswith('--') and word.startswith('-') and 'x' in word[1:]:
            return True
    return False


def command_runner(invocation: Invocation) -> bool:
    """git submodule foreach, git bisect run, filter-branch filters and difftool --extcmd run
    a command the core cannot see, so they are opaque."""
    if invocation.program != 'git' or invocation.layout.index is None:
        return False
    subcommand, words = invocation.subcommand, invocation.argv
    if subcommand in ('submodule', 'bisect'):
        return first_word(words) == ('foreach' if subcommand == 'submodule' else 'run')
    if subcommand == 'filter-branch':
        return any(word.partition('=')[0] in FILTER_BRANCH_RUNNERS for word in words)
    return subcommand == 'difftool' and difftool_runner(words)


def evaluate_invocation(invocation: Invocation, context: Context) -> Decision:
    try:
        return invocation_decision(invocation, context)
    except GitReadTimeout:
        return denial('limit-exceeded')


def invocation_decision(invocation: Invocation, context: Context) -> Decision:
    if command_runner(invocation):
        return denial(UNSUPPORTED)
    if not needs_verification(invocation):
        return NOT_APPLICABLE
    finding = check_opaque_invocation(invocation)
    if finding is not None:
        relaxed = scoped_dynamic(invocation, context) if finding.reason_code == UNSUPPORTED else None
        if relaxed is None:
            return finding
        if relaxed.decision != 'not_applicable':
            return relaxed
    key = rule_key(invocation)
    if key is None:
        return NOT_APPLICABLE
    results = [rule(invocation, context) for rule in RULES.get(key, ())]
    return combine([ALLOW, *[result for result in results if result is not None]])


def decide(event: object, environ: Mapping[str, str], production_only: bool = False) -> Decision:
    """Decide one hook event as a whole; any unexpected failure denies. ``production_only`` marks
    an event the entrypoint forwards for a deployment word alone: only the production check
    applies, and outside a project with a production scope nothing about it can object."""
    try:
        if environ.get(FAULT_VARIABLE) == 'exception':
            raise RuntimeError('injected core fault')
        return decide_event(event, EventEnvironment(environ), production_only)
    except Exception:  # fail closed: an unverified command is never allowed
        return failed('internal-error', event, production_only)


def failed(reason: str, event: object, production_only: bool) -> Decision:
    """The denial of a failed decision, which an event forwarded for a deployment word gets only
    in a repository that opted in."""
    cwd = event.get('cwd') if isinstance(event, dict) else None
    known = isinstance(cwd, str) and os.path.isabs(cwd) and '\x00' not in cwd
    if production_only and not (known and opted_in(os.path.realpath(str(cwd)))):
        return NOT_APPLICABLE
    return denial(reason)


def decide_event(event: object, environ: Mapping[str, str], production_only: bool = False) -> Decision:
    request = read_request(event)
    if isinstance(request, Decision):
        return NOT_APPLICABLE if production_only else request
    try:
        roots = read_registry(environ)
    except RegistryError:
        return failed('registry-error', event, production_only)
    if roots is None:
        return NOT_APPLICABLE
    if len(request.command.encode('utf-8', 'surrogatepass')) > MAX_COMMAND_BYTES:
        registered = project_for(request.cwd, roots) is not None
        return failed('limit-exceeded', event, production_only) if registered else NOT_APPLICABLE
    context = Context(request.cwd, roots, environ, request.command)
    try:
        production = production_decision(context)
        gitless = PRODUCTION_WORD.search(request.command) and not GIT_RELEVANT.search(request.command)
        if production_only or gitless and scoped_everywhere((request.cwd,), context):
            return production
    except GitReadTimeout:
        return denial('limit-exceeded')
    resolution = resolve(request.command, context)
    if resolution.decision is not None:
        return combine([production, resolution.decision])
    return combine([production, *(described(evaluate_invocation(item, context), item)
                                  for item in resolution.invocations)])


def described(decision: Decision, invocation: Invocation) -> Decision:
    """A deny or ask names the invocation it came from unless its rule already did."""
    if decision.decision in ('allow', 'not_applicable') or decision.summary is not None:
        return decision
    return replace(decision, summary=invocation_summary(invocation))


def invocation_summary(invocation: Invocation) -> str:
    """Program, subcommand and path count; never message text, values or the command."""
    if invocation.program == 'gh':
        key = rule_key(invocation)
        return key if key is not None else 'gh command'
    index = invocation.layout.index
    name = invocation.subcommand
    if index is None or name is None or invocation.words[index].dynamic or name not in GIT_BUILTINS:
        return 'git command'
    count = path_count(invocation)
    if count is None:
        return f'git {name}'
    return f'git {name} of {count} path' + ('' if count == 1 else 's')


def path_count(invocation: Invocation) -> int | None:
    """The operand count of a staging or commit invocation, when its options parse."""
    if invocation.subcommand in ('add', 'stage'):
        variants = usable(staging_options(invocation))
    elif invocation.subcommand == 'commit':
        variants = usable(commit_options(invocation))
    else:
        return None
    return len(variants[0].operands) if variants else None


# ── Harness adapter, diagnostics and entry point ───────────────────────

# Permission modes in which the harness shows an ask to a person and never approves it
# itself; any other, missing or unknown mode turns an ask into a deny.
ASK_CAPABLE_MODES = ('default', 'auto')
OWNER_APPROVAL_UNAVAILABLE = 'owner-approval-unavailable'
MAX_STDIN_BYTES = 1024 * 1024
MAX_COMMAND_BYTES = 64 * 1024
MAX_DIAGNOSTIC_BYTES = 1024
OPERATION_RESERVE_BYTES = 160
WALL_CLOCK_SECONDS = 5.0
# Test-only seam: set in the hook's own environment, it makes the core raise; it can only deny.
FAULT_VARIABLE = 'ORCHESTRAIL_GIT_RAILS_FAULT'
NO_RULE = 'none'
# The entrypoint passes it when only a deployment or database word made the event relevant.
PRODUCTION_ARGUMENT = 'production-only'
ELLIPSIS = '…'
CONTROL_CHARACTERS = re.compile(r'[\x00-\x1f\x7f]')
ASK_ENVELOPE = ('hookSpecificOutput', 'hookEventName', 'PreToolUse', 'permissionDecision',
                'permissionDecisionReason')

# One concrete next action per reason code. The entrypoint reads the runtime-unavailable
# line itself when Python cannot start, so each entry stays on one line.
NEXT_STEPS: dict[str, str] = {
    'blanket-staging': 'stage each changed file by its literal path, for example git add path/to/file',
    'staging-not-file': 'name each existing or tracked file literally, without directories, globs or pathspec magic',
    'staging-ignored-path': 'the owner decides whether this ignored path is force-added; stop if the owner declines',
    'commit-all': 'stage the intended files with git add <file>, then commit without -a',
    'commit-message-unverifiable': 'give the message with -m, -F <file> or a quoted heredoc so it can be checked',
    'commit-message-forbidden': 'remove co-author trailers and decision-record identifiers from the message',
    'rewrite-published': 'add a new commit instead of amending a pushed one, or let the owner approve the amend',
    'push-target-unknown': 'push to a configured remote with an explicit branch, for example git push origin <branch>',
    'default-branch-unknown': 'record the remote default branch with git remote set-head <remote> <branch>, then retry',
    'push-bulk-or-tags': 'name every branch to push; tags and bulk pushes need the owner to approve',
    'push-delete': 'leave the remote ref in place unless the owner approves deleting it',
    'push-protected-target': 'push a feature branch and open a pull request; a protected branch needs the owner',
    'push-force': 'use --force-with-lease=<ref>:<sha> backed by a restack journal, or let the owner approve',
    'push-lease-unverified': 'fix the failed restack journal check, or let the owner approve this forced push',
    'reset-hard': 'keep the work with git stash or git reset --keep; discarding it needs the owner to approve',
    'clean': 'preview with git clean -n; deleting untracked files needs the owner to approve',
    'branch-delete': 'leave the branch in place unless the owner approves deleting it',
    'protected-ref-rewrite': 'work on a feature branch; rewriting a protected branch needs the owner to approve',
    'rebase-outside-restack': 'run the exact replay the restack journal records, or let the owner approve this rebase',
    'merge-into-protected': 'merge through a pull request; merging into a protected branch needs the owner',
    'production-target': 'use a development target; a change that may reach production needs the owner to approve',
    'pr-merge': 'leave the pull request open unless the owner approves merging it',
    'opaque-environment': 'drop GIT_*, HOME, XDG_CONFIG_HOME and PATH settings and run git in the project directly',
    'unsupported-form': 'use plain git or gh commands that name every item, as in git branch -d a b; no loops, variables, eval or wrappers',
    'malformed-input': 'retry the command once; if the hook event stays malformed, report it to the owner',
    'registry-error': 'fix or remove the invalid line in {registry}',
    'runtime-unavailable': 'install Python 3.11 or newer as python3 on PATH, then retry',
    'limit-exceeded': 'split the work into smaller commands and retry',
    'internal-error': 'report the failure to the owner and do not retry the command unchanged',
    'owner-approval-unavailable': 'stop and give the owner the exact command to run outside the agent, for example with ! <command>',
}

# Operations named for decisions that come from the event or the command as a whole.
GENERAL_OPERATIONS = {'malformed-input': 'hook event', 'registry-error': 'project registry',
                      'internal-error': 'git-rails decision'}


class BudgetExceeded(BaseException):
    """The core wall-clock budget ran out; not an Exception, so no handler absorbs it."""


def adapted(decision: Decision, event: object) -> Decision:
    """An ask stands only in a permission mode that shows it to the owner."""
    mode = event.get('permission_mode') if isinstance(event, dict) else None
    if decision.decision != 'ask' or (isinstance(mode, str) and mode in ASK_CAPABLE_MODES):
        return decision
    summary = f'{operation_summary(decision)}; needs owner approval: {decision.reason_code}'
    return replace(decision, decision='deny', reason_code=OWNER_APPROVAL_UNAVAILABLE, summary=summary)


def operation_summary(decision: Decision) -> str:
    if decision.summary:
        return decision.summary
    return GENERAL_OPERATIONS.get(str(decision.reason_code), 'shell command')


def printable(text: str) -> str:
    return CONTROL_CHARACTERS.sub('?', text)


def shortened(text: str, limit: int) -> str:
    """At most limit UTF-8 bytes, cut on a character boundary and marked with an ellipsis."""
    data = text.encode('utf-8', 'surrogatepass')
    if len(data) <= limit:
        return text
    cut = data[:max(limit - len(ELLIPSIS.encode('utf-8')), 0)]
    return cut.decode('utf-8', 'ignore') + ELLIPSIS


def next_step(reason: str, environ: Mapping[str, str]) -> str:
    text = NEXT_STEPS.get(reason, NEXT_STEPS['internal-error'])
    return text.replace('{registry}', registry_path(environ) or 'the project registry')


def diagnostic(decision: Decision, environ: Mapping[str, str]) -> str:
    """The four diagnostic lines within the size limit. The operation keeps up to its
    reserve, the next step is shortened before that reserve, and a failed check is never cut."""
    verb = 'ask' if decision.decision == 'ask' else 'deny'
    head = f'git-rails: {verb} {decision.reason_code} ({decision.rule_id or NO_RULE})\nrule: {RULE_PATH}\n'
    failure = f'; failed check: {printable(decision.failure)}' if decision.failure else ''
    room = MAX_DIAGNOSTIC_BYTES - len(head.encode('utf-8')) - 1
    operation = 'operation: ' + printable(operation_summary(decision))
    reserve = min(len(operation.encode('utf-8')), OPERATION_RESERVE_BYTES) + len(failure.encode('utf-8'))
    step = shortened('next: ' + printable(next_step(str(decision.reason_code), environ)), room - reserve)
    operation = shortened(operation, room - len(step.encode('utf-8')) - len(failure.encode('utf-8')))
    return f'{head}{operation}{failure}\n{step}'


def respond(decision: Decision, event: object, environ: Mapping[str, str]) -> tuple[int, bytes, bytes]:
    """Exit status, stdout and stderr of the Claude Code PreToolUse protocol; allow is never emitted."""
    final = adapted(decision, event)
    if final.decision in ('allow', 'not_applicable'):
        return 0, b'', b''
    text = diagnostic(final, environ)
    stderr = (text + '\n').encode('utf-8', 'surrogateescape')
    if final.decision == 'deny':
        return 2, b'', stderr
    output, name, event_name, field, reason = ASK_ENVELOPE
    answer = json.dumps({output: {name: event_name, field: 'ask', reason: text}},
                        ensure_ascii=False, separators=(',', ':'))
    return 0, answer.encode('utf-8', 'surrogateescape'), stderr


def read_event(stream: BinaryIO) -> tuple[object, Decision | None]:
    """The parsed event, or a deny for input over the stdin limit, non-UTF-8 or not JSON."""
    data = stream.read(MAX_STDIN_BYTES + 1)
    if len(data) > MAX_STDIN_BYTES:
        return None, denial('malformed-input')
    try:
        return json.loads(data.decode('utf-8')), None
    except (UnicodeDecodeError, ValueError, RecursionError):
        return None, denial('malformed-input')


def exceed_budget(signum: int, frame: object) -> None:
    raise BudgetExceeded()


def run(environ: Mapping[str, str], production_only: bool = False) -> tuple[object, Decision]:
    """Read and decide one event within the wall-clock budget."""
    signal.signal(signal.SIGALRM, exceed_budget)
    signal.setitimer(signal.ITIMER_REAL, WALL_CLOCK_SECONDS)
    event: object = None
    try:
        event, failure = read_event(sys.stdin.buffer)
        if failure is not None:
            return event, failed(str(failure.reason_code), event, production_only)
        return event, decide(event, environ, production_only)
    except BudgetExceeded:
        return event, failed('limit-exceeded', event, production_only)
    except Exception:  # fail closed outside the decision as well
        return event, denial('internal-error')
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def main() -> int:
    environ = dict(os.environ)
    try:
        event, decision = run(environ, sys.argv[1:] == [PRODUCTION_ARGUMENT])
    except BudgetExceeded:  # the one-shot budget signal landed inside a handler of run
        event, decision = None, denial('limit-exceeded')
    try:
        status, stdout, stderr = respond(decision, event, environ)
    except Exception:  # a rendering failure still denies
        status, stdout, stderr = respond(denial('internal-error'), None, environ)
    try:
        sys.stdout.buffer.write(stdout)
        sys.stdout.buffer.flush()
        sys.stderr.buffer.write(stderr)
        sys.stderr.buffer.flush()
    except BrokenPipeError:
        pass
    return status


if __name__ == '__main__':
    sys.exit(main())
