Writing a custom dispatcher
===========================

This time we build a custom asynchronous job dispatcher. Again the function :func:`jobProcessor` 
is defined in :file:`demo/parallel/cooperative/funclib.py`. 

.. literalinclude:: ../demo/parallel/cooperative/funclib.py
	:pyobject: jobProcessor 

File :file:`demo/parallel/cooperative/05-asyncloop.py`

.. literalinclude:: ../demo/parallel/cooperative/05-asyncloop.py

