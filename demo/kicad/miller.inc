*********
* SPICE OPUS netlister for KiCad
* (c)2017 Arpad Buermen
*********
* Config: netlister.json
* Input : /home/arpadb/pytest/demo/kicad/miller.xml
* Output: /home/arpadb/pytest/demo/kicad/miller.inc
* Source: /home/arpadb/pytest/demo/kicad/miller.sch
* Date  : Tue 19 Sep 2017 01:06:15 PM CEST
* Tool  : Eeschema 4.0.5+dfsg1-4
*********

.subckt miller inp inn out vdd vss
+ param: ibias=90u

* Sheet: /
m1 (net004 inn net002 vss) nmosmod w=67.29u l=3.97u m=1 
m2 (net003 inp net002 vss) nmosmod w=67.29u l=3.97u m=1 
m6 (net002 net005 vss vss) nmosmod w=79.46u l=1.91u m=1 
m7 (out net005 vss vss) nmosmod w=60.23u l=0.32u m=1 
m5 (net005 net005 vss vss) nmosmod w=20.80u l=0.32u m=1 
m8 (vdd net004 net004 vdd) pmosmod w=90.43u l=3.92u m=1 
m9 (vdd net004 net003 vdd) pmosmod w=90.43u l=3.92u m=1 
m10 (vdd net003 out vdd) pmosmod w=83.01u l=0.20u m=2 
r1 (out net001) r=67.6k 
c1 (net003 net001) c=13.5p 
ibias1 (vdd net005)  dc={ibias}

.ends

