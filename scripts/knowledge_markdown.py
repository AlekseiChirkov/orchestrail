"""The structure of a shared knowledge file: its headings, sections, entries and tables.

The reading follows Markdown where one line and its open block decide the meaning. Code, comments and
other raw blocks are hidden, because their text is no structure. Where a reader of Markdown might see
another structure than this module, the file is unclear, and its problem names the line to correct.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import re
import unicodedata


UNCLEAR = "structure-unclear"
MARKER = r"(?:[-*+]|[0-9]{1,9}[.)])"
LIST_LINE = re.compile(rf"{MARKER}(?:[ \t]|$)")
# The list markers in front of a block that begins on their line.
LIST_PREFIX = re.compile(rf"(?:{MARKER} {{1,4}}(?! ))+")
WIDE_PREFIX = re.compile(rf"(?:{MARKER}[ \t]+)+")
LATER_NUMBER = re.compile(r"(?!0*1[.)])[0-9]")
# A line that begins another entry, and so ends the one above it.
ENTRY_START = re.compile(rf"{LIST_LINE.pattern}|(?:\[[^\]]+\]|\S+) \| ")
# Marks that can precede the key of an entry without being part of its text.
DECORATION = re.compile(rf"[ \t]*(?:>[ \t]*)*(?:{MARKER}[ \t]+)*(?:\[[ xX]\][ \t]+)?([\[*_`~|\\ \t]*)")
CELL_BORDER = re.compile(r"(?<!\\)\|")
CELL_RULE = re.compile(r":?-+:?")
RAW_TAGS = r"(?:script|pre|style|textarea)"
# The beginning and the end of blocks whose text Markdown does not read, not even over blank lines.
RAW_BLOCKS = tuple((re.compile(start, re.IGNORECASE), re.compile(end, re.IGNORECASE)) for start, end in (
    (rf"<{RAW_TAGS}(?:[\s>]|$)", rf"</{RAW_TAGS}>"), ("<!--", "-->"), (r"<\?", r"\?>"),
    (r"<!\[CDATA\[", r"\]\]>"), ("<![a-z]", ">"),
))
TAG = re.compile(r"</?[A-Za-z][A-Za-z0-9-]*(?:[\s/>]|$)")


class Mismatch(Exception):
    """A change does not fit the content of its file."""

    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(detail)
        self.reason = reason
        self.detail = detail


def unclear(index: int, problem: str) -> Mismatch:
    return Mismatch(UNCLEAR, at_line(index, problem))


def at_line(index: int, problem: str) -> str:
    return f"line {index + 1}: {problem}"


@dataclass(frozen=True)
class Block:
    """An open block. A line with less indentation lies outside it."""

    opened: int
    indent: int
    in_list: bool
    ends: Callable[[int, str], bool]


class Document:
    """The lines of one file. A hidden line has no visible text, and an unclear file has a problem."""

    def __init__(self, content: str) -> None:
        self.lines = re.findall(r"[^\n]*\n|[^\n]+", content)
        self.line_break = "\r\n" if self.lines and self.lines[0].endswith("\r\n") else "\n"
        self.visible: list[str | None] = []
        self.problem = ""
        if content.startswith("\ufeff"):
            self.doubt(0, "a byte order mark")
        self.read_lines()

    def doubt(self, index: int, problem: str) -> None:
        self.problem = self.problem or at_line(index, problem)

    def read_lines(self) -> None:
        block, below_tag = None, False
        for index, raw in enumerate(self.lines):
            line = raw.removesuffix("\n").removesuffix("\r")
            if "\r" in line:
                self.doubt(index, "a carriage return without a line feed")
            indent, body = indentation(line)
            if block and body and indent < block.indent:
                if not block.in_list:
                    self.doubt(index, "text left of the code block or raw block around it")
                block = None
            if block:
                self.visible.append(None)
                if body and block.ends(indent, body):
                    block = None
                continue
            below_tag = below_tag and bool(body)
            if below_tag and indent < 4 and has_structure(body):
                self.doubt(index, "a heading, entry, row or block directly below an HTML tag")
            hidden = False
            if body and indent < 4:
                block, hidden = self.opened_block(index, indent, body)
                below_tag = below_tag or not hidden and TAG.match(body) is not None
                self.check_heading(index, indent, body)
            self.visible.append(None if hidden else line)
        if block and not block.in_list:
            self.doubt(block.opened, "a code block, comment or raw block without an end")

    def opened_block(self, index: int, indent: int, body: str) -> tuple[Block | None, bool]:
        """Return the block that a line leaves open, and whether the line is hidden itself."""
        match = LIST_PREFIX.match(body)
        prefix = match[0] if match else ""
        if mark := fence_mark(body[len(prefix):]):
            if LATER_NUMBER.match(prefix) and self.continues_text(index):
                self.doubt(index, "a code block on a list number that may continue the text above")
            floor = indent + len(prefix)
            return Block(index, floor, bool(prefix), fence_end(mark, floor if prefix else 0)), not prefix
        wide = WIDE_PREFIX.match(body)
        if wide and "\t" in wide[0] and fence_mark(body[wide.end():]):
            self.doubt(index, "a code block behind a list marker and a tab")
        for start, end in RAW_BLOCKS:
            if start.match(body):
                if end.search(body):
                    return None, True
                return Block(index, 0, False, lambda _, text: end.search(text) is not None), True
        return None, False

    def continues_text(self, index: int) -> bool:
        """Tell whether the line above may be a paragraph that this line continues or underlines."""
        above = self.visible[index - 1] if index else None
        indent, body = indentation(above or "")
        if not body or indent == 0 and LIST_LINE.match(body):
            return False
        return indent > 3 or not (heading_level(body) or body[0] == ">" or is_divider(body))

    def check_heading(self, index: int, indent: int, body: str) -> None:
        if indent and heading_level(body):
            self.doubt(index, "an indented heading")
        if is_underline(body) and self.continues_text(index):
            self.doubt(index, "an underlined heading or front matter")

    def text(self, start: int, stop: int) -> str:
        return trimmed("".join(self.lines[start:stop]))

    def is_blank(self, index: int) -> bool:
        return not self.lines[index].strip(" \t\r\n")

    def last_text(self, start: int, stop: int) -> int:
        """Return the end of a range without the blank lines at its end."""
        while stop > start and self.is_blank(stop - 1):
            stop -= 1
        return stop

    def section(self, heading: str) -> tuple[int, int] | None:
        """Return the range below a heading, up to the next one of the same or a higher level."""
        wanted, found = heading_parts(heading), []
        for index, line in enumerate(self.visible):
            if line and line.startswith("#"):
                if heading_parts(line) == wanted:
                    found.append(index)
                elif loose(line).rstrip("#") == loose(heading).rstrip("#"):
                    raise unclear(index, f"another spelling of the heading {heading}")
        if len(found) > 1:
            raise Mismatch("anchor-repeated", f"The heading occurs {len(found)} times: {heading}")
        if not found:
            return None
        start = found[0] + 1
        levels = range(1, heading_level(heading) + 1)
        return start, next((index for index in range(start, len(self.lines))
                            if heading_level(self.visible[index]) in levels), len(self.lines))

    def tables(self, start: int, stop: int) -> list[tuple[int, int]]:
        """Return the range of every table: its header, its rule and its rows."""
        found, first = [], start
        while start < stop:
            end = start
            while end < stop and (self.visible[end] or "").startswith("|"):
                end += 1
            if end - start > 1 and is_table_rule(self.visible[start] or "", self.visible[start + 1] or ""):
                found.append((start, end))
            start = end + 1
        if found:
            self.check_tables(found, first, stop)
        return found

    def check_tables(self, tables: list[tuple[int, int]], start: int, stop: int) -> None:
        """Refuse tables that may begin or end at another line than it seems."""
        inside = {index for header, end in tables for index in range(header, end)}
        for index in range(start, stop):
            indent, body = indentation(self.visible[index] or "")
            if index not in inside and indent < 4 and body.startswith("|"):
                raise unclear(index, "a row outside a table")
        for header, end in tables:
            above = self.visible[header - 1] if header else None
            if above and not self.is_blank(header - 1) and not heading_level(above):
                raise unclear(header - 1, "text directly above a table")
            if end < len(self.lines) and not self.is_blank(end) and not heading_level(self.visible[end]):
                raise unclear(end, "text directly below a table")

    def entry_end(self, start: int, stop: int) -> int:
        """Return the end of an entry: further lines and indented paragraphs and blocks belong to it."""
        index = start + 1
        while index < stop:
            if self.is_blank(index):
                following = next((other for other in range(index, stop) if not self.is_blank(other)), stop)
                if following == stop or self.lines[following][0] not in " \t":
                    return index
                index = following
            elif self.lines[index][0] not in " \t":
                line = self.visible[index]
                if line is None or heading_level(line) or ENTRY_START.match(line):
                    return index
            index += 1
        return stop

    def entries(self, start: int, stop: int, key: str) -> list[tuple[int, int]]:
        """Return the range of every entry with a key. A line that only shows the same key is unclear."""
        found, end = [], start
        for index in range(start, stop):
            line = self.visible[index]
            if not line or indentation(line)[0] > 3 or index < end and line[0] in " \t":
                continue
            if begins_entry(line, key) or ENTRY_START.match(line):
                end = self.entry_end(index, stop)
            if begins_entry(line, key):
                found.append((index, end))
            elif shows_key(line, key):
                raise unclear(index, f"another spelling of the entry {key}")
        return found

    def replaced(self, start: int, stop: int, text: str) -> str:
        """Return the content with other text in a range, which keeps its last line break or lack of one."""
        last = self.lines[stop - 1]
        ending = last[len(last.rstrip("\r\n")):]
        return "".join((*self.lines[:start], text.replace("\n", self.line_break), ending, *self.lines[stop:]))

    def inserted(self, index: int, text: str, *, apart: bool = True) -> str:
        """Return the content with new lines at an index, set apart by blank lines unless they are table rows."""
        following = next((other for other in range(index, len(self.lines)) if not self.is_blank(other)), None)
        if apart and following is not None and self.lines[following][0] in " \t":
            raise unclear(following, "indented text that would continue the new text above it")
        above, below = "".join(self.lines[:index]), "".join(self.lines[index:])
        if above and not above.endswith("\n"):
            above += self.line_break
        if apart and index and not self.is_blank(index - 1):
            above += self.line_break
        if apart and below and not self.is_blank(index):
            below = self.line_break + below
        return above + text.replace("\n", self.line_break) + self.line_break + below


# Lines


def indentation(line: str) -> tuple[int, str]:
    """Return the columns in front of the text of a line, and that text."""
    body = line.lstrip(" \t")
    return (len(line[:len(line) - len(body)].expandtabs(4)), body) if body else (0, "")


def fence_mark(body: str) -> str:
    """Return the mark that opens a code block. Backticks behind it make it code in a line of text."""
    size = len(body) - len(body.lstrip(body[:1]))
    if size < 3 or body[0] not in "`~" or body[0] == "`" and "`" in body[size:]:
        return ""
    return body[:size]


def fence_end(mark: str, floor: int) -> Callable[[int, str], bool]:
    """Return a test for the line that closes a code block: a mark of at least that length and nothing else."""
    def ends(indent: int, body: str) -> bool:
        text = body.rstrip(" \t")
        return floor <= indent <= floor + 3 and len(text) >= len(mark) and not text.strip(mark[0])
    return ends


def has_structure(body: str) -> bool:
    return bool(heading_level(body) or fence_mark(body) or ENTRY_START.match(body) or body.startswith("|")
                or any(start.match(body) for start, _ in RAW_BLOCKS))


def is_underline(body: str) -> bool:
    text = body.rstrip(" \t")
    return not text.strip("=") or not text.strip("-")


def is_divider(body: str) -> bool:
    text = body.replace(" ", "").replace("\t", "")
    return len(text) >= 3 and text[0] in "-*_" and not text.strip(text[0])


def heading_parts(line: str | None) -> tuple[int, str] | None:
    """Return the level and the text of a heading, without the marks that can close it."""
    text = (line or "").lstrip("#")
    level = len(line or "") - len(text)
    if not 1 <= level <= 6 or text and text[0] not in " \t":
        return None
    text = text.strip(" \t")
    unclosed = text.rstrip("#")
    return level, text if unclosed and unclosed[-1] not in " \t" else unclosed.rstrip(" \t")


def heading_level(line: str | None) -> int:
    """Return the level of a heading, or 0 for every other line."""
    parts = heading_parts(line)
    return parts[0] if parts else 0


def trimmed(text: str) -> str:
    """Return text with plain line breaks and without those around it."""
    return text.replace("\r\n", "\n").strip("\n")


def loose(text: str) -> str:
    """Return text without what Markdown does not show: emphasis, links, escapes and spaces."""
    text = re.sub(r"\]\([^()]*\)", "", unicodedata.normalize("NFC", text))
    return re.sub(r"[\[\]*_`~\\\s]", "", text)


def begins_entry(line: str, key: str) -> bool:
    """Tell whether a line begins the entry of a key, with or without a list marker or brackets."""
    name = re.escape(key)
    return re.match(rf"(?:[-*+] )?(?:\[{name}\]|{name}(?![\w./-]))", line) is not None


def shows_key(line: str, key: str) -> bool:
    """Tell whether a line begins with a key when its marks and its Unicode form do not count.

    A name in brackets, such as the title of a link, has to be the whole key.
    """
    line, key = unicodedata.normalize("NFC", line), unicodedata.normalize("NFC", key)
    marks = DECORATION.match(line)
    name, shown = key.lstrip("[*_`~|\\ \t"), line[marks.end():]
    end = r"[_*`~]*\]" if "[" in marks[1] else r"[_*`~]*(?![\w./-])"
    return bool(name) and shown.startswith(name) and re.match(end, shown[len(name):]) is not None


# Table rows


def cell_ranges(row: str) -> list[tuple[int, int]]:
    borders = [match.start() for match in CELL_BORDER.finditer(row)]
    if row[borders[-1] + 1:].strip():
        borders.append(len(row))
    return [(start + 1, stop) for start, stop in zip(borders, borders[1:])]


def cells(row: str) -> list[str]:
    return [row[start:stop].strip() for start, stop in cell_ranges(row)]


def is_table_rule(header: str, line: str) -> bool:
    """Tell whether a line below a header makes both the beginning of a table."""
    rule = cells(line) if line.startswith("|") else []
    return bool(rule) and len(rule) == len(cells(header)) and all(CELL_RULE.fullmatch(cell) for cell in rule)


def is_row(text: str) -> bool:
    """Tell whether text is one complete table row."""
    row = text.rstrip()
    return len(text.splitlines()) == 1 and row.startswith("|") and row.endswith("|") \
        and CELL_BORDER.search(row, 1) is not None
