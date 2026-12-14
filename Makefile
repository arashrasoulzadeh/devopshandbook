PYTHON ?= python3

.PHONY: latest
latest:
	$(PYTHON) build.py output
