"""Test languages/smv/highlights.scm against the grammar pinned in extension.toml.

Every capture of the query is checked against the text it covers, so that a
query that compiles but captures the wrong node is caught. The expected
captures are the ones a reader of the code would expect, not the ones the
query happens to produce.

Usage: python tests/test_highlights.py
"""
import sys
from pathlib import Path

from tree_sitter import Query, QueryCursor

import zed_autoindent as zed

ROOT = Path(__file__).resolve().parent.parent
QUERIES = ROOT / "languages" / "smv"

# The captures of a snippet, as (capture, text) pairs, in the order the query
# produces them.
EXPECTED = [
    [
        ("keyword", "MODULE"),
        ("type", "main"),
        ("keyword", "VAR"),
        ("variable", "ready"),
        ("punctuation.delimiter", ":"),
        ("type", "boolean"),
        ("punctuation.delimiter", ";"),
    ],
    [
        ("keyword", "MODULE"),
        ("type", "main"),
        ("keyword", "CONSTANTS"),
        ("constant", "idle"),
        ("punctuation.delimiter", ","),
        ("constant", "running"),
        ("punctuation.delimiter", ";"),
    ],
    [
        ("keyword", "MODULE"),
        ("type", "main"),
        ("keyword", "ASSIGN"),
        ("function.builtin", "init"),
        ("punctuation.bracket", "("),
        ("variable", "steps"),
        ("punctuation.bracket", ")"),
        ("operator", ":="),
        ("number", "0"),
        ("punctuation.delimiter", ";"),
    ],
    [
        ("keyword", "MODULE"),
        ("type", "main"),
        ("keyword", "SPEC"),
        ("keyword", "AG"),
        ("variable", "steps"),
        ("operator", "="),
        ("number", "0"),
        ("punctuation.delimiter", ";"),
    ],
    [
        ("keyword", "MODULE"),
        ("type", "main"),
        ("comment", "-- a comment"),
    ],
    [
        ("keyword", "MODULE"),
        ("type", "main"),
        ("keyword", "DEFINE"),
        ("variable", "step"),
        ("operator", ":="),
        ("keyword", "case"),
        ("variable", "ready"),
        ("punctuation.delimiter", ":"),
        ("number", "1"),
        ("punctuation.delimiter", ";"),
        ("keyword", "esac"),
        ("punctuation.delimiter", ";"),
    ],
]

SNIPPETS = [
    "MODULE main\n  VAR\n    ready : boolean;\n",
    "MODULE main\n  CONSTANTS idle, running;\n",
    "MODULE main\n  ASSIGN\n    init(steps) := 0;\n",
    "MODULE main\n  SPEC AG steps = 0;\n",
    "MODULE main\n  -- a comment\n",
    "MODULE main\n  DEFINE\n    step := case ready : 1; esac;\n",
]


def captures(source, query):
    tree = zed.PARSER.parse(source)
    found = []
    for _, matched in QueryCursor(query).matches(tree.root_node):
        for name, nodes in matched.items():
            for node in nodes:
                found.append((name, source[node.start_byte : node.end_byte].decode()))
    return found


def main():
    query = Query(zed.LANGUAGE, (QUERIES / "highlights.scm").read_text())
    failures = []
    for source, expected in zip(SNIPPETS, EXPECTED):
        actual = captures(source.encode(), query)
        if actual != expected:
            failures.append(f"{source!r}:\n  captures {actual}\n  want     {expected}")
        else:
            print(f"ok   {source.splitlines()[0]}")

    for failure in failures:
        print(failure)
    print(f"{len(SNIPPETS)} snippets, {len(failures)} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
