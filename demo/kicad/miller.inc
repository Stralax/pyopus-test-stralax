*********
* SPICE OPUS netlister for KiCad
* (c)2017 Arpad Buermen
*********
* Default netlister configuration used
* Input : /mnt/data/Data/pytest/demo/kicad/miller.xml
* Output: /mnt/data/Data/pytest/demo/kicad/miller.inc
* Date  : Fri 15 Sep 2017 03:20:51 PM CEST
* Tool  : Eeschema 4.0.5+dfsg1-4
* Source: /mnt/data/Data/pytest/demo/kicad/miller.sch
*********

.subckt miller inp inn out vdd vss
+ param: ibias=90u

* Sheet: /
M1 (net001 inn net005 vss) nmosmod w=67.29u l=3.97u m=1 
M2 (net004 inp net005 vss) nmosmod w=67.29u l=3.97u m=1 
M6 (net005 net002 vss vss) nmosmod w=79.46u l=1.91u m=1 
M7 (out net002 vss vss) nmosmod w=60.23u l=0.32u m=1 
M5 (net002 net002 vss vss) nmosmod w=20.80u l=0.32u m=1 
M8 (vdd net001 net001 vdd) pmosmod w=90.43u l=3.92u m=1 
M9 (vdd net001 net004 vdd) pmosmod w=90.43u l=3.92u m=1 
M10 (vdd net004 out vdd) pmosmod w=83.01u l=0.20u m=2 
R1 (out net003) r=67.6k 
C1 (net004 net003) c=13.5p 
Ibias1 (vdd net002)  dc={ibias}

.ends

