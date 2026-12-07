"""Test languages/smv/outline.scm the way Zed turns it into outline items.

Ported from Buffer::outline_items_containing_internal and Buffer::next_outline_item in Zed's crates/language/src/buffer.rs (see zed_autoindent.ZED_VERSION): an item's text is its @context and @name captures joined by spaces, and an @annotation belongs to the item when it ends on the line right above it.

Usage: python tests/test_outline.py
"""
import sys
from pathlib import Path

from tree_sitter import Query, QueryCursor

import zed_autoindent as zed

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"

# Fixture: expected outline items as (text, first line of the annotation or None)
EXPECTED = {
    "sections.smv": [
        ("MODULE main", None),
        ("request", None),
        ("steps", None),
        ("at_limit", None),
    ],
    "elevator.smv": [
        ("MODULE main", None),
        ("level", None),
        ("dir", None),
    ],
}

# A fixture that is not a file, so that it can carry a comment above a module
# and show the annotation that Zed attaches to the item.
ANNOTATED = b"""-- The lift model.
MODULE main
  VAR
    x : boolean;
"""


def outline(source, query):
    tree = zed.PARSER.parse(source)
    items = []
    annotation_rows = []
    for _, captures in QueryCursor(query).matches(tree.root_node):
        if "item" in captures:
            parts = sorted(
                (node for name in ("context", "name") for node in captures.get(name, [])),
                key=lambda node: node.start_byte,
            )
            text = ""
            last_end = None
            for node in parts:
                if text and node.start_byte > last_end:
                    text += " "
                text += source[node.start_byte : node.end_byte].decode()
                last_end = node.end_byte
            items.append((captures["item"][0].start_point.row, text))
        elif "annotation" in captures:
            node = captures["annotation"][0]
            start, end = node.start_point.row, node.end_point.row
            if end > start and node.end_point.column == 0:
                end -= 1
            if annotation_rows and annotation_rows[-1][1] >= start - 1:
                annotation_rows[-1] = (annotation_rows[-1][0], end)
            else:
                annotation_rows.append((start, end))

    lines = source.decode().split("\n")
    result = []
    for row, text in sorted(items):
        annotation = next((start for start, end in annotation_rows if end == row - 1), None)
        result.append((text, lines[annotation].strip() if annotation is not None else None))
    return result


def main():
    query = Query(zed.LANGUAGE, (ROOT / "languages" / "smv" / "outline.scm").read_text())
    failures = []
    for name, expected in EXPECTED.items():
        source = (FIXTURES / name).read_bytes()
        actual = outline(source, query)
        if actual != expected:
            failures.append(f"{name}: outline {actual}, want {expected}")
        else:
            print(f"ok   {name}")

    actual = outline(ANNOTATED, query)
    expected = [("MODULE main", "-- The lift model."), ("x", None)]
    if actual != expected:
        failures.append(f"annotated: outline {actual}, want {expected}")
    else:
        print("ok   annotated")

    for failure in failures:
        print(failure)
    print(f"{len(EXPECTED) + 1} fixtures, {len(failures)} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
