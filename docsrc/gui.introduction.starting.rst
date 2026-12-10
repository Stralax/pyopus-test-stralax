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
   --project        activate the project tab

Tabs are opened in the order in which files and options are given, the
last one is active. Without these options the project tab is active.
For example

.. code-block:: none

   pyog miller.pog --results corners --log corners

opens the results and the log of task ``corners``, with the log tab active.

Design tasks can also be controlled without opening the GUI window, e.g.
from scripts. These task actions require a project file and do not need
a display.

.. code-block:: none

   --clear TASK            delete results of TASK (folder TASK and TASK.sqlite)
   --start TASK            start TASK, wait until it is running
   --start-parallel TASK   start TASK in MPI mode, wait until it is running
   --stop TASK             stop TASK, wait until it is stopped
   --unlock TASK           delete the lock files of a lost TASK or a TASK
                           with inconsistent lock files
   --wait TASK             wait until TASK is finished, error if it finished
                           with exit status other than 0 or is lost
   --finished TASK         exit code 0 if TASK is finished, 1 if not
   --status TASK           exit code of TASK's status (see below)
   --overwrite             allow --start/--start-parallel to delete existing
                           results (applies regardless of its position)
   --force                 allow --unlock in any state (applies regardless
                           of its position)
   --timeout MS           how long --start, --start-parallel, --stop, and
                           --unlock wait in milliseconds (default 10000)
   --wait-timeout S        how long --wait waits in seconds (by default
                           there is no limit, 'forever' removes the limit)

``--timeout`` and ``--wait-timeout`` apply to the actions that follow
them on the command line.

There are two kinds of actions. Sequence actions (``--clear``,
``--start``, ``--start-parallel``, ``--stop``, ``--unlock``, and
``--wait``) are performed in the order given. The exit code is 0 on
success and 1 on error. The first error aborts the sequence. Query
actions (``--finished`` and ``--status``) end the sequence with their
own exit code. Errors are printed to the standard error stream, progress
messages to the standard output.

``--wait`` does not start the task. It fails immediately if the task
is not starting, running, stopping, or finished. It also fails if the
task finished with exit status other than 0, if the task is lost, or
if the wait timeout expires.

``--start`` and ``--start-parallel`` fail if the task's results exist
(i.e. the GUI would ask for a confirmation), unless ``--overwrite`` is
given. ``--clear``, ``--start``, and ``--start-parallel`` fail if the
task is starting, running, stopping, or lost. A task that finishes before
``--start`` sees it running is considered successfully started.

``--status`` returns

* 0 if the task is starting, running, or finished with exit status 0,
* 1 if the task was never started or was unlocked, if its lock files
  are inconsistent, or if an error occurred,
* 2 if the task finished with exit status other than 0 (this includes
  tasks stopped with ``--stop``),
* 3 if the task is stopping,
* 4 if the task is lost.

If actions are given, the GUI is opened only if tab options (``--log``,
``--results``, ``--hosts``, ``--tasks``, ``--project``) or ``.log`` /
``.sqlite`` files are also given. It is opened after all sequence
actions succeed. It is not opened after an error or a query action.
The task of the last ``--start``, ``--start-parallel``, ``--log``, or
``--results`` option becomes the active task in the GUI, i.e. the task
the Task menu acts on. Without these options the first task is active.

Tasks started with ``--start`` and ``--start-parallel`` run independently
of ``pyog``. Interrupting ``pyog`` (e.g. pressing Ctrl-C during
``--wait``) does not stop them. In that case ``pyog`` prints
``Interrupted.`` and exits with code 1. Use ``--stop`` to stop a task.

For example, to start task ``corners`` in MPI mode and wait for it to
finish one would type

.. code-block:: none

   pyog miller.pog --start-parallel corners --wait corners

The command returns 0 if the task finished successfully. To open the
results of the task in the GUI after it finished successfully, type

.. code-block:: none

   pyog miller.pog --start-parallel corners --wait corners --results corners

A task is started by a launcher process that runs the task and records
its progress in the task's lock files. If the launcher dies (e.g. it is
killed, the machine crashes, or a container is restarted) while the
task is starting, running, or stopping, the task is lost. On the machine
where it was started this is detected at once. Elsewhere (e.g. on
another machine sharing the project folder) it is detected when the
heartbeat file the launcher updates every 10 seconds is older than 60
seconds. The GUI shows a lost task in the status bar. If the task's
simulation engine is still running, its process id is shown, too.

``--unlock`` (and Unlock in the Task menu) deletes the lock files of a
lost task or a task whose lock files are inconsistent. Terminate the
task's processes first if they are still running. Unlocking a task in
any other state requires ``--force``, which is not available in the
GUI.

To get a short help message you can type

.. code-block:: none
  
   pyog -h
   
or 

.. code-block:: none
  
   pyog --help
   
