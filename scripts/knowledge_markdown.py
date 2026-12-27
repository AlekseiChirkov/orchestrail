"""The structure of a shared knowledge file: its headings, sections, entries and tables.

A file is clear only if every line that opens or ends a block, or that can be a heading, an underline, an
entry or a row, has a form of this list. Any other form is a problem, which names the line to correct:

- A heading is a line in the first column with one to six `#`. Underlined and HTML headings are refused,
  because the line of an underlined one shows its text only together with the next line.
- An underline is a divider below a blank or hidden line, a heading, a quote, a divider or a list item that
  no text above can continue into. Below everything else it may turn text into a heading.
- A code block begins at a mark in the first column, behind up to three spaces, or behind list markers with
  spaces. Marks whose place depends on a list, a tag or another mark above them are refused.
- A comment or raw HTML block begins in the first column, with nothing behind its end. Every list item and
  quote ends before a text in the first column, so nothing else can end such a block early.
- A quote has its marks in one column, and its text is clear by the same list.
- A table has a border at the left of every row and no text directly around it.
- A tag in the first column may take in the lines directly below it, so no structure begins there.

Code, comments and raw blocks are hidden, because their text is no structure. A line that may show a
heading, an entry or a key in a form that is not known is a problem for the change that looks for it.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import html
import re
import sys
import unicodedata


UNCLEAR = "structure-unclear"
QUOTE_DEPTH = 3
MARKER = r"(?:[-*+]|[0-9]{1,9}[.)])"
LIST_LINE = re.compile(rf"{MARKER}(?:[ \t]|$)")
# The list markers in front of a block that begins on their line.
LIST_PREFIX = re.compile(rf"(?:{MARKER} {{1,4}}(?! ))+")
WIDE_PREFIX = re.compile(rf"(?:{MARKER}[ \t]+)+")
# Only these begin a list below a text; another number or an empty item continues the text.
INTERRUPTING_ITEM = re.compile(r"(?:[-*+]|0*1[.)])[ \t]+[^ \t]")
# A line that begins another entry, and so ends the one above it.
ENTRY_START = re.compile(rf"{LIST_LINE.pattern}|(?:\[[^\]]+\]|\S+) \| ")
# Everything that can stand between the beginning of a line and the text that it shows.
LINE_PREFIX = re.compile(rf"(?:[ \t>|]|{MARKER}(?=[ \t]|$)|\[[ xX]\](?=[ \t]))*")
# The forms of inline text whose shown words are known. Every other form of HTML, link or image is not.
KNOWN_LINK = re.compile(r"(?<!!)\[([^\[\]<>]*)\]\(([^()\s<>]*)\)")
KNOWN_TITLE = re.compile(r"[*_`~\\]*\[([^\[\]<>]*)\](?:\(([^()\s<>]*)\))?(?![\[(])")
HIDING = re.compile(r"<|!\[|\[\^|\]\[|\]\(")
DROPPED = re.compile(r"<[^<>]*>|!\[[^\[\]]*\]|(?<=\])\((?:[^()]|\([^()]*\))*\)|(?<=\])\[[^\[\]]*\]")
MARKS = re.compile(r"[\[\]*_`~\\]")
HTML_HEADING = re.compile(r"<h[1-6](?:[\s>/]|$)", re.IGNORECASE)
DEFINITION = re.compile(r"\[[^\]]*\]:")
LOOSE_RULE = re.compile(r" {0,3}[-:|][ \t:|-]*")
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
    end_mark: re.Pattern[str] | None = None


@dataclass
class Above:
    """What the lines above may leave open, so that the next line can belong to it."""

    text: bool = False
    tag: bool = False
    tag_in_item: bool = False
    indented_mark: bool = False


class Document:
    """The lines of one file. A hidden line has no visible text, and an unclear file has a problem."""

    def __init__(self, content: str, *, depth: int = 0) -> None:
        self.depth = depth
        self.lines = re.findall(r"[^\n]*\n|[^\n]+", content)
        self.line_break = "\r\n" if self.lines and self.lines[0].endswith("\r\n") else "\n"
        self.visible: list[str | None] = []
        self.quoted_code: set[int] = set()
        self.problem = ""
        if content.startswith("\ufeff"):
            self.doubt(0, "a byte order mark")
        self.read_lines()
        self.read_quotes()

    def doubt(self, index: int, problem: str) -> None:
        self.problem = self.problem or at_line(index, problem)

    def read_lines(self) -> None:
        block, above = None, Above()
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
                if self.ends_block(block, index, indent, body):
                    block = None
                continue
            hidden = False
            if body:
                self.check_heading(index, indent, body, above)
                self.check_place(index, indent, body, above)
                if indent < 4:
                    block, hidden = self.opened_block(index, indent, body, above)
            self.visible.append(None if hidden else line)
            above.tag = bool(body) and (above.tag or not hidden and indent < 4 and TAG.match(body) is not None)
            above.text = not hidden and may_open_text(indent, body, above.text)
        if block and not block.in_list:
            self.doubt(block.opened, "a code block, comment or raw block without an end")

    def check_heading(self, index: int, indent: int, body: str, above: Above) -> None:
        """Refuse a heading that is no `#` line in the first column."""
        if indent and indent < 4 and heading_level(body):
            self.doubt(index, "an indented heading")
        if indent < 4 and is_underline(body) and above.text:
            self.doubt(index, "an underlined heading or front matter")
        if indent and self.shows_text(index - 1) and is_underline(body.lstrip("> \t") or "text"):
            self.doubt(index, "an underlined heading in a list or behind spaces")
        if indent < 4 and HTML_HEADING.search(body):
            self.doubt(index, "a heading in HTML")

    def check_place(self, index: int, indent: int, body: str, above: Above) -> None:
        """Refuse structure that may belong to a tag or a code block above it."""
        if above.tag and indent < 4 and has_structure(body):
            self.doubt(index, "a heading, entry, row or block directly below an HTML tag")
        if not indent:
            above.tag_in_item = above.indented_mark = False
        inner = body[LINE_PREFIX.match(body).end():]
        if fence_mark(inner):
            if above.tag_in_item and indent:
                self.doubt(index, "a code block that may be part of an HTML tag above it")
            if above.indented_mark and indent < 4:
                self.doubt(index, "a code block that may end another one with more indentation")
            above.indented_mark = above.indented_mark or indent > 3
        above.tag_in_item = above.tag_in_item or TAG.match(inner) is not None

    def ends_block(self, block: Block, index: int, indent: int, body: str) -> bool:
        if body and block.ends(indent, body):
            self.check_raw_end(index, body, block)
            return True
        if block.indent and not block.in_list and indent > 3 and block.ends(0, body):
            self.doubt(index, "a code mark that ends the block only in a list")
        return False

    def check_raw_end(self, index: int, body: str, block: Block) -> None:
        if block.end_mark and body[block.end_mark.search(body).end():].strip(" \t"):
            self.doubt(index, "text behind the end of a comment or raw block")

    def read_quotes(self) -> None:
        """Read the text of quotes like a file, and collect their hidden lines."""
        start = 0
        while start < len(self.lines):
            stop = start
            while stop < len(self.lines) and is_quote(self.visible[stop]):
                stop += 1
            if len({indentation(self.visible[index] or "")[0] for index in range(start, stop)}) > 1:
                self.doubt(start, "a quote with marks in different columns")
            if stop > start and stop < len(self.lines) and (self.visible[stop] or "").lstrip(" \t").startswith(">"):
                self.doubt(stop, "a quote mark that may be code")
            if stop > start and self.depth == QUOTE_DEPTH:
                self.doubt(start, "too many quotes inside each other")
            elif stop > start:
                text = "\n".join(quoted(self.visible[index] or "") for index in range(start, stop))
                quote = Document(text, depth=self.depth + 1)
                if quote.problem:
                    self.doubt(start, f"a quote with an unclear structure; in the quote, {quote.problem}")
                self.quoted_code |= {start + index for index, line in enumerate(quote.visible)
                                     if line is None or index in quote.quoted_code}
            start = max(stop, start + 1)

    def opened_block(self, index: int, indent: int, body: str, above: Above) -> tuple[Block | None, bool]:
        """Return the block that a line leaves open, and whether the line is hidden itself."""
        match = LIST_PREFIX.match(body)
        prefix = match[0] if match else ""
        if mark := fence_mark(body[len(prefix):]):
            below_text = above.text or indent > 0 and self.shows_text(index - 1)
            if prefix and below_text and not INTERRUPTING_ITEM.match(body):
                self.doubt(index, "a code block on a list number that may continue the text above")
            floor = indent + len(prefix)
            return Block(index, floor, bool(prefix), fence_end(mark, floor if prefix else 0)), not prefix
        wide = WIDE_PREFIX.match(body)
        if wide and "\t" in wide[0] and fence_mark(body[wide.end():]):
            self.doubt(index, "a code block behind a list marker and a tab")
        rest = body[wide.end():] if wide else body
        for start, end in RAW_BLOCKS:
            if start.match(rest):
                closed = end.search(rest)
                if indent == 0 and not wide:
                    block = Block(index, 0, False, lambda _, text: end.search(text) is not None, end)
                    if closed:
                        self.check_raw_end(index, body, block)
                    return None if closed else block, True
                if not closed:
                    self.doubt(index, "a comment or raw block that begins in a list or behind spaces")
        return None, False

    def shows_text(self, index: int) -> bool:
        return index >= 0 and bool((self.visible[index] or "").strip(" \t"))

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
            if heading_parts(line) == wanted:
                found.append(index)
            elif line and "#" in line and index not in self.quoted_code and shows_heading(line, *wanted):
                raise unclear(index, f"another spelling of the heading {heading}, or a line that may show it")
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
            if index not in inside and indent < 4 and "|" in body and LOOSE_RULE.fullmatch(self.visible[index] or ""):
                raise unclear(index, "a table without a border at the left")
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
        # From this column on, a line is text of the item above and no entry of its own.
        found, content = [], sys.maxsize
        for index in range(start, stop):
            line = self.visible[index]
            if self.is_blank(index) or index in self.quoted_code:
                continue
            if line is None or LOOSE_RULE.fullmatch(line.strip(" \t")):
                content = sys.maxsize  # A block may end the item, and the rows of a table are no text of it.
                continue
            if indentation(line)[0] >= content:
                continue
            content = content_column(line)
            if self.shows_text(index - 1) and not INTERRUPTING_ITEM.match(indentation(line)[1]):
                content = sys.maxsize  # The number continues the text above and begins no item.
            if begins_entry(line, key):
                found.append((index, self.entry_end(index, stop)))
            elif shows_entry(line, key):
                raise unclear(index, f"another spelling of the entry {key}, or a line that may show it")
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


def may_open_text(indent: int, body: str, open_text: bool) -> bool:
    """Tell whether a paragraph may be open below a visible line. Only known forms end or exclude one."""
    if not body or indent == 0 and (heading_level(body) or body[0] == ">" or INTERRUPTING_ITEM.match(body)):
        return False
    if indent == 0 and is_divider(body):
        return False
    return open_text if indent == 0 and LIST_LINE.match(body) else True


def content_column(line: str) -> int:
    """Return the indentation from which on further lines are text of an item and no entries of their own.

    Only an item that shows words on its first line has such text.
    """
    indent, body = indentation(line)
    match = WIDE_PREFIX.match(body)
    text = body[match.end():] if match else ""
    if not re.search(r"\w", DROPPED.sub("", text)) or DEFINITION.match(text):
        return sys.maxsize
    return indent + len(match[0].expandtabs(4))


def is_quote(line: str | None) -> bool:
    indent, body = indentation(line or "")
    return indent < 4 and body.startswith(">")


def quoted(line: str) -> str:
    return line.lstrip(" \t")[1:].removeprefix(" ")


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


# The text that a reader sees


def known_target(target: str | None) -> bool:
    """Check the original destination before decoding can introduce a false end of the link."""
    if not target:
        return True
    decoded = unicodedata.normalize("NFKC", html.unescape(target))
    return not target.endswith("\\") and ")" not in decoded and "%29" not in decoded


def shown(text: str) -> tuple[str, bool]:
    """Return text with its references, links and Unicode forms resolved, and whether that is all it shows."""
    text = KNOWN_LINK.sub(lambda match: match[1] if known_target(match[2]) else match[0], text)
    text = unicodedata.normalize("NFKC", html.unescape(text))
    text = "".join("-" if (kind := unicodedata.category(character)) == "Pd" else "" if kind == "Cf" else character
                   for character in text)
    return text, HIDING.search(text) is None


def bare(text: str) -> str:
    return " ".join(MARKS.sub("", text).split())


def readings(text: str) -> set[str]:
    """Return the words of a text of unknown form: with its links and tags, without them, and split at them."""
    return {f" {' '.join(re.findall(r'[^\W_]+', MARKS.sub(gap, form)))} "
            for form in (text, DROPPED.sub("", text), DROPPED.sub(" ", text)) for gap in ("", " ")}


def may_show(text: str, wanted: str) -> bool:
    """Tell whether two texts may look the same. Where a form is unknown, common words are enough."""
    (text, certain), (wanted, clear) = shown(text), shown(wanted)
    if bare(text).replace(" ", "") == bare(wanted).replace(" ", ""):
        return True
    return not certain and contains(text, wanted) or not clear and contains(wanted, text)


def contains(text: str, wanted: str) -> bool:
    return any(words in reading or not words.strip() for reading in readings(text) for words in readings(wanted))


def number_runs(text: str) -> set[str]:
    """Return every number that a text may show."""
    return {number for words in readings(shown(text)[0]) | readings(text) for number in re.findall(r"[0-9]+", words)}


def shows_heading(line: str, level: int, wanted: str) -> bool:
    """Tell whether a line may show a heading of that level, in a list or a quote too."""
    body = line[LINE_PREFIX.match(line).end():]
    parts = heading_parts(body) or (len(body) - len(body.lstrip("#")), body.lstrip("#"))
    return parts[0] == level and may_show(parts[1], wanted)


def shows_entry(line: str, key: str) -> bool:
    """Tell whether a line may show the key at its beginning. A name in brackets has to be the whole key."""
    head = line[LINE_PREFIX.match(line).end():].partition(" | ")[0]
    if (title := KNOWN_TITLE.match(head)) and known_target(title[2]):
        return may_show(title[1], key)
    (text, certain), (name, clear) = shown(head), shown(key)
    if not (certain and clear):
        return contains(text, name)
    text, name = bare(text), bare(name)
    return text.startswith(name) and re.match(r"[\w./-]", text[len(name):]) is None


def begins_entry(line: str, key: str) -> bool:
    """Tell whether a line begins the entry of a key, with or without a list marker or brackets."""
    name = re.escape(key)
    return re.match(rf"(?:[-*+] )?(?:\[{name}\]|{name}(?![\w./-]))", line) is not None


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
