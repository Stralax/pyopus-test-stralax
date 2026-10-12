#!/usr/bin/env python3
"""Mehanski del prehoda PyQt5 -> PySide6. Spremeni datoteke na mestu (git diff!)."""
import re, sys, pathlib

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "pyopus")

# (regex, zamenjava), vrstni red je pomemben
rules = [
    # sip: v PySide6 ga ni. Vrstice zamenjamo s `pass`, da se prazni bloki ne pokvarijo.
    (r"^(\s*)import sip, sys\s*$",              r"\1import sys"),
    (r"^(\s*)import sip\s*$",                   r"\1pass  # sip ni potreben v PySide6"),
    (r"^(\s*)sip\.setdestroyonexit\(.*\)\s*$",  r"\1pass  # sip.setdestroyonexit ni potreben v PySide6"),

    # QVariant kot tip lastnosti -> object
    (r"pyqtProperty\(QVariant\b",               "Property(object"),

    # osnovna imena
    (r"\bPyQt5\b",                              "PySide6"),
    (r"\bpyqtSignal\b",                         "Signal"),
    (r"\bpyqtSlot\b",                           "Slot"),
    (r"\bpyqtProperty\b",                       "Property"),
    (r"\.exec_\(\)",                            ".exec()"),

    # matplotlib backend
    (r"matplotlib\.backends\.backend_qt5agg",   "matplotlib.backends.backend_qtagg"),
    (r"(['\"])Qt5Agg\1",                        r"\1QtAgg\1"),

    # PyQt-specifični tip v signaturi metode
    (r"PyQt_PyObject",                          "PyObject"),
]
compiled = [(re.compile(p, re.M), r) for p, r in rules]

changed = 0
for path in root.rglob("*.py"):
    if "__pycache__" in path.parts:
        continue
    with open(path, encoding="utf-8", errors="surrogateescape", newline="") as f:
        text = f.read()
    new = text
    for rx, repl in compiled:
        new = rx.sub(repl, new)
    if new != text:
        with open(path, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
            f.write(new)
        changed += 1
        print("popravljeno:", path)
print(f"Skupaj spremenjenih datotek: {changed}")