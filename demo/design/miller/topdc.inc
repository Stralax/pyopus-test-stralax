*********
* SPICE OPUS netlister for KiCad
* (c)2017 EDA Lab FE Uni-Lj
*
* Netlister : KiCad -> Spice Opus
* Config    : /home/arpadb/pytest/demo/design/miller/netlister.json
* Source    : /home/arpadb/pytest/demo/design/miller/topdc.sch
* XML input : /home/arpadb/pytest/demo/design/miller/topdc.xml
* Output    : /home/arpadb/pytest/demo/design/miller/topdc.inc
* Date      : Wed 31 Jul 2019 02:10:08 PM CEST
* Tool      : Eeschema 5.0.2+dfsg1-1
* Sheet 1   : / -- topdc.sch
*********


* Sheet: /
x1 (inp inn net001 vdd vss) miller   
vdd1 (vdd 0)  dc={vdd/2}
r2 (out inn) r={rfb} 
r1 (inn in) r={rin} 
vcom1 (inp 0)  dc=0
vin1 (in inp)  dc=0 ac=1 pulse=({lev1} {lev2} {tstart} {tr} {tf} {pw})
cl1 (net001 0) c={cload} 
e1 (out 0 net001 0) gain=1 
rl1 (net001 0) r={rload} 
vss1 (vss 0)  dc={-vdd/2}

