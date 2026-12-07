# SMV for Zed

Syntax highlighting, comment toggling, auto-indentation, and code outline for the [NuSMV](https://nusmv.fbk.eu/) and [nuXmv](https://nuxmv.fbk.eu/) model checker input language, in [Zed](https://zed.dev).

The extension has no code of its own: `languages/smv` holds the language config and the tree-sitter queries. The grammar lives in [butvinm/tree-sitter-smv](https://github.com/butvinm/tree-sitter-smv) and is pinned by commit in `extension.toml`.

## What it covers

The grammar follows the NuSMV 2.6 user manual, so the extension supports the whole input language:

| Area           | Constructs                                                                 |
| -------------- | -------------------------------------------------------------------------- |
| Modules        | `MODULE` with parameters, instantiation, `process`, `ISA`                  |
| Declarations   | `VAR`, `IVAR`, `FROZENVAR`, `DEFINE`, `CONSTANTS`                          |
| Types          | `boolean`, `integer`, `real`, enums, ranges, `array`, `[un]signed word[N]` |
| Assignment     | plain, `init(x) :=`, `next(x) :=`                                          |
| Constraints    | `TRANS`, `INIT`, `INVAR`, `FAIRNESS`, `JUSTICE`, `COMPASSION`              |
| Specifications | `SPEC`, `CTLSPEC`, `LTLSPEC`, `INVARSPEC`, `PSLSPEC`, `COMPUTE`, `NAME`    |
| CTL            | `AG AF AX EG EF EX`, `A[p U q]`, `E[p BU 1..5 q]`, `EBF/ABF/EBG/ABG`       |
| LTL            | `X G F`, `U V`, past-time `Y Z H O S T`                                    |
| Comments       | `--` line and `/-- ... --/` block                                          |

Files with the `.smv` suffix open as SMV. The language is also named `nusmv` and `nuxmv` in a modeline, and a fenced code block tagged `smv` is highlighted as such.

## Known limitations

- The grammar merges the manual's separate `simple_expr`, `next_expr`, `ctl_expr` and `ltl_expr` hierarchies into one, so it parses an LTL operator inside a `SPEC`. NuSMV rejects that; the parser is for editing, not validation.
- `A` and `E` are CTL quantifiers and legal variable names, so `A[i]` could be an array index or a malformed `A[p U q]`. The CTL reading wins when a `U` or `BU` follows.
- PSL expressions are parsed as ordinary expressions, not the full PSL grammar.

## Development

Clone the repository and install the extension as a dev extension: on the Extensions page, click `Install Dev Extension` and select the directory. Click `Rebuild` on the SMV card, or run `zed: rebuild dev extension`, to load a change. `zed: open log` shows the query and grammar errors.

The tests need a Python environment with the pinned grammar:

```sh
make test
```

The test replays Zed's own auto-indent over the fixtures in `tests/fixtures`, so it checks the indentation the extension produces against the indentation in real models. `tests/zed_autoindent.py` is a port of the relevant parts of Zed's `Buffer::suggest_autoindents`.

## License

MIT.
