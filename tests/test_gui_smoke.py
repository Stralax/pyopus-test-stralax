#!/usr/bin/env python3
"""
Smoke test of the PySide6 GUI. No display is needed.

Run from the repository root:

    python3 tests/test_gui_smoke.py

or together with the other tests:

    python3 -m unittest discover tests

The test is skipped if PySide6 is not installed.

The test
  - builds a project with some content,
  - opens it in the real QPTreeEdit widget,
  - selects every tree node (this creates the corresponding editor),
  - exercises the models and tables of every editor
    (add, copy, paste, select, move, clear, cut, delete),
  - exercises tree actions and multiple selection,
  - constructs and paints a few other widgets (indicators, hosts editor,
    wizard, plot window).

Every exception is reported, including exceptions raised inside Qt callbacks
(slots, virtual method overrides), because everything that is written to
stderr is watched for tracebacks.

The offscreen Qt platform is selected for this process only (set
SHOW_GUI=True below to show the GUI on screen while testing).
"""
import os, sys, traceback, tempfile, unittest
from copy import deepcopy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

try:
	import PySide6
except ImportError:
	PySide6=None

SHOW_GUI=False

TB="Traceback (most recent call last)"

class Tee(object):
	"""Copies everything written to stderr and counts tracebacks."""
	def __init__(self, real):
		self.real=real
		self.parts=[]
		self.n=0

	def write(self, s):
		self.real.write(s)
		self.parts.append(s)
		self.n+=s.count(TB)
		return len(s)

	def flush(self):
		self.real.flush()

	def since(self, pos):
		return "".join(self.parts[pos:])

TEE=None
app=None
RESULTS=[]
PROBLEMS={}

def setUpGui():
	"""Creates the application and imports the GUI. Must run before any other function here."""
	global app, V, guiglobals, QPTasksMonitor, createTask, taskTypeList, QPTable, QPTreeEdit
	global QPTreeItemProjectRoot, QPTreeItemTasksRoot, QPTreeItemPostprocRoot
	global QModelIndex, Qt, ROLES

	from PySide6.QtWidgets import QApplication
	from PySide6.QtCore import QModelIndex, Qt

	app=QApplication.instance() or QApplication([sys.argv[0]])

	import pyopus.gui.values as V
	from pyopus.gui import guiglobals
	from pyopus.gui.tasksmonitor import QPTasksMonitor
	from pyopus.gui.tasks import createTask, taskTypeList
	from pyopus.gui.table import QPTable
	from pyopus.gui.treeedit import QPTreeEdit
	from pyopus.gui.treeitems import QPTreeItemProjectRoot, QPTreeItemTasksRoot, QPTreeItemPostprocRoot

	ROLES=(
		Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole,
		Qt.ItemDataRole.CheckStateRole, Qt.ItemDataRole.DecorationRole,
		Qt.ItemDataRole.BackgroundRole, Qt.ItemDataRole.UserRole,
	)


def check(label, fn):
	"""Runs fn(). Returns True if neither an exception nor a printed traceback occurred."""
	pos=len(TEE.parts)
	n0=TEE.n
	problem=None
	try:
		fn()
	except Exception:
		problem=traceback.format_exc()
	app.processEvents()
	if TEE.n>n0:
		problem=(problem or "")+"\n[printed inside a Qt callback]\n"+TEE.since(pos)
	ok=problem is None
	RESULTS.append((label, ok))
	if not ok:
		PROBLEMS[label]=problem
	return ok


#
# Test data
#

def fillList(lst, templateName, base, n=2):
	tpl=getattr(V, templateName, None)
	if tpl is None:
		print("note: values."+templateName+" not found", file=sys.__stdout__)
		return
	for i in range(n):
		e=deepcopy(tpl)
		if isinstance(e, list) and len(e)>0 and isinstance(e[0], str):
			e[0]="%s%d" % (base, i+1)
		lst.append(e)

def buildProject():
	data=deepcopy(V.blankProject)

	# Create the task first on a blank project.
	# Task creation evaluates the project (variables, statistical parameters)
	# and fails if blank variables are present.
	ttype, tvar, _ = taskTypeList[0]
	tsk=createTask[ttype](data, tvar)
	tsk[0]="task1"
	try:
		tsk[1]['corners'].append(deepcopy(V.blankCorner))
	except Exception as e:
		print("note: could not add corner:", e, file=sys.__stdout__)
	data['tasks'].append(tsk)

	fillList(data['files'], 'blankFile', 'file')
	fillList(data['variables'], 'blankVariable', 'var')
	for v in data['variables']:
		# Give variables a value
		if isinstance(v, list) and len(v)>1:
			v[1]="1.0"
	fillList(data['heads'], 'blankHead', 'head')
	fillList(data['analyses'], 'blankAnalysis', 'an')
	fillList(data['measures'], 'blankMeasure', 'meas')
	fillList(data['designpar'], 'blankDesignParam', 'dp')
	fillList(data['oppar'], 'blankOpParam', 'op')
	fillList(data['statpar'], 'blankStatParam', 'sp')

	return data

def buildPostprocessing():
	pp=deepcopy(V.blankPostprocessing)
	pp['record']=None
	fillList(pp['measures'], 'blankMeasure', 'pmeas')
	plot=deepcopy(V.blankPlot)
	axes=deepcopy(V.blankAxes)
	trace=deepcopy(V.blankTrace)
	axes[1]['traces'].append(trace)
	plot[1]['axes'].append(axes)
	pp['plots']['plotlist'].append(plot)
	return pp


#
# Exercising
#

def walk(model, parent):
	for r in range(model.rowCount(parent)):
		ix=model.index(r, 0, parent)
		yield ix
		for sub in walk(model, ix):
			yield sub

def exerciseTable(tag, t):
	m=t.table_model

	def nrows():
		return m.rowCount(QModelIndex())

	def select0():
		if nrows()>0:
			t.writeSelection([(0,0)])
			t.writeCurrentIndex((0,0))

	def withSel(fn):
		def f():
			if len(t.readSelectedIndexes())>0:
				fn(False)
		return f

	steps=[
		("contextEnable", t.contextMenuEnableActions),
		("grab", t.grab),
		("addAfter", lambda: t.onAddAfter(False)),
		("addBefore", lambda: t.onAddBefore(False)),
		("select", select0),
		("copy", withSel(t.onCopy)),
		("paste", lambda: t.onPaste(False)),
		("selectAll", lambda: t.onSelectAll(False)),
		("invertSelection", lambda: t.onInvertSelection(False)),
		("select", select0),
		("moveDown", withSel(t.onMoveSelectedRowsDown)),
		("moveUp", withSel(t.onMoveSelectedRowsUp)),
		("clear", withSel(t.onClear)),
		("select", select0),
		("cut", withSel(t.onCut)),
		("select", select0),
		("delete", withSel(t.onDeleteSelectedRows)),
		("refreshView", t.refreshView),
		("grab", t.grab),
	]
	for name, fn in steps:
		check(tag+" table:"+name, fn)

def exerciseEditor(tag, ed):
	# Models registered by the editor
	for m, v in getattr(ed, "modelView", []):
		def cells(m=m):
			for r in range(m.rowCount(QModelIndex())):
				for c in range(m.columnCount(QModelIndex())):
					ix=m.index(r, c, QModelIndex())
					for role in ROLES:
						m.data(ix, role)
					m.flags(ix)
			for c in range(m.columnCount(QModelIndex())):
				m.headerData(c, Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole)
		check(tag+" model:"+type(m).__name__, cells)

	# Tables in the editor
	for t in ed.findChildren(QPTable):
		exerciseTable(tag, t)

	check(tag+" refreshView", ed.refreshView)
	check(tag+" forceCommit", ed.forceCommit)
	check(tag+" grab", ed.grab)

def exerciseTree(label, makeRoot):
	holder={}

	def setup():
		te=QPTreeEdit(None)
		te.setRootItem(makeRoot())
		te.resize(900, 600)
		te.show()
		holder['te']=te

	if not check(label+": create tree editor", setup):
		return
	te=holder['te']
	model=te.treeModel

	nodes=list(walk(model, QModelIndex()))
	nNodes=len(nodes)

	# Reverse order: rows deleted from a node's table never invalidate nodes visited later
	for ix in reversed(nodes):
		name=model.treePath(ix).name()
		tag=label+"/"+name

		def sel(ix=ix):
			te.tree.writeCurrentIndex(ix)
			te.tree.writeSelection([ix])

		if not check(tag+": select", sel):
			continue

		def roles(ix=ix):
			for role in ROLES:
				model.data(ix, role)
			model.flags(ix)
			model.parent(ix)
			model.hasChildren(ix)
		check(tag+": tree model", roles)

		ed=te.activeEditor
		if ed is None:
			continue
		exerciseEditor(tag+" -> "+type(ed).__name__, ed)

	# Tree actions and multiple selection on the first node with at least two children
	nodes=list(walk(model, QModelIndex()))
	parentIx=None
	for ix in nodes:
		if model.rowCount(ix)>=2:
			parentIx=ix
			break

	if parentIx is not None:
		tag=label+"/tree actions"
		c0=model.index(0, 0, parentIx)
		c1=model.index(1, 0, parentIx)
		tv=te.tree

		def selTwo():
			tv.writeCurrentIndex(c0)
			tv.writeSelection([c0, c1])

		def selOne():
			tv.writeCurrentIndex(c0)
			tv.writeSelection([c0])

		check(tag+": multiple selection (selection editor)", selTwo)
		check(tag+": multiple selection grab", te.grab)
		check(tag+": selectAll", lambda: tv.onSelectAll(False))
		check(tag+": invertSelection", lambda: tv.onInvertSelection(False))
		check(tag+": select one", selOne)
		check(tag+": contextEnable", tv.contextMenuEnableActions)
		check(tag+": expand", lambda: tv.onExpandNodes(False))
		check(tag+": collapse", lambda: tv.onCollapseNodes(False))
		check(tag+": copy", lambda: tv.onCopy(False))
		check(tag+": paste", lambda: tv.onPaste(False))
		check(tag+": select one again", selOne)
		check(tag+": moveDown", lambda: tv.onMoveDown(False))
		check(tag+": moveUp", lambda: tv.onMoveUp(False))
		check(tag+": cut", lambda: tv.onCut(False))

	check(label+": destroy", te.destroy)
	te.close()

	return nNodes


def exerciseMisc(data):
	def hosts():
		from pyopus.gui.hostseditor import QPHostsEditor
		h=QPHostsEditor()
		h.refreshCPUs()
		h.grab()
	check("misc: hosts editor", hosts)

	def createTaskDialog():
		from pyopus.gui.taskcreate import QPCreateTaskDialog
		d=QPCreateTaskDialog()
		d.grab()
		d.getTaskType()
	check("misc: create task dialog", createTaskDialog)

	def adaptive():
		from pyopus.gui.widgets import QPAdaptiveLineEdit
		w=QPAdaptiveLineEdit()
		w.setText("some text")
		w.sizeHint()
		w.grab()
	check("misc: adaptive line edit", adaptive)

	def indicators():
		from pyopus.gui.indicators import QPRelativePosition, QPPerformanceConstraint, QPPerformanceRange
		for w in [
			QPRelativePosition(0.5),
			QPPerformanceConstraint(0.5, 'above'),
			QPPerformanceConstraint(-0.5, 'below'),
			QPPerformanceRange(1.0, 0.0, 2.0, 1.0),
		]:
			w.resize(200, 30)
			w.show()
			w.grab()
	check("misc: indicators (painting)", indicators)

	def wizard():
		from pyopus.gui.wizgencorners import QPWizardCorners
		w=QPWizardCorners(data, {})
		w.show()
		w.page(0).headBoxes[0].setChecked(True)
		for _ in range(4):
			w.next()
			app.processEvents()
		w.grab()
		w.output()
	check("misc: corners wizard", wizard)

	def plotWindow():
		from pyopus.plotter.plotwidget import QPPlotWindow
		w=QPPlotWindow(figpx=(400, 300), dpi=100)
		f=w.getFigure()
		a=f.add_subplot(111)
		a.plot([0, 1, 2], [0, 1, 0])
		w.show()
		w.draw()
		w.grab()
		# Overlay is painted with float coordinates (as Matplotlib events deliver them)
		ov=w.getCanvas().overlay
		ov.setRubberband((10.0, 10.0), (100.5, 80.2))
		ov.setCrosshair((50.5, 40.5))
		ov.grab()
	check("misc: plot window", plotWindow)


def report():
	failed=[l for l, ok in RESULTS if not ok]
	lines=["checks: %d, failed: %d" % (len(RESULTS), len(failed))]
	for label in failed[:25]:
		lines.append("-"*70)
		lines.append("FAILED: "+label)
		lines.append(PROBLEMS[label][-1800:])
	if len(failed)>25:
		lines.append("... and %d more failures" % (len(failed)-25))
	return failed, "\n".join(lines)


@unittest.skipIf(PySide6 is None, "PySide6 not available")
class TestGuiSmoke(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		global TEE
		cls.oldPlatform=os.environ.get("QT_QPA_PLATFORM")
		if not SHOW_GUI:
			os.environ["QT_QPA_PLATFORM"]="offscreen"
		cls.oldStderr=sys.stderr
		TEE=Tee(sys.stderr)
		sys.stderr=TEE
		cls.oldCwd=os.getcwd()
		cls.tmp=tempfile.TemporaryDirectory()
		os.chdir(cls.tmp.name)
		setUpGui()

	@classmethod
	def tearDownClass(cls):
		from PySide6.QtGui import QGuiApplication
		guiglobals.tasksMonitor=None
		QGuiApplication.clipboard().clear()
		app.processEvents()
		os.chdir(cls.oldCwd)
		cls.tmp.cleanup()
		sys.stderr=cls.oldStderr
		if cls.oldPlatform is None:
			os.environ.pop("QT_QPA_PLATFORM", None)
		else:
			os.environ["QT_QPA_PLATFORM"]=cls.oldPlatform

	def setUp(self):
		RESULTS.clear()
		PROBLEMS.clear()
		holder={}

		def build():
			holder['data']=buildProject()
			holder['pp']=buildPostprocessing()

		def monitor():
			guiglobals.tasksMonitor=QPTasksMonitor()
			guiglobals.tasksMonitor.setProject(holder['data'])
			guiglobals.tasksMonitor.poll(sendStatusChanged=False)

		if check("build test data", build):
			check("tasks monitor", monitor)
		self.assertNoFailures()
		self.data=holder['data']
		self.pp=holder['pp']

	def assertNoFailures(self):
		failed, text=report()
		if failed:
			self.fail(text)

	def assertTreeOK(self, nNodes):
		self.assertNoFailures()
		self.assertTrue(nNodes, "tree editor has no nodes")

	def test_project_tree(self):
		data=self.data
		self.assertTreeOK(exerciseTree("project", lambda: QPTreeItemProjectRoot("Project", data, data)))

	def test_tasks_tree(self):
		data=self.data
		self.assertTreeOK(exerciseTree("tasks", lambda: QPTreeItemTasksRoot(data['tasks'], data)))

	def test_postprocessing_tree(self):
		pp=self.pp
		self.assertTreeOK(exerciseTree("postprocessing", lambda: QPTreeItemPostprocRoot(pp)))

	def test_misc_widgets(self):
		exerciseMisc(self.data)
		self.assertNoFailures()

if __name__=='__main__':
	unittest.main()
