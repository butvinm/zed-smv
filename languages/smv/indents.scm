; Auto-indentation for SMV.
;
; Zed indents a line one level deeper than the line before it when an
; @indent range starts on that line and reaches past this one, and back to
; the start of the range when it ends before this line.
;
; The sections of a module (VAR, DEFINE, ASSIGN, ...) are handled by the line
; rules in config.toml rather than by a range here. A section that is still
; being typed does not parse, and a range over a section that does not parse
; ends before the line being typed, so the indentation of that line would
; jump back out of the section.
;
; The suffixed @start captures are the anchors the decrease_indent_patterns
; rules in config.toml outdent to.

(module
  "MODULE" @start.module)

; A case expression indents its branches. Each branch is a range of its own,
; so that every branch is one level deeper than the one above it: the range
; of a branch has to start on the row of the branch before it.
(case_branch) @indent

; The `esac` that closes a case returns to the level of the `case`.
(case_expression
  "esac" @outdent)

; A bracketed expression that spans several lines keeps the continuation
; lines indented.
(parenthesized_expression) @indent
(set_expression) @indent
(enum_type) @indent
(array_type) @indent
(ctl_bracket_expression) @indent
(compute_expression) @indent
