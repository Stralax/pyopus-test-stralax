*********
* SPICE OPUS netlister for KiCad
* (c)2017 Arpad Buermen
*
* Netlister : KiCad -> Spice Opus
* Config    : default used
* Source    : /home/arpadb/pytest/demo/kicad/01-schem/miller.sch
* XML input : /home/arpadb/pytest/demo/kicad/01-schem/miller.xml
* Output    : /home/arpadb/pytest/demo/kicad/01-schem/miller.inc
* Date      : Fri 13 Oct 2017 08:01:28 PM CEST
* Tool      : Eeschema 4.0.5+dfsg1-4
* Sheet 1   : / -- miller.sch
*********

.subckt miller inp inn out vdd vss

* Sheet: /
m2 (net004 net001 vss vss) nmosmod w=79.46u l=1.91u m=1 
m1 (net001 net001 vss vss) nmosmod w=20.80u l=0.32u m=1 
m3 (out net001 vss vss) nmosmod w=60.23u l=0.32u m=1 
m6 (net002 net002 vdd vdd) pmosmod w=90.43u l=3.92u m=1 
m7 (net005 net002 vdd vdd) pmosmod w=90.43u l=3.92u m=1 
m8 (out net005 vdd vdd) pmosmod w=83.01u l=0.20u m=2 
i1 (vdd net001)  dc=100u
r1 (out net003) r=67.6k 
c1 (net003 net005) c=13.5p 
m4 (net002 inn net004 vss) nmosmod w=67.29u l=3.97u m=1 
m5 (net005 inp net004 vss) nmosmod w=67.29u l=3.97u m=1 

.ends

