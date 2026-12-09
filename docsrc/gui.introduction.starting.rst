Starting the GUI
================

The PyOPUS design automation GUI is started by typing 

.. code-block:: none
  
   pyog

Alternatively you can also type 

.. code-block:: none
  
   python3 -m pyopus.gui
   
The ``pyog`` command has some command line arguments

.. code-block:: none
  
   pyog [project_file.pog|log_file.log|results_file.sqlite]
   
opens a project file, a log, or a results database. Multiple files can 
be specified with the restriction that only one of them can be a project 
file.

The following options require a project file and refer to design tasks
in that project.

.. code-block:: none

   --log TASK       open the log of design task TASK in a tab
   --results TASK   open the results of design task TASK in a tab
   --tasks          activate the design tasks tab

The MPI hosts list is not a part of the project. The following option
can be used without a project file.

.. code-block:: none

   --hosts          open the MPI hosts tab

Tabs are opened in the order in which files and options are given, the
last one is active. Without these options the project tab is active.
For example

.. code-block:: none

   pyog miller.pog --results corners --log corners

opens the results and the log of task ``corners``, with the log tab active.

To get a short help message you can type

.. code-block:: none
  
   pyog -h
   
or 

.. code-block:: none
  
   pyog --help
   
