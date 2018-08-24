Evaluation of opamp's performance
=================================

We are going to set up the evaluation of a Miller opamp. For now we are not 
going to use any of the :mod:`pyopus.design` module's facilities. 

.. literalinclude:: ../demo/design/miller/01-evaluator.py
   :language: none

The script first prepares dictionaries with nominal statistical parameter 
values (0), nominal operating parameter values and initial design parameter 
values. The nominal corner named ``nom`` is defined. This corner adds the 
'tm' module to the input netlist for the simulator and specifies the nominal 
values of operating parameters. 

Next, the cooperative multitasking OS is initialized. It uses MPI as the 
backend and starts every task in its own local directory which contains 
the copies of all files from the current directory (mirrorMap argument
to MPI). 

Finally, a PerformaneEvaluator object is created from ``heads``, 
``analyses``, ``measures``, and ``variables`` defined in ``definitions.py`` 
and the ``corners`` variable constructed in this script. The evaluator 
will store the waveforms produced by the simulator in the local temporary 
folder of the machine where the results were computed by a simulator. 
The performance evaluator is then called (``pe()``) and the values of the 
initial design parameters and nominal statistical parameters are passed. 
These parameters are added to the input netlist for the simulator. 

When the evaluation is finished the list of stored waveform files and 
hosts is printed. Next ``pe.collectResultFiles()`` is called. This 
moves the result files from temporary storage on respective hosts to 
the current folder of the host that invoked the evaluator. The list 
of collected files is printed. 

The file holding the environment in which the performance measures without 
an analysis were evaluated is loaded and the environment is printed. 

.. figure:: design-miller-init-nom-gain.png
	:scale: 80%
	
	Gain of the initial Miller amplifier in nominal corner.


Next, the file holding the waveforms prduced by the ``ac`` analysis is 
loaded. The frequency scale and the gain in dB is extracted and plotted. 

The script cleans up all temporary files. Only the collected result files 
(*.pck) remain on disk. 

If the script is run in single CPU mode the following remote result files 
are produced:: 
  
  Result files across hosts
  {(None, ('nom', 'ac')): '/tmp/restemp_calypso_6370_2_CnomAac_ssv1t8be',
   (None, ('nom', 'accom')): '/tmp/restemp_calypso_6370_4_CnomAaccom_8m074mfy',
   (None, ('nom', 'acvdd')): '/tmp/restemp_calypso_6370_6_CnomAacvdd_p6xcmn4x',
   (None, ('nom', 'acvss')): '/tmp/restemp_calypso_6370_3_CnomAacvss_krfc4fxj',
   (None, ('nom', 'dc')): '/tmp/restemp_calypso_6370_2_CnomAdc_n8vka_51',
   (None, ('nom', 'noise')): '/tmp/restemp_calypso_6370_2_CnomAnoise_yqk65tgi',
   (None, ('nom', 'op')): '/tmp/restemp_calypso_6370_2_CnomAop_m4w5zmfv',
   (None, ('nom', 'tran')): '/tmp/restemp_calypso_6370_2_CnomAtran_ujakw14_',
   (None, ('nom', 'translew')): '/tmp/restemp_calypso_6370_5_CnomAtranslew_0t0d6u74',
   (None, ('nom', None)): '/tmp/restemp_calypso_6370_1Cnom_4l03mlni'}
  
  Collected result files
  {('nom', None): 'res_nom.pck',
   ('nom', 'ac'): 'res_nom_ac.pck',
   ('nom', 'accom'): 'res_nom_accom.pck',
   ('nom', 'acvdd'): 'res_nom_acvdd.pck',
   ('nom', 'acvss'): 'res_nom_acvss.pck',
   ('nom', 'dc'): 'res_nom_dc.pck',
   ('nom', 'noise'): 'res_nom_noise.pck',
   ('nom', 'op'): 'res_nom_op.pck',
   ('nom', 'tran'): 'res_nom_tran.pck',
   ('nom', 'translew'): 'res_nom_translew.pck'}
  
The host is ``None`` for all stored result files. If, however, we start the script 
multiple local CPUs with::

  mpirun -n 5 python3 01-evaluator.py
  
we can see that the evaluation runs faster because individual analyses were 
distributed across multiple CPUs. The part of the output that lists the 
remotely stored result files changes to::

  Result files across hosts
  {(MPIHostID('calypso'), ('nom', 'ac')): '/tmp/restemp_calypso_65c2_1_CnomAac_xhh3ropu',
   (MPIHostID('calypso'), ('nom', 'accom')): '/tmp/restemp_calypso_65c4_1_CnomAaccom_utgk23ks',
   (MPIHostID('calypso'), ('nom', 'acvdd')): '/tmp/restemp_calypso_65c3_1_CnomAacvdd_j7r4vd4p',
   (MPIHostID('calypso'), ('nom', 'acvss')): '/tmp/restemp_calypso_65c3_1_CnomAacvss_7wgcjv2e',
   (None, ('nom', None)): '/tmp/restemp_calypso_65c1_1Cnom_2zohpbz8',
   (MPIHostID('calypso'), ('nom', 'dc')): '/tmp/restemp_calypso_65c2_1_CnomAdc_zhrfjulg',
   (MPIHostID('calypso'), ('nom', 'noise')): '/tmp/restemp_calypso_65c2_1_CnomAnoise_b4p6y1u5',
   (MPIHostID('calypso'), ('nom', 'op')): '/tmp/restemp_calypso_65c2_1_CnomAop_v3a179se',
   (MPIHostID('calypso'), ('nom', 'tran')): '/tmp/restemp_calypso_65c2_1_CnomAtran_7zynujcs',
   (MPIHostID('calypso'), ('nom', 'translew')): '/tmp/restemp_calypso_65c5_1_CnomAtranslew_fh19g7hp'}
  
We can see that only the ('nom', None) corner-analysis pair is stored locally 
because the corresponding performance measures were evaluated on the local machine 
(the one that invoked the evaluator). 

