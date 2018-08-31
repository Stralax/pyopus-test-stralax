Task settings
=============

By default the circuit will be evaluated only for those corner-analysis 
pairs for which performance measures exist that are computed from the results 
of these analyses. Because we did not define any performance measures PyOPUS 
will not evaluate the circuit at all. 

.. figure:: gui-evaluation-settings.png
	:scale: 75%
	
	Task settings for Miller opamp evaluation. 

To force evaluation of all possible corner-analysis pairs select the 
Task settings item under the task's tree item and change the Optimization 
method to "Evaluate only (all corner-analysis pairs)". 

There are several other settings available but they are not relevant for 
what we are trying to do, i.e. evaluate a circuit for a particular set of 
parameters. 
