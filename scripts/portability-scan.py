"""Report GNU-only commands in shipped shell code.

Usage: python3 -I scripts/portability-scan.py --root <dir>

Scans <dir>/hooks/*.sh and <dir>/scripts/*.sh, except <dir>/scripts/validate-contracts.sh,
for banned forms at command position: commands that the macOS system tools lack or
interpret differently. Each finding is printed to stdout as `<relative file>:<line>: <form>`,
ordered by file, line and column. A line whose trailing comment is
`# portability: allow <reason>` is exempt.

Command position is the first word of a simple command, after leading assignments, `!`,
reserved words and the wrappers env, command, exec, nice, nohup and xargs with their
options. Text in single quotes, comments and here-document bodies is never at command
position; command substitutions are scanned, including inside double quotes.

Exit codes: 0 no finding, 1 findings, 2 usage error or unreadable root.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from pathlib import Path
import re
import sys
from typing import NoReturn

EXCLUDED = "scripts/validate-contracts.sh"
SCOPE_DIRECTORIES = ("hooks", "scripts")
ALLOW_MARKER = re.compile(r"#\s*portability: allow \S")
ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(\[[^]]*\])?\+?=")
HEREDOC_DELIMITER = re.compile(r"[ \t]*(?:'([^']*)'|\"([^\"]*)\"|\\?([^\s;&|<>()'\"]+))")
SED_IN_PLACE = re.compile(r"-[EnrsuzaR]*i")
DATE_INPUT = re.compile(r"-[uR]*d")
PREFIX_WORDS = frozenset({"!", "{", "}", "if", "then", "else", "elif", "do", "while", "until",
                          "fi", "done", "esac", "time"})
NON_COMMAND_WORDS = frozenset({"case", "for", "select", "function", "[[", "coproc"})
# Wrapper options that consume the following word as their argument.
WRAPPER_ARGUMENT_OPTIONS = {
    "env": frozenset({"-u", "-C", "--unset", "--chdir"}),
    "command": frozenset(),
    "exec": frozenset({"-a"}),
    "nice": frozenset({"-n", "--adjustment"}),
    "nohup": frozenset(),
    "xargs": frozenset({"-I", "-L", "-n", "-P", "-s", "-d", "-E", "-a"}),
}
SPECIAL_PARAMETERS = "_#?$!@*-"
COMMAND_FRAMES = frozenset({"top", "substitution", "backquote", "array"})


@dataclass
class Word:
    text: str
    line: int
    column: int
    quoted: bool = False


@dataclass
class Frame:
    kind: str
    words: list[Word] = field(default_factory=list)
    current: Word | None = None
    skip_next: bool = False
    depth: int = 0


@dataclass
class Finding:
    line: int
    column: int
    form: str


def single_form(name: str, args: list[str]) -> str | None:
    """Return the banned form of one command name and its arguments, if any."""
    if name in ("timeout", "setsid", "nproc"):
        return name
    for arg in args:
        if name == "stat" and arg.startswith("-c"):
            return "stat -c"
        if name == "stat" and (arg == "--format" or arg.startswith("--format=")):
            return "stat --format"
        if name == "find" and arg == "-printf":
            return "find -printf"
        if name == "sed" and SED_IN_PLACE.fullmatch(arg):
            return "sed -i"
        if name == "sed" and arg.startswith("--in-place"):
            return "sed --in-place"
        if name == "date" and DATE_INPUT.match(arg):
            return "date -d"
    return None


def skip_wrapper_options(words: list[Word], index: int) -> int | None:
    """Return the index after a wrapper's options, or None when nothing is executed."""
    wrapper = words[index].text
    takes_argument = WRAPPER_ARGUMENT_OPTIONS[wrapper]
    index += 1
    while index < len(words):
        text = words[index].text
        if text == "--":
            return index + 1
        if wrapper == "env" and ASSIGNMENT.match(text):
            index += 1
            continue
        if not text.startswith("-") or text == "-":
            return index
        if wrapper == "command" and text in ("-v", "-V"):
            return None
        index += 2 if text in takes_argument else 1
    return index


def command_name_index(words: list[Word]) -> int | None:
    """Return the index of the executed command word, or None."""
    index = 0
    while index < len(words):
        word = words[index]
        if ASSIGNMENT.match(word.text):
            index += 1
        elif word.quoted:
            return None
        elif word.text in PREFIX_WORDS:
            index += 1
        elif word.text in NON_COMMAND_WORDS:
            return None
        elif word.text in WRAPPER_ARGUMENT_OPTIONS:
            next_index = skip_wrapper_options(words, index)
            if next_index is None:
                return None
            index = next_index
        else:
            return index
    return None


def assignment_subscript(text: str, start: int) -> bool:
    """Require a balanced subscript followed immediately by an assignment operator."""
    depth = 0
    for index in range(start, len(text)):
        char = text[index]
        if char == ";":
            return False
        if char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
            if depth == 0:
                return text.startswith(("=", "+="), index + 1)
    return False


class Scanner:
    """Lexes one shell file and collects banned forms at command position."""

    def __init__(self) -> None:
        self.stack: list[Frame] = [Frame("top")]
        self.findings: list[Finding] = []
        self.allowed_lines: set[int] = set()
        self.heredocs: list[tuple[str, bool]] = []
        self.line = 0

    # Words and commands.

    def owner(self) -> Frame:
        return next(frame for frame in reversed(self.stack) if frame.kind in COMMAND_FRAMES)

    def append(self, text: str, column: int) -> None:
        frame = self.owner()
        if frame.current is None:
            frame.current = Word("", self.line, column)
        frame.current.text += text

    def end_word(self, frame: Frame) -> None:
        word, frame.current = frame.current, None
        if word is None:
            return
        if frame.skip_next:
            frame.skip_next = False
            return
        frame.words.append(word)

    def end_command(self, frame: Frame) -> None:
        self.end_word(frame)
        words, frame.words = frame.words, []
        frame.skip_next = False
        if frame.kind == "array" or not words:
            return
        index = command_name_index(words)
        if index is None:
            return
        form = single_form(words[index].text, [word.text for word in words[index + 1:]])
        if form is not None:
            self.findings.append(Finding(words[index].line, words[index].column, form))

    # Lexing.

    def feed_line(self, text: str) -> None:
        self.line += 1
        position = 0
        while position < len(text):
            frame = self.stack[-1]
            if frame.kind in COMMAND_FRAMES:
                position = self.command_char(text, position)
            elif frame.kind == "single":
                position = self.single_char(text, position)
            else:
                position = self.expansion_char(text, position)
        frame = self.stack[-1]
        if frame.kind in COMMAND_FRAMES:
            self.end_command(frame)
        elif frame.kind != "continued":
            self.append("\n", len(text))
        if frame.kind == "continued":
            self.stack.pop()

    def single_char(self, text: str, position: int) -> int:
        frame = self.stack[-1]
        char = text[position]
        if char == "'" and frame.depth == 0:
            self.stack.pop()
            return position + 1
        if char == "\\" and frame.depth == 1 and position + 1 < len(text):
            self.append(text[position:position + 2], position)
            return position + 2
        if char == "'":
            self.stack.pop()
            return position + 1
        self.append(char, position)
        return position + 1

    def open_dollar(self, text: str, position: int) -> int:
        """Handle `$` in a command or expansion context; return the next position."""
        following = text[position + 1:position + 3]
        if following.startswith("["):
            self.stack.append(Frame("bracket", depth=1))
            self.append("\0", position)
            return position + 2
        if following.startswith("(("):
            self.stack.append(Frame("arithmetic", depth=2))
            self.append("\0", position)
            return position + 3
        if following.startswith("("):
            self.append("\0", position)
            self.stack.append(Frame("substitution"))
            return position + 2
        if following.startswith("{"):
            self.append("\0", position)
            self.stack.append(Frame("parameter", depth=1))
            return position + 2
        if following.startswith("'"):
            self.append("", position)
            self.stack.append(Frame("single", depth=1))
            return position + 2
        name = following[:1] if following[:1] and (following[:1].isalnum() or following[:1] in SPECIAL_PARAMETERS) else ""
        self.append("$" + name, position)
        return position + 1 + len(name)

    def expansion_char(self, text: str, position: int) -> int:
        """Lex double quotes, parameter expansions and arithmetic."""
        frame = self.stack[-1]
        char = text[position]
        if char == "\\":
            self.append(text[position + 1:position + 2], position)
            return position + 2
        if char == "$":
            return self.open_dollar(text, position)
        if char == "`":
            self.stack.append(Frame("backquote"))
            return position + 1
        if frame.kind == "double" and char == '"':
            self.stack.pop()
            return position + 1
        if frame.kind == "parameter":
            return self.parameter_char(text, position)
        if frame.kind == "bracket":
            if char == "[":
                frame.depth += 1
            elif char == "]":
                frame.depth -= 1
                if frame.depth == 0:
                    self.stack.pop()
            return position + 1
        if frame.kind == "arithmetic":
            return self.arithmetic_char(text, position)
        self.append(char, position)
        return position + 1

    def parameter_char(self, text: str, position: int) -> int:
        frame = self.stack[-1]
        char = text[position]
        if char == "{":
            frame.depth += 1
        elif char == "}":
            frame.depth -= 1
            if frame.depth == 0:
                self.stack.pop()
                return position + 1
        elif char == '"':
            self.stack.append(Frame("double"))
        elif char == "'":
            self.stack.append(Frame("single"))
        return position + 1

    def arithmetic_char(self, text: str, position: int) -> int:
        frame = self.stack[-1]
        if text[position] == "(":
            frame.depth += 1
        elif text[position] == ")":
            frame.depth -= 1
            if frame.depth == 0:
                self.stack.pop()
        return position + 1

    def command_char(self, text: str, position: int) -> int:
        frame = self.stack[-1]
        char = text[position]
        if char in " \t":
            self.end_word(frame)
            return position + 1
        if char == "\\":
            if position + 1 == len(text):
                self.end_word(frame)
                self.stack.append(Frame("continued"))
                return position + 1
            self.append(text[position + 1], position)
            return position + 2
        if char == "#" and frame.current is None:
            if ALLOW_MARKER.match(text, position):
                self.allowed_lines.add(self.line)
            return len(text)
        return self.command_operator(text, position)

    def command_operator(self, text: str, position: int) -> int:
        frame = self.stack[-1]
        char = text[position]
        if char == "'":
            self.append("", position)
            word = self.owner().current
            assert word is not None
            word.quoted = True
            self.stack.append(Frame("single"))
            return position + 1
        if char == '"':
            self.append("", position)
            self.stack.append(Frame("double"))
            return position + 1
        if char == "$":
            return self.open_dollar(text, position)
        if char == "`":
            return self.backquote(frame, position)
        # Only enter arithmetic for an assignment, so an ordinary glob cannot hide redirections.
        if (char == "[" and frame.current and re.fullmatch(r"[A-Za-z_]\w*", frame.current.text)
                and all(ASSIGNMENT.match(word.text) or word.text in PREFIX_WORDS for word in frame.words)
                and assignment_subscript(text, position)):
            self.append("[]", position)
            self.stack.append(Frame("bracket", depth=1))
            return position + 1
        if char in "<>":
            return self.redirection(text, position)
        if char in ";&|()":
            return self.control(text, position)
        self.append(char, position)
        return position + 1

    def backquote(self, frame: Frame, position: int) -> int:
        if frame.kind == "backquote":
            self.end_command(frame)
            self.stack.pop()
            return position + 1
        self.append("\0", position)
        self.stack.append(Frame("backquote"))
        return position + 1

    def control(self, text: str, position: int) -> int:
        frame = self.stack[-1]
        char = text[position]
        if char == "&" and text[position + 1:position + 2] == ">":
            return self.redirection(text, position + 1)
        if char == "(" and frame.current is not None and frame.current.text.endswith("="):
            self.end_word(frame)
            self.stack.append(Frame("array"))
            return position + 1
        self.end_command(frame)
        if text.startswith("((", position):
            self.stack.append(Frame("arithmetic", depth=2))
            return position + 2
        if char == ")" and frame.kind in ("substitution", "array"):
            self.stack.pop()
            return position + 1
        position += 1
        while position < len(text) and text[position] in ";&|" and char in ";&|":
            position += 1
        return position

    def redirection(self, text: str, position: int) -> int:
        frame = self.stack[-1]
        if frame.current is not None and frame.current.text.isdigit():
            frame.current = None
        else:
            self.end_word(frame)
        if text.startswith(("<(", ">("), position):
            self.append("\0", position)
            self.stack.append(Frame("substitution"))
            return position + 2
        if text.startswith("<<<", position):
            frame.skip_next = True
            return position + 3
        if text.startswith("<<", position):
            return self.heredoc(text, position)
        position += 1
        while position < len(text) and text[position] in "<>&|":
            position += 1
        frame.skip_next = True
        return position

    def heredoc(self, text: str, position: int) -> int:
        strip_tabs = text.startswith("<<-", position)
        position += 3 if strip_tabs else 2
        match = HEREDOC_DELIMITER.match(text, position)
        if match is None:
            return position
        delimiter = next(group for group in match.groups() if group is not None)
        self.heredocs.append((delimiter, strip_tabs))
        return match.end()


def scan_text(text: str) -> list[Finding]:
    """Return the banned forms of one shell source, ordered by line and column."""
    scanner = Scanner()
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    pending: list[tuple[str, bool]] = []
    for raw in lines:
        line = raw[:-1] if raw.endswith("\r") else raw
        if pending:
            scanner.line += 1
            delimiter, strip_tabs = pending[0]
            if (line.lstrip("\t") if strip_tabs else line) == delimiter:
                pending.pop(0)
            continue
        scanner.feed_line(line)
        pending, scanner.heredocs = scanner.heredocs, []
    findings = [item for item in scanner.findings if item.line not in scanner.allowed_lines]
    return sorted(findings, key=lambda item: (item.line, item.column))


def scope_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for directory in SCOPE_DIRECTORIES:
        if (root / directory).is_dir():
            files.extend(path for path in (root / directory).iterdir()
                         if path.suffix == ".sh" and path.is_file())
    return sorted((path for path in files if path.relative_to(root).as_posix() != EXCLUDED),
                  key=lambda path: path.relative_to(root).as_posix())


def fail_usage(parser: argparse.ArgumentParser, message: str) -> NoReturn:
    parser.print_usage(sys.stderr)
    print(f"portability-scan.py: error: {message}", file=sys.stderr)
    raise SystemExit(2)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="portability-scan.py",
                                     description="Report GNU-only commands in shipped shell code.")
    parser.add_argument("--root", required=True, help="repository root to scan")
    root = Path(parser.parse_args(argv).root)
    if not root.is_dir():
        fail_usage(parser, f"root is not a directory: {root}")
    try:
        files = scope_files(root)
        sources = [(path, path.read_bytes().decode("utf-8", "surrogateescape")) for path in files]
    except OSError as error:
        fail_usage(parser, f"root is not readable: {error}")
    output = [f"{path.relative_to(root).as_posix()}:{item.line}: {item.form}"
              for path, text in sources for item in scan_text(text)]
    for line in output:
        print(line)
    return 1 if output else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
