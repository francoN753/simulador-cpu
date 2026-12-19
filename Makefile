PYTHON := python3
.DEFAULT_GOAL := run

.PHONY: setup test run clean

setup:
	sudo apt-get update && sudo apt-get install -y python3-tk python3-matplotlib

test:
	$(PYTHON) test_core.py

run:
	$(PYTHON) main.py

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
