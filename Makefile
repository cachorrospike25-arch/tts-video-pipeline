.PHONY: install lint lint-fix test build dev typecheck demo clean

VENV  ?= .venv
PY    ?= $(VENV)/bin/python
PIP   ?= $(VENV)/bin/pip
INPUT ?= sample_input/article.md

install:
	python3 -m venv $(VENV)
	$(PIP) install -U pip
	$(PIP) install -e ".[kokoro,dev]"

lint:
	$(VENV)/bin/ruff check src tests

lint-fix:
	$(VENV)/bin/ruff check --fix src tests
	$(VENV)/bin/ruff format src tests

typecheck:
	$(VENV)/bin/mypy src

test:
	$(VENV)/bin/pytest -q

build:
	$(PY) -m build

dev:
	$(PY) -m ttsvp.cli --help

# Render INPUT (default: the bundled sample article) into output/<stem>.mp4
# using local Kokoro TTS. Override with `make demo INPUT=path/to/article.md`.
demo:
	$(PY) -m ttsvp.cli render "$(INPUT)" --out output --heading "Demo"

clean:
	rm -rf output .pytest_cache .ruff_cache dist build
