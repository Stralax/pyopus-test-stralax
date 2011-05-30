"""
**Optimization algorithms and test function suites module**

This module provides unconstrained and bound constrained optimization 
algorithms. 

Suites of test functions for local and global optimization algorithms are also 
available. 

Everything from the submodules of this module is imported to the main PyOPUS 
module, wxcept for the :mod:`mgh` and the :mod:`glbctf` submodules which are 
imported as ``mgh`` and ``glbctf``. 

The :mod:`mgh` and the :mod:`glbctf` submodule are self-contained and can be 
used separately from PyOPUS by simply copying ``mgh.py`` or the ``glbctf.py`` 
file to your own project. 

Optimization algorithms search for the argument which results in the lowest 
possible value of the **cost function**. The search can be **constrained** 
meaning that only certain values of the argument are allowed. 

**Iteration of the optimization algorithm** is another name for the 
consecutive number of the cost function evaluation. 
"""

from base import *
from coordinate import *
from hj import *
from nm import *
from boxcomplex import *
from sanm import *
from psade import *
from ppe import *

import mgh
import glbctf

