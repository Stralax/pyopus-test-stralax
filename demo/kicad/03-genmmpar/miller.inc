*********
* SPICE OPUS netlister for KiCad
* (c)2017 Arpad Buermen
*
* Netlister : KiCad -> Spice Opus
* Config    : /home/arpadb/pytest/demo/kicad/03-genmmpar/netlister.json
* Source    : /home/arpadb/pytest/demo/kicad/03-genmmpar/miller.sch
* XML input : /home/arpadb/pytest/demo/kicad/03-genmmpar/miller.xml
* Output    : /home/arpadb/pytest/demo/kicad/03-genmmpar/miller.inc
* Date      : Fri 13 Oct 2017 08:32:13 PM CEST
* Tool      : Eeschema 4.0.5+dfsg1-4
* Sheet 1   : / -- miller.sch
*********

.subckt miller inp inn out vdd vss

* Sheet: /
xm2 (net003 net002 vss vss) nmosmod w=79.46u l=1.91u m=1 vtmm={M2vt} u0mm={M2u0} 
xm1 (net002 net002 vss vss) nmosmod w=20.80u l=0.32u m=1 vtmm={M1vt} u0mm={M1u0} 
xm3 (out net002 vss vss) nmosmod w=60.23u l=0.32u m=1 vtmm={M3vt} u0mm={M3u0} 
xm6 (net004 net004 vdd vdd) pmosmod w=90.43u l=3.92u m=1 vtmm={M6vt} u0mm={M6u0} 
xm7 (net001 net004 vdd vdd) pmosmod w=90.43u l=3.92u m=1 vtmm={M7vt} u0mm={M7u0} 
xm8 (out net001 vdd vdd) pmosmod w=83.01u l=0.20u m=2 vtmm={M8vt} u0mm={M8u0} 
i1 (vdd net002)  dc=100u
r1 (out net005) r=67.6k 
c1 (net005 net001) c=13.5p 
xm4 (net004 inn net003 vss) nmosmod w=67.29u l=3.97u m=1 vtmm={M4vt} u0mm={M4u0} 
xm5 (net001 inp net003 vss) nmosmod w=67.29u l=3.97u m=1 vtmm={M5vt} u0mm={M5u0} 

.ends

