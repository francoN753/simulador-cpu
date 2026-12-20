PYTHON := python3
.DEFAULT_GOAL := run

.PHONY: setup test run ejecutable clean

setup:
	sudo apt-get update && sudo apt-get install -y python3-tk python3-matplotlib

test:
	$(PYTHON) test_core.py

run:
	$(PYTHON) main.py

# Empaqueta el simulador en un solo archivo ejecutable (dist/simulador) con zipapp
# y copia los conjuntos de prueba en dist/data. Se ejecuta con ./dist/simulador
ejecutable:
	rm -rf build dist
	mkdir -p build/app dist
	cp -r main.py Core UI Utils build/app/
	find build/app -type d -name "__pycache__" -prune -exec rm -rf {} +
	$(PYTHON) -m zipapp build/app -m "main:main" -p "/usr/bin/env python3" -o dist/simulador
	chmod +x dist/simulador
	cp -r data dist/data
	rm -rf build

clean:
	find . -type d -name "__pycache__" -prune -exec rm -rf {} +
	rm -rf build dist
