; Syntax highlighting for NuSMV / nuXmv.
;
; Zed resolves overlapping captures by taking the last capture that starts at
; a position, so the most specific patterns come last here.

; ---------------------------------------------------------------- comments

(comment) @comment

; ---------------------------------------------------------------- literals

(integer_literal) @number
(real_literal) @number
(word_literal) @number
(boolean_literal) @boolean
(negative_integer) @number
(self_expression) @variable.special

; ------------------------------------------------------------------- types

[
  (boolean_type)
  (integer_type)
  (real_type)
] @type

[
  "word"
  "signed"
  "unsigned"
  "array"
] @type

"of" @keyword

; A module used as a variable's type, e.g. `sub : worker(x)`.
(module_instantiation module: (identifier) @type)

; ------------------------------------------------------------ declarations

(module name: (identifier) @type)
(parameter_list (identifier) @variable.parameter)
(isa_declaration (identifier) @type)

(variable_definition name: (identifier) @variable)
(define_body name: (identifier) @variable)
(spec_name name: (identifier) @property)

; Symbolic constants: the members of an enum type and CONSTANTS entries.
(enum_type (identifier) @constant)
(constants_declaration (identifier) @constant)

; Trailing atom of a dotted path `c.sub.ready`.
(complex_identifier field: (identifier) @property)

; --------------------------------------------------------------- functions

(builtin_function) @function.builtin
(call_expression function: (identifier) @function)

; `init(x) := ...` and `next(x) := ...` on the left of an assignment.
(init_target "init" @function.builtin)
(init_target (identifier) @variable)
(next_target "next" @function.builtin)
(next_target (identifier) @variable)

; ------------------------------------------------------- expression operands

; An identifier in an expression is a variable. The rules above cover the
; positions where an identifier is something else, so these come after them.
;
; A pattern is not anchored to a field, because an anchored one has to match
; every field it names, and an expression may have only one of them.

(binary_expression
  (identifier) @variable)

(unary_expression
  (identifier) @variable)

(ternary_expression
  (identifier) @variable)

(temporal_unary_expression
  (identifier) @variable)

(temporal_binary_expression
  (identifier) @variable)

(bounded_temporal_expression
  (identifier) @variable)

(ctl_bracket_expression
  (identifier) @variable)

(case_branch
  (identifier) @variable)

(parenthesized_expression
  (identifier) @variable)

(set_expression
  (identifier) @variable)

(index_expression
  (identifier) @variable)

(bit_selection_expression
  (identifier) @variable)

(call_expression
  (identifier) @variable)

(compute_expression
  (identifier) @variable)

; ---------------------------------------------------------------- keywords

[
  "MODULE"
  "VAR"
  "IVAR"
  "FROZENVAR"
  "DEFINE"
  "CONSTANTS"
  "ASSIGN"
  "TRANS"
  "INIT"
  "INVAR"
  "FAIRNESS"
  "JUSTICE"
  "COMPASSION"
  "SPEC"
  "CTLSPEC"
  "LTLSPEC"
  "INVARSPEC"
  "PSLSPEC"
  "COMPUTE"
  "ISA"
  "NAME"
  "process"
] @keyword

[
  "case"
  "esac"
] @keyword

; ------------------------------------------------- temporal / modal operators

; CTL, LTL, past-time and real-time operators. Highlighted as keywords so the
; modal structure of a specification stands out from ordinary boolean algebra.
(temporal_unary_expression operator: _ @keyword)
(temporal_binary_expression operator: _ @keyword)
(bounded_temporal_expression operator: _ @keyword)
(ctl_bracket_expression quantifier: _ @keyword)
(ctl_bracket_expression operator: _ @keyword)
(compute_expression operator: _ @keyword)

; --------------------------------------------------------------- operators

[
  "!"
  "-"
  "+"
  "*"
  "/"
  "mod"
  "::"
  "<<"
  ">>"
  "union"
  "in"
  "="
  "!="
  "<"
  ">"
  "<="
  ">="
  "&"
  "|"
  "xor"
  "xnor"
  "<->"
  "->"
  "?"
  ":="
] @operator

; ------------------------------------------------------------- punctuation

[
  "("
  ")"
  "["
  "]"
  "{"
  "}"
] @punctuation.bracket

[
  ","
  ";"
  ":"
  "."
  ".."
] @punctuation.delimiter
