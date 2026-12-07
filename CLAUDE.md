# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A Zed extension for the NuSMV and nuXmv input language with no extension code of its own: `languages/smv` holds the language config and the tree-sitter queries (highlights, brackets, indents, outline). The grammar lives in https://github.com/butvinm/tree-sitter-smv and is pinned by commit in `extension.toml`. The `grammars/` directory is Zed's checkout of that commit, not the grammar source. The grammar repo keeps its own `queries/highlights.scm` for tools other than Zed, so keep it identical to `languages/smv/highlights.scm` when changing either.

## Commands

- `make test`: build `.venv` with tree-sitter and the grammar at the pinned commit, then check that every query compiles, every fixture parses, a replay of Zed's auto-indent reproduces every fixture, and the generated keyword patterns are up to date. CI runs the same on every PR.
- `make patterns`: regenerate the keyword patterns in `languages/smv/config.toml` from `tests/make_patterns.py`.
- `.venv/bin/python tests/test_indent.py`: test the indentation alone, once `make test` has built `.venv`.
- In Zed, click Rebuild on the SMV card in Extensions (or run `zed: rebuild dev extension`) to load changes, and `zed: open log` to see query or grammar errors.

## Releases

`version` in `extension.toml` is the only release signal. Do not infer releases from commit messages, create tags manually, or add a separate release command. Keep its line in the form `version = "0.1.0"`: the release job reads this fixed format with Bash and sed directly in the workflow, without a separate script. When a release is intended, increase the stable `major.minor.patch` version in the same changes that are to be released. Manually check that version in Zed before pushing or merging it to `master`.

On a push to `master`, CI runs `make test`, then compares the manifest version before and after the entire push. An unchanged version only runs tests; a lower version fails release validation. PRs never publish. A version increase creates a lightweight `v<version>` tag at the tested push commit, a GitHub Release with generated notes, and an update PR in `zed-industries/extensions`. CI never edits the manifest. A tag created with the workflow token does not need to trigger another workflow: all release steps run in the same job.

Re-run a failed workflow after fixing external configuration. Existing tags must point to the same commit, and an existing GitHub Release is reused. Do not move published tags or reuse version numbers. Acceptance of the registry PR remains under Zed's control; a GitHub Release alone does not mean the catalog is updated.

## Grammar changes

Zed rejects a whole query file that mentions a node the pinned grammar doesn't have. So a grammar change takes two PRs: merge the tree-sitter-smv PR first, with a merge commit rather than a squash (a squash creates a new hash), then update `rev` in `extension.toml` here, in the same PR as any query that uses the new nodes. `make test` fails if a query doesn't compile against the pin.

## Indentation

The indentation of a section of a module comes from the line rules in `languages/smv/config.toml`, not from the tree-sitter query. The reason is that a section that is still being typed does not parse: the range of the section ends before the line being typed, so the indentation of that line jumps back out of the section. The line rules match a keyword as a word that is a prefix of a keyword, so that a keyword is recognised while it is still being typed. `tests/make_patterns.py` generates those patterns, so the long alternation of prefixes is not maintained by hand; run `make patterns` after changing the keywords it lists, and `make test` fails if the config and the script disagree.

The tree-sitter query handles what the line rules cannot: the branches of a `case` and the brackets of a multi-line expression. Each `case_branch` is a range of its own, because a branch has to be one level deeper than the branch above it, and Zed indents a line relative to the line above it.

Zed never aligns to a column. A continuation line that is aligned under an expression is indented one level deeper instead, which is a known disagreement listed in `KNOWN_FAILURES` in `tests/test_indent.py`.

The comment rows of a fixture are skipped by the test: a comment is written at the level of the code it describes, which is not always the level of the line above it.

## Tests

`tests/zed_autoindent.py` ports Zed's `Buffer::suggest_autoindents` and `Buffer::compute_autoindents`, because Zed cannot test an extension without a person typing. `tests/test_indent.py` replays it over `tests/fixtures/*.smv` in three scenarios: each line with the rest of the file correct, select all + `editor: auto indent`, and typing each line key by key after Enter, with brackets auto-closed. The typing scenario fails a line whose indent is wrong after any keystroke from its first character, since that is what a user sees. Fixtures are written in the target layout, so their own indentation is the expected result. Known disagreements are listed with a reason in `KNOWN_FAILURES`, and the run fails when one of them starts passing.

The ports can go stale when Zed changes its auto-indent code. Before relying on the tests, and whenever Zed releases a new version, compare `ZED_VERSION` in `tests/zed_autoindent.py` with the latest release:

```sh
gh release view --repo zed-industries/zed --json tagName
```

If it is newer, diff the ported function (named in the docstring of `tests/zed_autoindent.py`) between the tags, for example by fetching `crates/language/src/buffer.rs` at each tag with `gh api "repos/zed-industries/zed/contents/crates/language/src/buffer.rs?ref=<tag>" -H 'Accept: application/vnd.github.raw'`. Port any behavior change, then update `ZED_VERSION`.

## Editing gotchas

- Zed discovers the query files of a language by their exact names, and ignores the rest. The names are `highlights.scm`, `brackets.scm`, `indents.scm`, `outline.scm`, `injections.scm`, `overrides.scm`, `redactions.scm`, `runnables.scm`, `debugger.scm` and `textobjects.scm`. There is no `folds.scm`: Zed folds on the outline items.
- A query file that mentions a node the pinned grammar doesn't have is rejected whole, so a query and the grammar change that it needs have to go together in the second PR.
- Zed resolves overlapping highlight captures by taking the last capture that starts at a position, so the most specific pattern goes last in `highlights.scm`.
- A keyword is matched as a word that is a prefix of a keyword, and not as a word that starts with one, so that a case branch that begins with `TRUE` is not read as the keyword `TRANS`. A prefix that also starts a boolean literal is left out for the same reason.
