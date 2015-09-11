Spawning remote tasks and collecting results
============================================

This example spawns remote tasks and then waits for the results. This demore reuqires at least 5 slots 
in the cluster (one for the spawner and 4 for the spawned tasks). 

File :file:`demo/parallel/vm/06-spawn-result.py`

.. literalinclude:: ../demo/parallel/vm/06-spawn-result.py

The :func:`pyEvaluator` function is defined in the :mod:`funclib` module (``demo/parallel/vm/funclib.py``). 
The function evaluates the expression that is passed to it as a string and returns the result. 

.. literalinclude:: ../demo/parallel/vm/funclib.py
  :pyobject: pyEvaluator
