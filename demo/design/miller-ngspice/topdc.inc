* Created manually from Spice Opus netlist

* Sheet: /
x1 inp inn net001 vdd vss miller   
vdd1 vdd 0  dc={vdd/2}
r2 out inn r={rfb} 
r1 inn in r={rin} 
vcom1 inp 0  dc=0
vin1 in inp  dc=0 ac=1 pulse={lev1} {lev2} {tstart} {tr} {tf} {pw}
cl1 net001 0 c={cload} 
e1 out 0 net001 0 gain=1 
rl1 net001 0 r={rload} 
vss1 vss 0  dc={-vdd/2}

