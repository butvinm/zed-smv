; Modules, the top level structure of an SMV file.
(module
  "MODULE" @context
  name: (identifier) @name) @item

; Declarations.
(variable_definition
  name: (identifier) @name) @item

(define_body
  name: (identifier) @name) @item

; Named specifications, so a spec can be found by the name it is given.
(ctl_specification
  (spec_name name: (identifier) @name)) @item

(ltl_specification
  (spec_name name: (identifier) @name)) @item

(invar_specification
  (spec_name name: (identifier) @name)) @item

; A comment right above an item, such as a description of a module, annotates it.
(source_file
  [
    (comment)
  ] @annotation)
