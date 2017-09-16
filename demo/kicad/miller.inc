*********
* SPICE OPUS netlister for KiCad
* (c)2017 Arpad Buermen
*********
* Configuration: netlister.json
* Input : /home/arpadb/pytest/demo/kicad/miller.xml
* Output: /home/arpadb/pytest/demo/kicad/miller.inc
* Date  : Sat 16 Sep 2017 09:21:11 AM CEST
* Tool  : Eeschema 4.0.5+dfsg1-4
* Source: /home/arpadb/pytest/demo/kicad/tb.sch
*********

.lib 'cmos180n.lib' tm
.include miller.inc


* Sheet: /
X1 (0 inn out net001 net002) miller param: ibias=100u 
Vdd1 (net001 0)  dc=0.9
Vss1 (net002 0)  dc=-0.9
R2 (out inn) r=500k 
R1 (inn in) r=50k 
Vin1 (in 0)  dc=0 ac=1

.include control.inc

.end
