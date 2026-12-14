#!/usr/bin/env python3
"""
Demonstration of a GUI bug: reloading an editor overwrites the data.

Run from the repository root:

    python3 tests/test_gui_mapper_submit.py

To see the editors on the screen (PowerShell):

    $env:SHOW_GUI="1"; python tests/test_gui_mapper_submit.py

Editors (QPEditCBDSettings, QPEditCBDOutput, QPEditMPI, ...) map the data to
widgets with QDataWidgetMapper. The change signals of the checkboxes
(stateChanged) and of the combo boxes (currentIndexChanged) are connected to
triggerSubmit() which calls QDataWidgetMapper.submit(). These signals are also
emitted when the mapper itself loads data into the widgets (refreshView() ->
toFirst()). submit() then writes ALL widgets back into the model. Widgets that
were not yet loaded still hold values of the previous data, so these old
values overwrite the new data while it is being loaded.

Typical symptom: a newly created global task (method ParallelSADE) ends up with
a different method (e.g. noneFull) or with wrong checkbox states.

The test builds an editor with data of one task, then replaces the data with
data of another task and calls refreshView(), exactly as the GUI does when the
tree item is refreshed. Then it checks that the data is unchanged by the
refresh. Every field that was changed is reported.

Expected result with the bug present: FAIL (the output lists the damaged
fields). After the fix: OK.
"""
import os, sys, unittest
from copy import deepcopy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

try:
	import PySide6
except ImportError:
	PySide6=None

# Set the environment variable SHOW_GUI=1 to see the editor on the screen
# (the editor is shown before and after refreshView(), with a pause after each). 
# Otherwise the offscreen platform is used and no display is needed. 
SHOW_GUI=os.environ.get("SHOW_GUI", "")  not in ("", "0")
PAUSE_MS=3000

if not SHOW_GUI:
	os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


class FakeTreePath(object):
	"""Minimal replacement for the tree path that editors use to get the data."""
	def __init__(self, data):
		self._data=data

	def data(self):
		return self._data

	def rootData(self):
		return {}


@unittest.skipIf(PySide6 is None, "PySide6 not installed")
class TestMapperSubmit(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		from PySide6.QtWidgets import QApplication
		cls.app=QApplication.instance() or QApplication([])

	def reloadAndCompare(self, editorClass, dataBefore, dataAfter, fields, sub=lambda d: d):
		"""
		Create the editor with dataBefore, replace its content with dataAfter,
		call refreshView() and compare the data with dataAfter.
		
		*sub* extracts the dictionary with the *fields* from the data (axes data
		is a [name, dictionary] pair).
		"""
		data=deepcopy(dataBefore)
		editor=editorClass(FakeTreePath(data))

		if SHOW_GUI:
			from PySide6.QtTest import QTest
			editor.setWindowTitle("%s - BEFORE refreshView() (old data)" % editorClass.__name__)
			editor.resize(500, 700)
			editor.show()
			QTest.qWait(PAUSE_MS)

		# Replace the content in place (the editor holds a reference to this dict)
		sub(data).update(deepcopy(sub(dataAfter)))
		expected={ f: deepcopy(sub(dataAfter)[f]) for f in fields }

		editor.refreshView()

		if SHOW_GUI:
			editor.setWindowTitle("%s - AFTER refreshView() (should show new data)" % editorClass.__name__)
			QTest.qWait(PAUSE_MS)
			editor.close()

		damaged=[]
		for f in fields:
			if sub(data)[f]!=expected[f]:
				damaged.append("  %-16s expected %r, but got %r" % (f, expected[f], sub(data)[f]))

		self.assertFalse(
			damaged,
			"\nrefreshView() of %s changed data that it should only display:\n%s" % (
				editorClass.__name__, "\n".join(damaged)
			)
		)

	def test_cbd_settings(self):
		# Task settings as created by the GUI for a global design task
		from pyopus.gui.editcbdsettings import QPEditCBDSettings
		from pyopus.gui.cbdnew import blankCBDTask

		evalTask=deepcopy(blankCBDTask['settings'])

		globalTask=deepcopy(blankCBDTask['settings'])
		globalTask.update({
			'method': 'ParallelSADE',
			'maxiter': '77',
			'stopsatisfied': False,
			'forwardsolution': False,
			'relevantcorners': False,
		})

		self.reloadAndCompare(
			QPEditCBDSettings, evalTask, globalTask,
			['method', 'maxiter', 'stoptol', 'initialstep', 'stopsatisfied', 'forwardsolution', 'relevantcorners']
		)

	def test_cbd_output(self):
		from pyopus.gui.editcbdoutput import QPEditCBDOutput
		from pyopus.gui.cbdnew import blankCBDTask

		before=deepcopy(blankCBDTask['output'])

		after=deepcopy(blankCBDTask['output'])
		after.update({
			'savewaveforms': 'always',
			'keepfiles': True,
			'saveallresults': True,
			'taskdebug': '5',
		})

		self.reloadAndCompare(
			QPEditCBDOutput, before, after,
			['savewaveforms', 'keepfiles', 'saveallresults', 'taskdebug', 'simulatordebug']
		)

	def test_cbd_mpi(self):
		from pyopus.gui.editmpi import QPEditMPI
		from pyopus.gui.cbdnew import blankCBDTask

		before=deepcopy(blankCBDTask['mpi'])

		after=deepcopy(blankCBDTask['mpi'])
		after.update({
			'processors': '4',
			'mirror': False,
			'persistent': False,
		})

		self.reloadAndCompare(
			QPEditMPI, before, after,
			['processors', 'mirror', 'persistent']
		)

	def test_post_axes(self):
		# Axes of a plot. Switching from linear to semi-logarithmic axes
		# must not be reverted by the editor. 
		from pyopus.gui.editpostaxes import QPEditPostAxes
		from pyopus.gui.values import blankAxes
		
		before=deepcopy(blankAxes)
		before[1].update({'type': 'lin', 'aspect': True, 'xgrid': True, 'ygrid': True})
		
		after=deepcopy(blankAxes)
		after[1].update({'type': 'xlog', 'aspect': False, 'xgrid': False, 'ygrid': False, 'xlabel': 'f'})
		
		self.reloadAndCompare(
			QPEditPostAxes, before, after, 
			['type', 'aspect', 'xgrid', 'ygrid', 'xlabel'], 
			sub=lambda d: d[1]
		)

	def countContentChanged(self, editorClass, dataBefore, dataAfter, sub=lambda d: d):
		"""
		Create the editor with dataBefore, replace its content with dataAfter,
		call refreshView() and return how many times the editor emitted
		contentChanged.
		"""
		data=deepcopy(dataBefore)
		editor=editorClass(FakeTreePath(data))

		counter=[0]
		editor.contentChanged.connect(lambda: counter.__setitem__(0, counter[0]+1))

		sub(data).update(deepcopy(sub(dataAfter)))
		editor.refreshView()

		return counter[0]

	def test_post_axes_no_content_changed_on_refresh(self):
		# In the results viewer contentChanged of the axes editor triggers a
		# redraw of the plot (QPResultsViewer.onContentChanged ->
		# requestRefresh() -> recompute() -> buildPlot()).
		# Showing data (refreshView) must not emit contentChanged. Every
		# emission is an extra redraw of the plot.
		from pyopus.gui.editpostaxes import QPEditPostAxes
		from pyopus.gui.values import blankAxes

		before=deepcopy(blankAxes)
		before[1].update({'type': 'xlog', 'aspect': True, 'xgrid': True, 'ygrid': True})

		after=deepcopy(blankAxes)
		after[1].update({'type': 'lin', 'aspect': False, 'xgrid': False, 'ygrid': False})

		n=self.countContentChanged(QPEditPostAxes, before, after, sub=lambda d: d[1])
		self.assertEqual(
			n, 0,
			"\nrefreshView() of QPEditPostAxes emitted contentChanged %d time(s), expected 0. "
			"Every emission causes an extra redraw of the plot and can overwrite the data." % n
		)

	def test_cbd_settings_no_content_changed_on_refresh(self):
		from pyopus.gui.editcbdsettings import QPEditCBDSettings
		from pyopus.gui.cbdnew import blankCBDTask

		before=deepcopy(blankCBDTask['settings'])

		after=deepcopy(blankCBDTask['settings'])
		after.update({
			'method': 'ParallelSADE',
			'maxiter': '77',
			'stopsatisfied': False,
			'forwardsolution': False,
			'relevantcorners': False,
		})

		n=self.countContentChanged(QPEditCBDSettings, before, after)
		self.assertEqual(
			n, 0,
			"\nrefreshView() of QPEditCBDSettings emitted contentChanged %d time(s), expected 0." % n
		)


if __name__=='__main__':
	unittest.main(verbosity=2)
