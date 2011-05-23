"""
**Simulator support module**

Nothing except for the :func:`simulatorClass` function is imported from this module to the main 
PyOPUS module. 
"""

__all__=[ 'simulatorClass' ]

simulators={
	'SpiceOpus': 'spiceopus', 
	'HSpice': 'hspice'
}
"""
A dictionary with simulator class for name holding the 
module names corresponding to simulator classes. 
"""

def simulatorClass(className): 
	"""
	Returns the class object of the simulator named *className*. 
	Raises an exception if the simulator class object is not found. 
	
	This function provides on-demand loading of simulator classes. 
	
	To create a simulator object of the class SpiceOpus and put it in ``sim`` use::
	
		from pyopus import simulatorClass
		Simulator=simulatorClass('SpiceOpus')
		sim=Simulator()
	"""
	return __import__("pyopus.simulator."+simulators[className], globals(), locals(), [className]).__dict__[className]

"""
Hello world
"""
