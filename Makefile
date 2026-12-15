PYTHON ?= python3

.PHONY: latest
latest:
	$(PYTHON) build.py output

.PHONY: package
package:
	$(PYTHON) build.py output --zip

.PHONY: update
update: latest
	$(PYTHON) deploy_ftp.py
