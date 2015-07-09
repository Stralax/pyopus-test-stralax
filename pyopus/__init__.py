"""
PyOPUS is a library for simulation-based circuit optimization. It provides
several optimization algorithms (Coordinate Search, Hooke-Jeeves,
Nelder-Mead Simplex, Successive Approximation Simplex, PSADE (global), MADS, ...).
Optimization algorithms can be fitted with plugins that are triggered at
every function evaluation and have full access to the internals of the
optimization algorithm.

PyOPUS currently supports SpiceOpus, HSPICE, and SPECTRE (supports OP, DC, 
AC, TRAN, and NOISE analyses, supports collecting of device properties 
like Vdsat). The simulator interface is simple can be easily extended to 
support any simulator.

PyOPUS provides an extensible library of postprocessing functions which
enable you to easily extract performance measures like gain, bandwidth, rise
time, slew-rate, etc. from simulation results.

The collected performance measures can be further post-processed to obtain
a user-defined cost function which can be used for guiding the optimization
algorithms toward better circuits.

PyOPUS provides means for evaluating sensitivity, worst case performance, 
worst case distance (parametric yield approximation), and parametric yield 
(via Monte Carlo analysis). Automated design across a large number of corners 
as well as automated design for achieving a parametric yield target are also 
available. 

Parallel computing is supported through the use of the MPI library. The
cluster of computers is represented by a VirtualMachine object which
provides a simple interface to the underlying MPI library. Parallel programs 
can be written with the help of a simple cooperative mutitasking OS. This 
OS can outsource function evaluations to computing nodes. Writing parallel 
programs follows the UNIX philosophy. Running a function remotly can be 
achieved by the ``Spawn`` OS call. One or more remotely evaluated function 
can be waited on by using the ``Join`` OS call. The OS is capable of running 
a parallel program on a single computing node using cooperative multitasking
OS or on a set of multiple computing nodes using a VirtualMachine object. 
Parallelism can be introduced on multiple levels of the program (i.e. function 
evaluation, optimization, ...). 

PyOPUS provides a plotting mechanism based on MatPlotLib and wxPython which
has an interface and capabilities similar to those available in Matlab.
The plots are handled by a separate thread so you can write your programs
just like you are were used to in Matlab. The plotting capability is used in
the visual module that enables the programmer to visualize the simulation
results after or even during the optimization run. 
"""

from misc.identify import revision, locationID 
# print("pyOpus library R%d @ %s, (c)2008-2011 Arpad Buermen" % (revision, locationID()))
