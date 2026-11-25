# Regenerates ../resources.py (compiled Qt resources imported by the GUI)
# from resources.qrc and the PNG files listed in it.
# Requires pyside6-rcc (installed with PySide6).
# The generated resources.py is committed to git and shipped with the
# sources. Run make here only after icons or resources.qrc change.

RCC = pyside6-rcc

all: ../resources.py

../resources.py: resources.qrc $(wildcard *.png)
	$(RCC) -g python -o $@ resources.qrc

.PHONY: all
