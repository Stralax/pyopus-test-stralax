
__all__ = [ 'styleWidget', 'enableWidget' ]

styles = {
	'monospace': "font-family: Monospace;", 
	'folder': "background-color: rgb(200,255,200); color: black;", 
	'error': "background-color: rgb(255,200,200); color: black;", 
	'disabled': "color: gray; background: lightgray;",
}

def styleWidget(w, nameList):
	w.setStyleSheet(" ".join([ styles[s] for s in nameList ]))

def enableWidget(w, flag=True, baselineStyle=[]):
	w.setReadOnly(not flag)
	styleWidget(w, baselineStyle if flag else baselineStyle+['disabled'])
	
	