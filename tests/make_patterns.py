"""Generate the keyword patterns in languages/smv/config.toml.

A keyword has to be recognised while it is still being typed, so the line
rules match a prefix of the keyword rather than the keyword itself. This
script builds the patterns that do that and writes them into the config, so
that the long alternation is not maintained by hand.

Usage: python tests/make_patterns.py [--check]
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "languages" / "smv" / "config.toml"

# The keywords that open a block, and the keywords that sit at the level of
# their module.
#
# `FAIRNESS`, `JUSTICE` and `COMPASSION` are not in the second list: they are
# constraints that belong to the specification above them, and are written
# indented under it.
SECTION = ["IVAR", "FROZENVAR", "VAR", "DEFINE", "ASSIGN"]
# A specification opens a block too: the fairness constraint below it belongs
# to the specification and is written indented under it.
SPECIFICATION = ["CTLSPEC", "LTLSPEC", "INVARSPEC", "PSLSPEC", "SPEC"]
MODULE_LEVEL = [
    "IVAR",
    "FROZENVAR",
    "VAR",
    "DEFINE",
    "ASSIGN",
    "CONSTANTS",
    "CTLSPEC",
    "LTLSPEC",
    "INVARSPEC",
    "PSLSPEC",
    "SPEC",
    "COMPUTE",
    "ISA",
    "TRANS",
    "INIT",
    "INVAR",
]

LITERALS = ("TRUE", "FALSE")


def prefixes(keywords):
    """Every prefix of every keyword, longest first.

    A prefix that also starts a boolean literal is left out: `T` is a prefix
    of `TRANS`, but a case branch that begins with `TRUE` must not be read as
    a keyword.
    """
    found = set()
    for keyword in keywords:
        for length in range(1, len(keyword) + 1):
            prefix = keyword[:length]
            if any(literal.startswith(prefix) for literal in LITERALS):
                continue
            found.add(prefix)
    return sorted(found, key=lambda prefix: (-len(prefix), prefix))


def alternation(keywords):
    """The prefixes of the keywords, as one alternation."""
    return "(?:" + "|".join(re.escape(prefix) for prefix in prefixes(keywords)) + ")"


def rules():
    """The rules of the config, as (name, text) pairs.

    The config writes the patterns as TOML literal strings, so that a
    backslash stays a backslash and does not have to be doubled.

    A keyword is matched as a word that is a prefix of a keyword, rather than
    as a word that starts with one. The difference matters for a word like
    `TRUE`, which starts with the prefix `T` of `TRANS` but is not a prefix
    of any keyword itself.
    """
    section = alternation(SECTION)
    specification = alternation(SPECIFICATION)
    module_level = alternation(MODULE_LEVEL)
    decrease = "\n".join(
        "  {{ pattern = '{pattern}', valid_after = [{tokens}] }},".format(
            pattern=pattern,
            tokens=", ".join(f'"{token}"' for token in tokens),
        )
        for pattern, tokens in (
            (rf"^\s*(?:{module_level})\b", ["module"]),
        )
    )
    decrease = decrease.rstrip(",")
    return [
        (
            "increase_indent_pattern",
            "increase_indent_pattern = '^"
            + rf"\s*(?:{section})\b\s*(?:--.*)?$|^\s*(?:{specification})\b|\bcas\w*\s*$"
            + "'",
        ),
        ("decrease_indent_pattern", "decrease_indent_pattern = '^\\s*(?:esac|esa|es|e)\\s*;?\\s*$'"),
        ("decrease_indent_patterns", f"decrease_indent_patterns = [\n{decrease},\n]"),
    ]


def main():
    text = CONFIG.read_text()
    generated = rules()

    if "--check" in sys.argv:
        stale = [name for name, value in generated if value not in text]
        for name in stale:
            print(f"{name} in {CONFIG.relative_to(ROOT)} is out of date")
        print(f"{len(stale)} patterns out of date")
        return 1 if stale else 0

    lines = text.split("\n")
    for name, value in generated:
        start = next(i for i, line in enumerate(lines) if line.startswith(f"{name} ="))
        if name == "decrease_indent_patterns":
            end = next(i for i in range(start, len(lines)) if lines[i].rstrip() == "]")
            lines[start : end + 1] = value.split("\n")
        else:
            lines[start] = value
    CONFIG.write_text("\n".join(lines))
    print(f"wrote {CONFIG.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
