*********
* SPICE OPUS netlister for KiCad
* (c)2017 Arpad Buermen
*
* Netlister: KiCad -> Spice Opus
* Config   : Z:/pytest/demo/kicad\netlister.json
* Source   : Z:/pytest/demo/kicad/miller.sch
* XML input: Z:/pytest/demo/kicad/miller.xml
* Output   : Z:/pytest/demo/kicad\miller.inc
* XML date : 9/20/2017 11:34:50 AM
* Tool     : Eeschema 4.0.7
*********

.subckt miller inp inn out vdd vss
+ param: ibias=90u

* Sheet: /
m1 (net003 inn net002 vss) nmosmod w=67.29u l=3.97u m=1 
m2 (net005 inp net002 vss) nmosmod w=67.29u l=3.97u m=1 
m6 (net002 net001 vss vss) nmosmod w=79.46u l=1.91u m=1 
m7 (out net001 vss vss) nmosmod w=60.23u l=0.32u m=1 
m5 (net001 net001 vss vss) nmosmod w=20.80u l=0.32u m=1 
m8 (vdd net003 net003 vdd) pmosmod w=90.43u l=3.92u m=1 
m9 (vdd net003 net005 vdd) pmosmod w=90.43u l=3.92u m=1 
m10 (vdd net005 out vdd) pmosmod w=83.01u l=0.20u m=2 
r1 (out net004) r=67.6k 
c1 (net005 net004) c=13.5p 
ibias1 (vdd net001)  dc={ibias}

.ends

