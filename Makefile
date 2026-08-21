VENV   := .venv
PYTHON := $(VENV)/bin/python
PIP    := $(VENV)/bin/pip

.PHONY: run venv deps test clean check

## run the tool
run:
	$(PYTHON) main.py

## create the virtualenv if it is missing
venv:
	test -d $(VENV) || python3 -m venv $(VENV)

## install dependencies into the venv
deps: venv
	$(PIP) install pyusb

## run the test suite
test:
	$(PYTHON) -m pytest tests/ -v

## sanity check: interpreter arch + pyusb import + libusb backend
check:
	$(PYTHON) -c "import platform; print('arch:', platform.machine())"
	$(PYTHON) -c "import usb.backend.libusb1 as b; print('backend:', b.get_backend())"

## remove caches
clean:
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +
	find . -name '*.pyc' -delete
