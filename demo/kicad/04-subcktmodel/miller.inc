*********
* SPICE OPUS netlister for KiCad
* (c)2017 Arpad Buermen
*
* Netlister : KiCad -> Spice Opus
* Config    : /home/arpadb/pytest/demo/kicad/02-customize/netlister.json
* Source    : /home/arpadb/pytest/demo/kicad/02-customize/miller.sch
* XML input : /home/arpadb/pytest/demo/kicad/02-customize/miller.xml
* Output    : /home/arpadb/pytest/demo/kicad/02-customize/miller.inc
* Date      : Fri 13 Oct 2017 08:24:08 PM CEST
* Tool      : Eeschema 4.0.5+dfsg1-4
* Sheet 1   : / -- miller.sch
*********

.subckt miller inp inn out vdd vss

* Sheet: /
xm2 (net001 net002 vss vss) nmosmod w=79.46u l=1.91u m=1 
xm1 (net002 net002 vss vss) nmosmod w=20.80u l=0.32u m=1 
xm3 (out net002 vss vss) nmosmod w=60.23u l=0.32u m=1 
xm6 (net004 net004 vdd vdd) pmosmod w=90.43u l=3.92u m=1 
xm7 (net003 net004 vdd vdd) pmosmod w=90.43u l=3.92u m=1 
xm8 (out net003 vdd vdd) pmosmod w=83.01u l=0.20u m=2 
i1 (vdd net002)  dc=100u
r1 (out net005) r=67.6k 
c1 (net005 net003) c=13.5p 
xm4 (net004 inn net001 vss) nmosmod w=67.29u l=3.97u m=1 
xm5 (net003 inp net001 vss) nmosmod w=67.29u l=3.97u m=1 

.ends

