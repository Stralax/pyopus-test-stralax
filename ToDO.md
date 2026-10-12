# PyOPUS: prehod z PyQt5 na PySide6

Navodila temeljijo na izpisu `grep`, ki si ga poslal. Razdeljena so na to, kar se popravi avtomatsko (skripta), in to, kar je treba popraviti ročno.

## 0. Priprava

```bash
cd ~/PyOpus
git checkout -b pyside6-port
pip install PySide6 matplotlib
pip uninstall PyQt5 PyQt5-sip    # ni obvezno, a zagotovi, da nič ne ostane na PyQt5
```

**Ne spreminjaj** map `build/`, `dist/`, `PyOPUS.egg-info/` in `__pycache__/`. To so generirane datoteke. Dodaj jih v `.gitignore` ali jih izbriši. Delaš samo v `pyopus/`.

PySide6 podpira Python 3.13 od različice 6.8 naprej, zato uporabi PySide6 >= 6.8.

## 1. Kje je Qt v kodi

| Mapa | Vsebina |
|---|---|
| `pyopus/gui/` | okoli 60 datotek, vse z `from PyQt5.QtWidgets/QtGui/QtCore import *` |
| `pyopus/plotter/` | `controlw.py`, `plotwidget.py`, `manager.py`, `evalplotter.py` |
| `pyopus/netlister/popup.py` | uvoz Qt znotraj funkcije |
| `pyopus/gui/resources.py` | generirana datoteka (pyrcc5), jo je treba regenerirati |
| `pyopus/gui/obsolete/edittasks.py` | zastarelo, popravi s skripto ali pusti |

Ker koda povsod uporablja `import *`, je prehod večinoma samo zamenjava imen.

## 2. Avtomatska zamenjava

Shrani kot `port_to_pyside6.py` v korenu repozitorija in zaženi `python port_to_pyside6.py pyopus`.

```python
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
```

Nato preglej `git diff` in preveri, da je vse skladno.

## 3. Ročni popravki

### 3.1 `pyopus/plotter/plotwidget.py` (matplotlib)

Skripta zamenja backend. Dodatno poskrbi, da matplotlib res uporabi PySide6. Na **vrh** datoteke, pred vsak uvoz matplotliba, dodaj:

```python
import os
os.environ.setdefault("QT_API", "pyside6")
```

Potem mora biti:

```python
import matplotlib
matplotlib.use('QtAgg')
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
```

Preveri tudi, ali se kje uvaža `NavigationToolbar2QT` iz `backend_qt5agg`. Zamenjaj ga z `backend_qtagg`.

### 3.2 `pyopus/plotter/manager.py` (najobčutljivejši del)

Ta datoteka vsebuje:

- `from PyQt5 import QtCore` (skripta popravi),
- `normalizedSignature("processMessage(PyQt_PyObject)")` (skripta popravi v `PyObject`),
- klic prek meta-objekta (`QMetaObject.invokeMethod` ali podobno), ki pošlje sporočilo v Qt nit.

Zadnje je treba **ročno preveriti**. V PySide6 `invokeMethod` deluje malo drugače (argumenti `Q_ARG`, `Qt.ConnectionType.QueuedConnection`). Če ne uspe, je najčistejša rešitev, da v `controlw.py` definiraš `Signal(object)` in nanj povežeš `processMessage`, v `manager.py` pa ga emitiraš. Signali iz druge niti so v Qt privzeto queued.

Zagon in lastništvo `QApplication` v niti preizkusi posebej, ker je to del, kjer se PyQt5 in PySide6 najbolj razlikujeta.

### 3.3 `pyopus/gui/resources.py` (generirana datoteka)

Ne popravljaj je z roko. Poišči izvorni `.qrc` in jo regeneriraj:

```bash
find . -name "*.qrc" -not -path "./build/*"
pyside6-rcc pyopus/gui/resources.qrc -o pyopus/gui/resources.py
```

Če `.qrc` ni v repozitoriju, sem sodi `resources.py` (v tem primeru samo zamenjaj `from PyQt5 import QtCore` z `from PySide6 import QtCore`, kar naredi skripta) ali pa ga rekonstruiraj iz slik.

### 3.4 `pyopus/gui/delegates.py` in `pyopus/gui/table.py` (lastnosti)

- `pyqtProperty(QVariant, ...)` postane `Property(object, ...)` (skripta). `QVariant` v PySide6 ni več v uporabi, python objekti se prenašajo neposredno.
- `readOnly=Property(bool, getReadOnly, setReadOnly)` je v redu.
- `dataModel=Property(QVariant, getDataModel)` postane `Property(object, getDataModel)`.

### 3.5 Signali in sloti z `list` / `object`

`Signal(list)`, `Signal(str, object, object)` in `Slot(list)` delujejo tudi v PySide6. Komentarji v kodi (`# Requires QVector instead of list. Just do not specify types.`) so bili napisani za PyQt5. Pusti jih zakomentirane.

V `respostplot.py` piše, da `pyqtSlot` povzroči sesutje. Ta komentar ostane veljaven, dekoratorja tam ne dodajaj.

### 3.6 `pyopus/netlister/popup.py`

Uvozi so znotraj `try`/funkcije, skripta jih zamenja. Preveri, da `@Slot()` na vrstici 172 stoji v razredu, kjer `Slot` res obstaja (uvoz je lokalen).

## 4. Drugo, česar `grep` ni iskal

Zaženi še ta iskanja, ker so to tipične razlike PyQt5 -> PySide6:

```bash
grep -rnE "exec_\(|QDesktopWidget|QRegExp|QRegExpValidator|qApp|\.desktop\(\)|\.delta\(\)|fontMetrics\(\)\.width|\.globalPos\(\)|\.pos\(\)|QVariant|QStringListModel|setMargin|QTextCodec|MidButton|\.toPyObject|QString\b|QStringList\b" pyopus --include="*.py"
```

| PyQt5 | PySide6 |
|---|---|
| `QRegExp`, `QRegExpValidator` | `QRegularExpression`, `QRegularExpressionValidator` |
| `QDesktopWidget`, `QApplication.desktop()` | `QScreen`, `QApplication.primaryScreen()` |
| `fontMetrics().width(s)` | `fontMetrics().horizontalAdvance(s)` |
| `wheelEvent.delta()` | `event.angleDelta().y()` |
| `event.pos()`, `event.globalPos()` | `event.position().toPoint()`, `event.globalPosition().toPoint()` |
| `Qt.MidButton` | `Qt.MiddleButton` |
| `layout.setMargin(n)` | `layout.setContentsMargins(n, n, n, n)` |
| `qApp` | `QApplication.instance()` |

Novejši PySide6 (>= 6.4) še sprejema stari zapis enumov (`Qt.AlignLeft`), zato jih ni treba takoj popravljati. Če želiš popolnoma čisto kodo, uporabi polna imena (`Qt.AlignmentFlag.AlignLeft`).

Sicer so v PySide6 `QAction`, `QActionGroup`, `QShortcut`, `QUndoStack` in `QFileSystemModel` v `QtGui`, ne v `QtWidgets`. Ker koda uvaža `QtGui import *`, to ne bo težava.

## 5. Preverjanje

```bash
# 1) ni več ostankov PyQt/sip
grep -rnE "PyQt|pyqt|\bsip\b|qt5agg|Qt5Agg" pyopus --include="*.py"

# 2) sintaksa
python -m compileall -q pyopus

# 3) uvozi vseh modulov GUI
python - <<'EOF'
import importlib, pkgutil, pyopus.gui as g
for m in pkgutil.iter_modules(g.__path__):
    if m.name == "obsolete": continue
    try: importlib.import_module(f"pyopus.gui.{m.name}")
    except Exception as e: print("NAPAKA", m.name, e)
EOF

# 4) zagon
python -c "from pyopus.gui.mainwindow import *; print('ok')"
```

Pregled po funkcijah: odpri projekt, urejanje dreves in tabel, dialogi, prikaz rezultatov, tasks monitor, ter grafi (plotter + matplotlib).

## 6. Dokumentacija in paketi

- Zamenjaj omembe PyQt5 v `README.md`, `Changelog`, `docsrc/plotter*.rst`, docstringih (`pyopus/plotter/__init__.py`, `evalplotter.py`, `plotwidget.py`).
- Dodaj odvisnost `PySide6` v `setup.py` / `pyproject.toml` namesto `PyQt5`.
- Dodaj vnos v `Changelog`.

## 7. Pull request

1. `git add -A && git commit -m "GUI and plotter: port from PyQt5 to PySide6"`
2. Pred PR napiši issue na Codebergu in vprašaj avtorja, ali želi zamenjati PyQt5 ali podpirati oboje.
3. Če želi oboje, namesto neposrednega PySide6 uporabi `qtpy` (`from qtpy.QtWidgets import *`, ...) in `QT_API=pyside6`. V tem primeru namesto `Signal`/`Slot` uporabljaš `from qtpy.QtCore import Signal, Slot, Property`.

## Povzetek

| Korak | Kako |
|---|---|
| Uvozi `PyQt5` | skripta |
| `pyqtSignal/Slot/Property` | skripta |
| `exec_()` | skripta |
| `sip.setdestroyonexit` | skripta (`pass`) |
| Backend matplotliba | skripta + `QT_API` ročno |
| `manager.py` (meta-objekt) | **ročno** |
| `resources.py` | **regeneriraj** z `pyside6-rcc` |
| `QVariant` v lastnostih | skripta (`object`) |
| Ostalo (`QRegExp`, `.delta()`, ...) | **ročno** po drugem `grep` |