from ..evaluator.posteval import *

from ..misc.debug import DbgSetDefaultPrinter, DbgSetup
from ..misc.dbgprint import MemoryMessagePrinter
from .. import PyOpusError

__all__ = [ "evaluatePostMeasures" ]


def evaluatePostMeasures(folder, files, ppStruct):
	measures=ppStruct['measures']
	
	DbgSetup(prefix=False)
	
	mmp=MemoryMessagePrinter()
	DbgSetDefaultPrinter(mmp)
	
	try:
		pe=PostEvaluator(resultsFolder=folder, files=files, measures=measures)
		pe.evaluateMeasures()
	
	except PyOpusError as e:
		return str(e), None
	
	return mmp.messages(), pe.results
	
	
	
