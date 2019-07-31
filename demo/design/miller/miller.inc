*********
* SPICE OPUS netlister for KiCad
* (c)2017 EDA Lab FE Uni-Lj
*
* Netlister : KiCad -> Spice Opus
* Config    : /mnt/data/Data/pytest/demo/design/miller/netlister.json
* Source    : /mnt/data/Data/pytest/demo/design/miller/miller.sch
* XML input : /mnt/data/Data/pytest/demo/design/miller/miller.xml
* Output    : /mnt/data/Data/pytest/demo/design/miller/miller.inc
* Date      : Wed 31 Jul 2019 10:15:11 AM CEST
* Tool      : Eeschema 5.0.2+dfsg1-1
* Sheet 1   : / -- miller.sch
*********

.include mosmm.inc

.subckt miller inp inn out vdd vss

* Sheet: /
xmn4 (net003 net002 vss vss) submodn param: w={mirr_wd} l={mirr_ld} m=1 vtmm={mn4vt} u0mm={mn4u0} 
xmn3 (net002 net002 vss vss) submodn param: w={mirr_w} l={mirr_l} m=1 vtmm={mn3vt} u0mm={mn3u0} 
xmn5 (out net002 vss vss) submodn param: w={mirr_wo} l={mirr_l} m=1 vtmm={mn5vt} u0mm={mn5u0} 
xmp1 (net005 net005 vdd vdd) submodp param: w={load_w} l={load_l} m=1 vtmm={mp1vt} u0mm={mp1u0} 
xmp2 (net004 net005 vdd vdd) submodp param: w={load_w} l={load_l} m=1 vtmm={mp2vt} u0mm={mp2u0} 
xmp3 (out net004 vdd vdd) submodp param: w={out_w} l={out_l} m=2 vtmm={mp3vt} u0mm={mp3u0} 
i1 (vdd net002)  dc={ibias}
r1 (out net001) r={r_out} 
c1 (net001 net004) c={c_out} 
xmn1 (net005 inn net003 vss) submodn param: w={diff_w} l={diff_l} m=1 vtmm={mn1vt} u0mm={mn1u0} 
xmn2 (net004 inp net003 vss) submodn param: w={diff_w} l={diff_l} m=1 vtmm={mn2vt} u0mm={mn2u0} 

.ends

