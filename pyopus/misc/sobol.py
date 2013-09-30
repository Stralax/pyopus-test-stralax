"""
**Sobol sequence generator** 

Details can be found in

S. Joe and F. Y. Kuo, Remark on Algorithm 659: Implementing Sobol's 
quasirandom sequence generator, ACM Trans. Math. Softw. 29, 49-57 (2003). 

S. Joe and F. Y. Kuo, Constructing Sobol sequences with better two-dimensional 
projections, SIAM J. Sci. Comput. 30, 2635-2654 (2008). 

The code is a modification (efficiency reasons) of the code published at 
http://web.maths.unsw.edu.au/~fkuo/sobol/
"""

import _sobol
import numpy as np
import copy

__all__ = [ 'Sobol' ] 

class Sobol:
	def __init__(self, dim, N=2**32):
		self.dim=dim
		self.N=N
		self.L=int(np.ceil(np.log(N)/np.log(2)))
		
		self.V=_sobol.precompute(self.dim, self.L)
		
		self.reset()
		
	def reset(self):
		self.index=np.zeros(1, dtype=np.uint32)
		self.X=np.zeros(self.dim, dtype=np.uint32)
		
	def skip(self, n):
		_sobol.generate(self.dim, self.L, self.V, self.index, self.X, n, 0)
	
	def get(self, n):
		return _sobol.generate(self.dim, self.L, self.V, self.index, self.X, n, 1)
	
	def clone(self):
		return copy.deepcopy(self)
