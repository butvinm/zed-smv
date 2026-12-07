GRAMMAR_REPOSITORY := https://github.com/butvinm/tree-sitter-smv
GRAMMAR_COMMIT := $(shell sed -n 's/^rev = "\(.*\)"/\1/p' extension.toml)
PYTHON ?= python3
VENV := .venv
# Rebuilt whenever the grammar commit in extension.toml changes
STAMP := $(VENV)/.grammar-$(GRAMMAR_COMMIT)

.PHONY: test patterns

test: $(STAMP)
	$(VENV)/bin/python tests/test_indent.py
	$(VENV)/bin/python tests/test_outline.py
	$(VENV)/bin/python tests/test_highlights.py
	$(VENV)/bin/python tests/make_patterns.py --check

# The keyword patterns in languages/smv/config.toml are generated, so that the
# prefixes of the keywords are not maintained by hand.
patterns: $(STAMP)
	$(VENV)/bin/python tests/make_patterns.py

# tree-sitter is pinned because 0.26.0 crashes on Python 3.14
$(STAMP):
	$(PYTHON) -m venv $(VENV)
	$(VENV)/bin/pip install --quiet "tree-sitter==0.25.2"
	$(VENV)/bin/pip install --quiet --force-reinstall --no-deps "tree-sitter-smv @ git+$(GRAMMAR_REPOSITORY)@$(GRAMMAR_COMMIT)"
	rm -f $(VENV)/.grammar-*
	touch $@
