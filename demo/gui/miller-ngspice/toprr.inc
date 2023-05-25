* Created manually from Spice Opus netlist

* Sheet: /
x1 inp inn net001 vdd vss miller   
vdd1 vdd 0  dc={vdd/2} ac={acvdd}
r2 out inn r={rfb} 
vcom1 com 0  dc=0 ac={accom}
vdif1 inp com  dc=0 ac=0
cl1 net001 0 c={cload} 
e1 out 0 net001 0 gain=1 
rl1 net001 0 r={rload} 
vss1 vss 0  dc={-vdd/2} ac={acvss}
cin1 inn com c={cin} 

