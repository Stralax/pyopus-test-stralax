*********
* SPICE OPUS netlister for KiCad
* (c)2017 Arpad Buermen
*********
* Configuration: netlister.json
* Input : /home/arpadb/pytest/demo/kicad/miller.xml
* Output: /home/arpadb/pytest/demo/kicad/miller.inc
* Date  : Sat 16 Sep 2017 08:14:12 AM CEST
* Tool  : Eeschema 4.0.5+dfsg1-4
* Source: /home/arpadb/pytest/demo/kicad/miller.sch
*********

.subckt miller inp inn out vdd vss
+ param: ibias=90u

* Sheet: /
M1 (net001 inn net003 vss) nmosmod w=67.29u l=3.97u m=1 
M2 (net005 inp net003 vss) nmosmod w=67.29u l=3.97u m=1 
M6 (net003 net004 vss vss) nmosmod w=79.46u l=1.91u m=1 
M7 (out net004 vss vss) nmosmod w=60.23u l=0.32u m=1 
M5 (net004 net004 vss vss) nmosmod w=20.80u l=0.32u m=1 
M8 (vdd net001 net001 vdd) pmosmod w=90.43u l=3.92u m=1 
M9 (vdd net001 net005 vdd) pmosmod w=90.43u l=3.92u m=1 
M10 (vdd net005 out vdd) pmosmod w=83.01u l=0.20u m=2 
R1 (out net002) r=67.6k 
C1 (net005 net002) c=13.5p 
Ibias1 (vdd net004)  dc={ibias}

.ends

