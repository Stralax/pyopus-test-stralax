# Optimize D.M Gay suite (MGH suite + bounds) with Bound Constrained Successive Approximation Nelder-Mead optimizer. 

from pyopus import *
from pyopus.optimizer.mgh import *
from numpy import array, sqrt, where
from time import clock
from sys import stdout

# Custom reporter that prints dots 
class MyReporter(Reporter):
	def __init__(self, name, iterSpacing=1, concise=False, printImprovement=True):
		Reporter.__init__(self)
		self.name=name
		self.iterSpacing=iterSpacing
		self.concise=concise
		self.printImprovement=printImprovement
		self.fbest=None
		self.lastPrintout=None
	
	def reset(self):
		fbest=None
		
	def __call__(self, x, f, opt, annot):
		report=False
		
		if self.fbest is None:
			self.lastPrintout=opt.niter
			self.fbest=f
			report=True
		
		if self.fbest>f and self.printImprovement:
			self.fbest=f
			report=True
		
		if opt.niter-self.lastPrintout>=self.iterSpacing: 
			report=True
		
		if report:
			if self.concise:
				stdout.write(".")
			else:
				print("%30s (%2d) iter=%-6d f=%12.4e fbest=%12.4e" % (self.name[:30], x.size, opt.niter, f, self.fbest))
			self.lastPrintout=opt.niter
	
# Reduce gradient
def reduceGradient(x, g, xlo, xhi, tol=1e-6):
	# Get tolerance
	xtol=(xhi-xlo)*tol
	
	# Make a copy of gradient
	gout=g.copy()
	
	# Check if x is at a lower bound
	gout[where((x<=xlo+xtol) & (g<0))[0]]=0.0
	
	# Check if x is at a lower bound
	gout[where((x>=xhi-xtol) & (g>0))[0]]=0.0
	
	return gout

# D. M. Gay suite

# Original
# suite=[ 
# 	[ HelicalValley(n=3) ],
# 	[ BiggsEXP6(n=6) ], 
# 	[ Gaussian(n=3) ], 
# 	[ PowellBadlyScaled(n=2) ], 
# 	[ Box3D(n=3) ], 
# 	[ VariablyDimensioned(n=10) ]
# 	[ Watson(n=9) ], 
# 	[ Watson(n=12) ], 
# 	[ PenaltyI(n=10) ], 
# 	[ PenaltyII(n=1) ], 
# 	[ PenaltyII(n=4) ], 
# 	[ PenaltyII(n=10) ], 
# 	[ BrownBadlyScaled(n=2) ], 
# 	[ BrownAndDennis(n=4) ], 
# 	[ GulfResearchAndDevelopement(n=3) ], 
# 	[ Trigonometric(n=10) ],
# 	[ ExtendedRosenbrock(n=2) ], 
# 	[ ExtendedPowellSingular(n=4) ], 
# 	[ Beale(n=2) ], 
# 	[ Wood(n=4) ], 
# 	[ Chebyquad(n=7) ], 
# 	[ Chebyquad(n=8) ], 
# 	[ Chebyquad(n=9) ], 
# 	[ Chebyquad(n=10) ], 
# 	
# 	[ LinearFullRank(n=5) ],
# 	[ LinearRank1(n=5) ], 
# 	[ LinearRank1ZeroColumnsAndRows(n=5) ], 
# 	# Rosenbrock 2 repeated
# 	# Helical valley 3 repeated
# 	# Powell singular 4 repeated
# 	[ FreudensteinAndRoth(n=2) ], 
# 	[ Bard(n=3) ], 
# 	[ KowalikAndOsborne(n=4) ], 
# 	[ Meyer(n=3) ], 
# 	[ Watson(n=6) ], 
# 	# Watson 9 repeated
# 	# Watson 12 repeated
# 	# Box 3D repeated
# 	[ JennrichAndSampson(n=2) ], 
# 	# Brown and Dennis 4 repeated
# 	[ Chebyquad(n=1) ], 
# 	# Chebyquad 8 repeated
# 	# Chebyquad 9 repeated
# 	# Chebyquad 10 repeated
# 	[ BrownAlmostLinear(n=10) ], 
# 	[ BrownAlmostLinear(n=30) ], 
# 	[ BrownAlmostLinear(n=40) ], 
# 	[ Osborne1(n=5) ], 
# 	[ Osborne2(n=11) ], 
# ]

if __name__=='__main__':
	suite=[ 
		[ PenaltyII(n=1) ], 
		[ Chebyquad(n=1) ], 
		[ PowellBadlyScaled(n=2) ], 
		[ BrownBadlyScaled(n=2) ], 
		[ ExtendedRosenbrock(n=2) ], 
		[ Beale(n=2) ], 
		[ FreudensteinAndRoth(n=2) ], 
		[ JennrichAndSampson(n=2) ], 
		[ HelicalValley(n=3) ],
		[ Gaussian(n=3) ], 
		[ Box3D(n=3) ], 
		[ GulfResearchAndDevelopement(n=3) ], 
		[ Bard(n=3) ], 
		[ Meyer(n=3) ], 
		[ PenaltyII(n=4) ], 
		[ ExtendedPowellSingular(n=4) ], 
		[ BrownAndDennis(n=4) ], 
		[ Wood(n=4) ], 
		[ KowalikAndOsborne(n=4) ], 
		[ LinearFullRank(n=5) ],
		[ LinearRank1(n=5) ], 
		[ LinearRank1ZeroColumnsAndRows(n=5) ], 
		[ Osborne1(n=5) ], 
		[ BiggsEXP6(n=6) ], 
		[ Watson(n=6) ], 
		[ Chebyquad(n=7) ], 
		[ Chebyquad(n=8) ], 
		[ Chebyquad(n=9) ], 
		[ Watson(n=9) ],
		[ VariablyDimensioned(n=10) ], 
		[ PenaltyI(n=10) ], 
		[ PenaltyII(n=10) ], 
		[ Trigonometric(n=10) ],
		[ Chebyquad(n=10) ], 
		[ BrownAlmostLinear(n=10) ], 
		[ Osborne2(n=11) ], 
		[ Watson(n=12) ], 
		[ BrownAlmostLinear(n=30) ], 
		[ BrownAlmostLinear(n=40) ], 
		[ Quadratic(n=4) ], 
		[ Quadratic(n=16) ], 
		[ Quadratic(n=32) ], 
		[ Quadratic(n=64) ]
	]

	t1=clock()

	indices=[2]
	indices=range(30,35)
	indices=range(35,len(suite))
	indices=range(len(suite))
	indices=range(0,20)
	# indices=[36]

	results=[None]*len(suite)

	for i in indices: 
		probdef=suite[i]
		prob=probdef[0]
		
		# Some problems have xinitial violating [xl,xh]
		# Components outside [xl,xh] are set to (xl+xh)/2
		center=(prob.xl+prob.xh)/2
		ind=where((prob.initial<prob.xl) | (prob.initial>prob.xh))[0]
		ini=prob.initial.copy()
		ini[ind]=center[ind]
		
		print("\nProcessing "+str(i)+": "+prob.name+" ("+str(prob.n)+") ")
		
		opt=BCSANelderMeadOptimizer(prob.f, prob.xl, prob.xh, debug=0)
		opt.installPlugin(MyReporter(prob.name, 100, concise=True, printImprovement=False))
		opt.maxiter=100000
		if len(probdef)==1:
			opt.reset(ini)
			opt.delta=opt.buildGrid(100)
		else:
			opt.reset(probdef[1])
			opt.delta=opt.buildGrid(100)
		
		dt=clock()
		opt.run()
		dt=clock()-dt
		
		gini=reduceGradient(prob.initial, -prob.g(prob.initial), prob.xl, prob.xh)
		gend=reduceGradient(opt.x, -prob.g(opt.x), prob.xl, prob.xh)
		
		result={ 
			'i': opt.niter, 
			'x': opt.x, 
			'f': opt.f, 
			'gi': sqrt((gini**2).sum()), 
			'ge': sqrt((gend**2).sum()), 
			't': dt
		}
		
		print("%d evaluations" % opt.niter)
		
		results[i]=result
		

	print "\n"
	for i in indices:
		prob=suite[i][0]
		print "%2d: %30s (%2d) : ni=%6d f=%16.8e gi=%8.1e ge=%8.1e  gr=%8.1e" % (
			i, 
			prob.name[:30], 
			prob.initial.size, 
			results[i]['i'], 
			results[i]['f'], 
			results[i]['gi'], 
			results[i]['ge'], 
			results[i]['gi']/results[i]['ge'],
		)

	t2=clock()

	print("\ntime=%f" % (t2-t1))
