PyOPUS design automation GUI
============================

We are going to introduce the use of the GUI via a demo example: design of a 
Miller opamp. All the examples are in folder 
`demo/gui/miller/ <../../../demo/gui/miller/>`_

The example is based on the demo presenting the use of the PyOPUS library for 
designing a Miller opamp which can be found in folder 
`demo/design/miller/ <../../../demo/design/miller/>`_

.. toctree::
   :maxdepth: 2
   
   gui.introduction.rst
   

Setting up a simple example

  * Netlist fragments, models, and the project file
  * Specifying the input files
  * Setting up the simulator
  * Setting up analyses
  * Setting up parameters

A simple design task for evaluating the circuit

  * Design parameters
  * Adding corners
  * Task settings
  * Output
  * Starting the task
  * Task directory
  * Viewing the log 
  * Debugging analyses
  * Opening the results
  * Unlocking a failed task

Post-processing of results

  * Opening the results tab
  * Inspectine result nodes
  * Postprocessing performance measures 
  * Visualization of waveforms
  * Postprocessing setup file

Preparing for advanced design tasks

  * Setting up variables
  * Setting up performance measures

Advanced design task example: nominal design

  * Setting up the design task
  * Running and stopping the task
  * Debugging performance measures
  * Examining the results
  * Postprocessing the results

Parallelization
  
  * Prerequisites
  * Setting up the list of hosts
  * Task MPI settings
  * Running a task in parallel 
  * Checking the status of hosts
  * Interpreting the log
 
Design across multiple corners

  * Setting up the design task
  * Adding corners to the task
  * Running the task and viewing the results
  * Postprocessing the results

Inspecting a result file from command line
