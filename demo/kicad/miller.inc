*********
* SPICE OPUS netlister for KiCad
* (c)2017 Arpad Buermen
*
* Netlister: KiCad -> Spice Opus
* Config   : /home/arpadb/pytest/demo/kicad/netlister.json
* Source   : /home/arpadb/pytest/demo/kicad/miller.sch
* XML input: /home/arpadb/pytest/demo/kicad/miller.xml
* Output   : /home/arpadb/pytest/demo/kicad/miller.inc
* XML date : Wed Sep 20 11:40:21 2017
* Tool     : Eeschema 4.0.5+dfsg1-4
*********

.subckt miller inp inn out vdd vss
+ param: ibias=90u

* Sheet: /
m1 (net004 inn net003 vss) nmosmod w=67.29u l=3.97u m=1 
m2 (net002 inp net003 vss) nmosmod w=67.29u l=3.97u m=1 
m6 (net003 net005 vss vss) nmosmod w=79.46u l=1.91u m=1 
m7 (out net005 vss vss) nmosmod w=60.23u l=0.32u m=1 
m5 (net005 net005 vss vss) nmosmod w=20.80u l=0.32u m=1 
m8 (vdd net004 net004 vdd) pmosmod w=90.43u l=3.92u m=1 
m9 (vdd net004 net002 vdd) pmosmod w=90.43u l=3.92u m=1 
m10 (vdd net002 out vdd) pmosmod w=83.01u l=0.20u m=2 
r1 (out net001) r=67.6k 
c1 (net002 net001) c=13.5p 
ibias1 (vdd net005)  dc={ibias}

.ends

