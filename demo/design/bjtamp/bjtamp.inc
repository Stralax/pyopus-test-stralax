*********
* SPICE OPUS netlister for KiCad
* (c)2017 EDA Lab FE Uni-Lj
*
* Netlister : KiCad -> Spice Opus
* Config    : default used
* Source    : /home/arpadb/pytest/demo/design/bjtamp/bjtamp.sch
* XML input : /home/arpadb/pytest/demo/design/bjtamp/bjtamp.xml
* Output    : /home/arpadb/pytest/demo/design/bjtamp/bjtamp.inc
* Date      : Wed 31 Jul 2019 02:07:54 PM CEST
* Tool      : Eeschema 5.0.2+dfsg1-1
* Sheet 1   : / -- bjtamp.sch
*********

.include 2n3510.inc


* Sheet: /
q1 (out net002 0) 2n3510  
r1 (net001 out) r={r1} 
r2 (out net002) r={r2} 
i1 (net002 0)  dc=0
vcc1 (net001 0)  dc={vcc}

