"""A replay of Zed's auto-indent, to test languages/smv/indents.scm without running Zed.

Ported from Buffer::suggest_autoindents in Zed's crates/language/src/buffer.rs:
https://github.com/zed-industries/zed/blob/main/crates/language/src/buffer.rs

Ported: the @indent, @start, @end and @outdent captures, the increase_indent_pattern and decrease_indent_pattern line rules, the (ERROR) guard, and Zed's default auto_indent_using_last_non_empty_line = true. The decrease_indent_patterns rules and the suffixed @start captures are not ported.

How Zed indents a line: relative to the previous non-blank line, one level deeper if a range from indents.scm starts on that line and continues past this one, or back to the start of the range that ends between the two lines. The line rules add a level after a line matching increase_indent_pattern and remove one on a line matching decrease_indent_pattern. When an edit changes a line's suggestion, Zed applies the new one unless the line has just ended up inside an ERROR node.
"""
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

import tree_sitter_smv
from tree_sitter import Language, Parser, Query, QueryCursor

ZED_VERSION = "main"

LANGUAGE = Language(tree_sitter_smv.language())
PARSER = Parser(LANGUAGE)
ERROR_QUERY = Query(LANGUAGE, "(ERROR) @error")
CONFIG = tomllib.loads((Path(__file__).resolve().parent.parent / "languages" / "smv" / "config.toml").read_text())
TAB_SIZE = CONFIG.get("tab_size", 4)

INCREASE_INDENT = CONFIG.get("increase_indent_pattern")
DECREASE_INDENT = CONFIG.get("decrease_indent_pattern")
INCREASE_RE = re.compile(INCREASE_INDENT) if INCREASE_INDENT else None
DECREASE_RE = re.compile(DECREASE_INDENT) if DECREASE_INDENT else None
DECREASE_RULES = [
    (re.compile(rule["pattern"]), rule["valid_after"])
    for rule in CONFIG.get("decrease_indent_patterns", [])
]

OPEN = {"{": "}", "(": ")", "[": "]"}
CLOSE = {close: open for open, close in OPEN.items()}

LESS, EQUAL, GREATER = "less", "equal", "greater"


def indent_len(line):
    return len(line) - len(line.lstrip(" \t"))


def is_blank(line):
    return not line.strip()


def point(p):
    return (p.row, p.column)


@dataclass
class Suggestion:
    basis_row: int
    delta: str  # LESS, EQUAL or GREATER
    within_error: bool


class Snapshot:
    """A parsed buffer with the indent ranges and error ranges Zed derives from it."""

    def __init__(self, lines, query):
        self.lines = lines
        self.tree = PARSER.parse("\n".join(lines).encode())
        self.start_positions = []
        self.ranges = self._indent_ranges(query)
        self.errors = [
            (point(node.start_point), point(node.end_point))
            for _, captures in QueryCursor(ERROR_QUERY).matches(self.tree.root_node)
            for node in captures["error"]
        ]

    def _indent_ranges(self, query):
        ranges = []
        outdents = []
        self.start_positions = []
        for _, captures in QueryCursor(query).matches(self.tree.root_node):
            start = end = None
            for node in captures.get("indent", []):
                start = start or point(node.start_point)
                end = end or point(node.end_point)
            for node in captures.get("start", []):
                start = point(node.end_point)
            for node in captures.get("end", []):
                end = point(node.start_point)
            for node in captures.get("outdent", []):
                outdents.append(point(node.start_point))
            for name, nodes in captures.items():
                if name.startswith("start."):
                    for node in nodes:
                        self.start_positions.append((point(node.start_point), name[len("start."):]))
            if start is None or end is None or start[0] == end[0]:
                continue
            for existing in ranges:
                if existing[0] == start:
                    existing[1] = max(existing[1], end)
                    break
            else:
                ranges.append([start, end])
        ranges.sort()
        # Zed truncates the innermost range containing an outdent position.
        for position in sorted(outdents):
            for existing in reversed(ranges):
                if existing[0] <= position < existing[1]:
                    existing[1] = position
                    break
        return ranges

    def _prev_non_blank_row(self, row):
        while row > 0:
            row -= 1
            if not is_blank(self.lines[row]):
                return row
        return None

    def _indent_changes(self, from_row, end_row):
        """The rows the line rules change, as (row, direction) pairs.

        Zed scans the lines from the previous non-blank row, not from the first
        row being indented, so a rule that matches the line above still counts.
        """
        changes = []
        for row in range(from_row, end_row):
            line = self.lines[row]
            if DECREASE_RE is not None and DECREASE_RE.search(line):
                changes.append((row, LESS))
            if INCREASE_RE is not None and INCREASE_RE.search(line):
                changes.append((row + 1, GREATER))
        return changes

    def _regex_outdents(self, first_row, end_row):
        """The row each row outdents to, from the decrease_indent_patterns rules.

        A rule names the tokens it may follow. The basis row is the last
        @start.<token> capture above the row that is not indented further than
        the row itself.
        """
        outdents = {}
        last_seen = {}
        positions = sorted(self.start_positions)
        index = 0
        for row in range(first_row, end_row):
            line = self.lines[row]
            row_start_column = indent_len(self.lines[row])
            while index < len(positions) and positions[index][0][0] < row:
                start, suffix = positions[index]
                last_seen.setdefault(suffix, []).append(start)
                index += 1
            for pattern, valid_after in DECREASE_RULES:
                if not pattern.search(line):
                    continue
                candidates = [
                    start
                    for suffix in valid_after
                    for start in last_seen.get(suffix, [])
                    if start[1] <= row_start_column
                ]
                if candidates:
                    outdents[row] = max(candidates)[0]
                break
        return outdents

    def suggest(self, first_row, end_row):
        prev_row = self._prev_non_blank_row(first_row) or 0
        prev_row_start = (prev_row, indent_len(self.lines[prev_row]))
        changes = self._indent_changes(prev_row, end_row)
        regex_outdents = self._regex_outdents(prev_row, end_row)
        suggestions = []
        for row in range(first_row, end_row):
            row_start = (row, indent_len(self.lines[row]))
            indent_from_prev = False
            outdent_from_prev = False
            from_regex = False
            outdent_to = None
            for change_row, direction in changes:
                if change_row > row:
                    break
                if change_row < row:
                    continue
                if direction == LESS:
                    outdent_from_prev = True
                    from_regex = True
                else:
                    indent_from_prev = True
                    from_regex = True
            for start, end in self.ranges:
                if start[0] >= row:
                    break
                if start[0] == prev_row and end > row_start:
                    indent_from_prev = True
                if end > prev_row_start and end <= row_start:
                    outdent_to = start[0] if outdent_to is None else min(outdent_to, start[0])
            if row in regex_outdents:
                indent_from_prev = False
                outdent_to = regex_outdents[row]
                from_regex = True
            within_error = any(start[0] < row and end > row_start for start, end in self.errors)
            if outdent_to == prev_row or (outdent_from_prev and indent_from_prev):
                suggestion = Suggestion(prev_row, EQUAL, within_error and not from_regex)
            elif indent_from_prev:
                suggestion = Suggestion(prev_row, GREATER, within_error and not from_regex)
            elif outdent_to is not None and outdent_to < prev_row:
                suggestion = Suggestion(outdent_to, EQUAL, within_error and not from_regex)
            elif outdent_from_prev:
                suggestion = Suggestion(prev_row, LESS, within_error and not from_regex)
            else:
                suggestion = Suggestion(prev_row, EQUAL, within_error and not from_regex)
            suggestions.append(suggestion)
            prev_row, prev_row_start = row, row_start
        return suggestions

    def resolve(self, suggestion, computed=None):
        base = (computed or {}).get(suggestion.basis_row, indent_len(self.lines[suggestion.basis_row]))
        if suggestion.delta == GREATER:
            return base + TAB_SIZE
        if suggestion.delta == LESS:
            return max(0, base - TAB_SIZE)
        return base


def per_line(lines, query):
    """Indent Zed suggests for each line when every other line is already correct."""
    snapshot = Snapshot(lines, query)
    return {
        row: snapshot.resolve(snapshot.suggest(row, row + 1)[0])
        for row, line in enumerate(lines)
        if not is_blank(line)
    }


def auto_indent(lines, query):
    """Indent of each line after select all + `editor: auto indent`."""
    snapshot = Snapshot(lines, query)
    computed = {}
    for row, suggestion in enumerate(snapshot.suggest(0, len(lines))):
        computed[row] = snapshot.resolve(suggestion, computed)
    return {row: indent for row, indent in computed.items() if not is_blank(lines[row])}


def typing(lines, query):
    """Type each line key by key after pressing Enter at the end of the previous line, with the previous lines correct.

    Returns, for each line, the indent it has after every keystroke from the first character on: the first wrong one if any, otherwise the final one, with the typed text at that moment.
    """
    results = {}
    for row, line in enumerate(lines):
        if row == 0 or is_blank(line):
            continue
        previous = lines[:row]
        content = line.lstrip(" \t")
        want = indent_len(line)

        # Enter inserts a new line, which always takes the suggestion.
        snapshot = Snapshot(_typed_buffer(previous, row, indent_len(previous[-1]), ""), query)
        indent = snapshot.resolve(snapshot.suggest(row, row + 1)[0])
        before = Snapshot(_typed_buffer(previous, row, indent, ""), query)
        old = before.suggest(row, row + 1)[0]

        result = None
        for typed in range(1, len(content) + 1):
            after = Snapshot(_typed_buffer(previous, row, indent, content[:typed]), query)
            new = after.suggest(row, row + 1)[0]
            new_indent = after.resolve(new)
            if new_indent != before.resolve(old) and (not new.within_error or old.within_error):
                indent = new_indent
                after = Snapshot(_typed_buffer(previous, row, indent, content[:typed]), query)
                new = after.suggest(row, row + 1)[0]
            before, old = after, new
            if indent != want:
                result = (indent, content[:typed])
                break
        results[row] = result or (indent, content)
    return results


def _typed_buffer(previous, row, indent, typed):
    """The buffer while `typed` is typed on `row`, with brackets auto-closed as Zed does.

    Closers for brackets opened on this row follow the cursor. Closers for brackets opened on earlier rows sit on their own lines below, as Enter between a pair leaves them.
    """
    stack = _unclosed("\n".join(previous + [" " * indent + typed]))
    same_row = "".join(OPEN[bracket] for bracket, bracket_row in reversed(stack) if bracket_row == row)
    below = [
        " " * indent_len(previous[bracket_row]) + OPEN[bracket]
        for bracket, bracket_row in reversed(stack)
        if bracket_row < row
    ]
    return previous + [" " * indent + typed + same_row] + below


def _unclosed(text):
    """Brackets left open at the end of `text` as (bracket, row)."""
    stack = []
    row = 0
    i = 0
    while i < len(text):
        char = text[i]
        if char == "\n":
            row += 1
            i += 1
            continue
        if char in OPEN:
            stack.append((char, row))
        elif char in CLOSE and stack and stack[-1][0] == CLOSE[char]:
            stack.pop()
        i += 1
    return stack


def comment_rows(lines):
    """Rows of line comments and multi-line block comments, where the indentation is free text.

    A comment says what the code around it does, and it is written at the level of
    the code it describes, which is not always the level of the line above it.
    """
    rows = set()
    in_block = False
    for row, line in enumerate(lines):
        starts_in_block = in_block
        opens_block_at_start = False
        i = 0
        while i < len(line):
            if not in_block and line.startswith("/--", i):
                opens_block_at_start = opens_block_at_start or not line[:i].strip()
                in_block, i = True, i + 3
            elif in_block and line.startswith("--/", i):
                in_block, i = False, i + 3
            else:
                i += 1
        stripped = line.lstrip()
        if starts_in_block or stripped.startswith("--") or (in_block and opens_block_at_start):
            rows.add(row)
    return rows
