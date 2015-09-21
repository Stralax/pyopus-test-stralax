Using the performance evaluator
===============================

This demo shows how to use the :class:`PerformanceEvaluator` class for 
generating the simulator jobs and evaluating the collected simulation results. 
Read the :ref:`tut-evaluation-spiceopus` chapter to learn about the sample 
circuit and the device model files. The example uses the SPICE OPUS circuit 
simulator. 

The circuit description is split in two files. The ``demo/evaluation/02-evaluator/opamp.inc`` 
file contains the definition of the Miller opamp subcircuit. 

.. literalinclude:: ../demo/evaluation/02-evaluator/opamp.inc

File ``demo/evaluation/02-evaluator/topdc.inc`` contains the testbench circuit 
surrounding the opamp. This circuit is used for evaluating the opamp's 
performance.

.. literalinclude:: ../demo/evaluation/02-evaluator/topdc.inc

File: ``demo/evaluation/02-evaluator/runme.py``

.. literalinclude:: ../demo/evaluation/02-evaluator/runme.py
