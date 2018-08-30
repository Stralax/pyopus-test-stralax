Adding a corner to the task
===========================

Under the Corners item of the task add a new item. Name it ``nominal`` 
and select it. Corner names must be unique identifiers. 
Under "Simulator setups" add ``opus``. Multiple simulator 
setups can be set for a corner. The corner is valid only for those 
simulator setups that are listed here. 

.. figure:: gui-evaluation-corners.png
	:scale: 75%
	
	Adding a corner for nominal operating parameters and typical 
	MOS transistor models to the task. 

Under "Input modules" add ``tm``. This means that for the ``nominal`` 
corner the typical MOS transistor models will be used. If you have 
multiple device types you can add multiple input modules. 

Under parameters the values of operating and statistical parameters 
must be specified. Copy the parameter names from the project. You can 
select a part of the table and copy it to the clipboard. Then create a 
new row in the Parameters table of the corner and paste the names of the 
operating parameters. Add another row at the end of the table and copy 
the statistical parameter names to the Parameters table of the corner. 
Finally, set the ``vdd`` and the ``temperature`` parameters to 1.8 and 
25. The statistical parameters should be set to 0. 

.. figure:: gui-evaluation-corners-wizard-start.png
	:scale: 75%
	
	Starting the "Generate corners" wizard. 

The corner is now ready. You could add multiple corners to the list. 
In that case the circuit will be evaluated for all of the listed corners.
This manual procedure is quite awkward. Corners can be added much faster 
by invoking the "Generate corners" wizard. The wizard can be started 
by clicking the "Generate corners" button under the Corners item. 

.. figure:: gui-evaluation-corners-wizard-setups.png
	:scale: 75%
	
	Choosing the simulator setups for the corner generator. 
	
In the first step of the wizard check the simulator setups for which 
you are generating corners (in our case only the "opus" simulator setup 
will be available). Also check options "Include operating parameters" and 
"Include statistical parameters" which will add these parameters to the 
generated corner. 

.. figure:: gui-evaluation-corners-wizard-modules.png
	:scale: 75%
	
	Choosing the input modules for the corner generator. 

In the second step you select module groups. In our case we want only one 
module group which comprises the "tm" module. Therefore enter any string 
in the first column of the row where "tm" is located. We don't want the 
name of the generated corners to include any model name alias. Therefore 
delete the Alias column in the table. 

.. figure:: gui-evaluation-corners-wizard-parameters.png
	:scale: 75%
	
	Specifying the parameter values for the corner generator. 

In the third step you set the parameter values for the generated corners. 
The table is already filled with the two extreme operating parameter values 
for both operating parameters and zeros for the statistical parameters. 
Delete the greater two values of operating parameters (2.0 for vdd and 
100 for temperature). Set vdd to 1.8 and temperature to 25 (nominal values). 
Because every parameter has only one value specified and all module 
groups have only one module only one corner will be generated. 

.. figure:: gui-evaluation-corners-wizard-naming.png
	:scale: 75%
	
	Specifying how the generated corners will be named.

Finally, you must specify how the corners will be named. Under "Name prefix" 
enter "nominal". Disable "Enumerate corners" because we will generate only 
one corner. 

.. figure:: gui-evaluation-corners-wizard-overview.png
	:scale: 75%
	
	Overview of the corners that will be generated. 
	
An overview of generated corners will be given. After confirming it the 
corners will be generated and added to the task's list of corners. 

.. figure:: gui-evaluation-corners-wizard-result.png
	:scale: 75%
	
	The generated nominal corner in the list of corners. 
