*********
* SPICE OPUS netlister for KiCad
* (c)2017 Arpad Buermen
*
* Netlister : KiCad -> Spice Opus
* Config    : /mnt/data/Data/pytest/demo/kicad/04-subcktmodel/netlister.json
* Source    : /mnt/data/Data/pytest/demo/kicad/04-subcktmodel/miller.sch
* XML input : /mnt/data/Data/pytest/demo/kicad/04-subcktmodel/miller.xml
* Output    : /mnt/data/Data/pytest/demo/kicad/04-subcktmodel/miller.inc
* Date      : Fri 20 Oct 2017 10:11:40 AM CEST
* Tool      : Eeschema 4.0.5+dfsg1-4
* Sheet 1   : / -- miller.sch
*********

.subckt miller inp inn out vdd vss

* Sheet: /
xm2 (net002 net003 vss vss) nmosmod param: w=79.46u l=1.91u m=1 
xm1 (net003 net003 vss vss) nmosmod param: w=20.80u l=0.32u m=1 
xm3 (out net003 vss vss) nmosmod param: w=60.23u l=0.32u m=1 
xm6 (net005 net005 vdd vdd) pmosmod param: w=90.43u l=3.92u m=1 
xm7 (net001 net005 vdd vdd) pmosmod param: w=90.43u l=3.92u m=1 
xm8 (out net001 vdd vdd) pmosmod param: w=83.01u l=0.20u m=2 
i1 (vdd net003)  dc=100u
r1 (out net004) r=67.6k 
c1 (net004 net001) c=13.5p 
xm4 (net005 inn net002 vss) nmosmod param: w=67.29u l=3.97u m=1 
xm5 (net001 inp net002 vss) nmosmod param: w=67.29u l=3.97u m=1 

.ends

