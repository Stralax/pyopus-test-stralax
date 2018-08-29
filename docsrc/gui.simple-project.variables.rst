Defining variables
==================

We are going to define two variables holding the names of the MOS transistor 
instances and flags specifying whthere these transistors are of NMOS type. 
Variables can be single values of type integer, float, boolean (True or False) 
or string not containing whitespace characters. Lists of values are specified 
by separating the values with whitespace. 

.. figure:: gui-project-variables.png
	:scale: 75%
	
	Defining a variable in the GUI. 
	
Sometimes variable values are a bit more complicated and cannot be specified 
with the above restrictions (e.g. a list with one element, strings containing 
whitespace). In such cases you can prepend a hash (#) in front of the variable 
definition. Everything that follows after the hash is a Pythonic expression 
that evaluates to the variable's value. The contents of variable ``mosList`` 
can be specified in two ways. Either as 

.. code-block:: none

   xmn1 xmn2 xmn3 xmn4 xmn5 xmp1 xmp2 xmp3
   
or as 

.. code-block:: none

   #['xmn1', 'xmn2', 'xmn3', 'xmn4', 'xmn5', 'xmp1', 'xmp2', 'xmp3']

With the latter syntax we specify the ``isNmos`` variable which is list of 
flags specifying whether a transistor is of type NMOS.  

.. code-block:: none

   #[1, 1, 1, 1, 1, 0, 0, 0]
