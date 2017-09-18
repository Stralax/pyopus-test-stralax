*********
* SPICE OPUS netlister for KiCad
* (c)2017 Arpad Buermen
*********
* Configuration: netlister.json
* Input : /mnt/data/Data/pytest/demo/kicad/miller.xml
* Output: /mnt/data/Data/pytest/demo/kicad/miller.inc
* Date  : Mon 18 Sep 2017 02:41:41 PM CEST
* Tool  : Eeschema 4.0.5+dfsg1-4
* Source: /mnt/data/Data/pytest/demo/kicad/miller.sch
*********

.subckt miller inp inn out vdd vss
+ param: ibias=90u

* Sheet: /
m1 (net002 inn net001 vss) nmosmod w=67.29u l=3.97u m=1 
m2 (net004 inp net001 vss) nmosmod w=67.29u l=3.97u m=1 
m6 (net001 net005 vss vss) nmosmod w=79.46u l=1.91u m=1 
m7 (out net005 vss vss) nmosmod w=60.23u l=0.32u m=1 
m5 (net005 net005 vss vss) nmosmod w=20.80u l=0.32u m=1 
m8 (vdd net002 net002 vdd) pmosmod w=90.43u l=3.92u m=1 
m9 (vdd net002 net004 vdd) pmosmod w=90.43u l=3.92u m=1 
m10 (vdd net004 out vdd) pmosmod w=83.01u l=0.20u m=2 
r1 (out net003) r=67.6k 
c1 (net004 net003) c=13.5p 
ibias1 (vdd net005)  dc={ibias}

.ends

