* Simple opamp, 0.18u, 1.8V

.include so-mosmm.inc

* inp inn out vdd vss bias slp slpx
.subckt amp 3 4 5 1 2 7 11 12
xmp1 9 10 1 1  submodp w={load_w} l={load_l} m=2  u0mm={mp1u0} vtmm={mp1vtn}
xmp2 10 10 1 1 submodp w={load_w} l={load_l} m=2  u0mm={mp2u0} vtmm={mp2vtn}
xmp1s 9 12 1 1 submodp w=1u l=0.5u
xmp3 5 9 1 1   submodp w={out_w}   l={out_l}   m=16 vtmm={mp3vtn} u0mm={mp3u0}    
xmn2 9 3 8 2   submodn w={dif_w}   l={dif_l}        vtmm={mn2vtn} u0mm={mn2u0}
xmn3 10 4 8 2  submodn w={dif_w}   l={dif_l}        vtmm={mn3vtn} u0mm={mn3u0}
xmn1s 7 11 2 2 submodn w=1u l=0.5u
xmn1b 7 7 2 2  submodn w={mirr_w}  l={mirr_l}  m=2  vtmm={mn1bvtn} u0mm={mn1bu0} 
xmn1 8 7 2 2   submodn w={mirr_w}  l={mirr_l}  m=2  vtmm={mn1vtn} u0mm={mn1u0}
xmn4 5 7 2 2   submodn w={mirr_w}  l={mirr_l}  m=16 vtmm={mn4vtn} u0mm={mn4u0}
cout 5a 9 c={c_out}
rout 5 5a r={r_out}
.ends


* inp inn out vdd vss bias slp slpx
.subckt ampref 3 4 5 1 2 7 11 12
xmp1 9 10 1 1  submodp w={load_w} l={load_l} m=2
xmp2 10 10 1 1 submodp w={load_w} l={load_l} m=2
xmp1s 9 12 1 1 submodp w=1u        l=0.5u
xmp3 5 9 1 1   submodp w={out_w}   l={out_l}   m=16
xmn2 9 3 8 2   submodn w={dif_w}   l={dif_l} 
xmn3 10 4 8 2  submodn w={dif_w}   l={dif_l} 
xmn1s 7 11 2 2 submodn w=1u        l=0.5u
xmn1b 7 7 2 2  submodn w={mirr_w}  l={mirr_l}  m=2
xmn1 8 7 2 2   submodn w={mirr_w}  l={mirr_l}  m=2
xmn4 5 7 2 2   submodn w={mirr_w}  l={mirr_l}  m=16
cout 5a 9 c={c_out}
rout 5 5a r={r_out}
.ends
