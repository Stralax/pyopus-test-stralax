.control
destroy all
delete all

dc vin1 -0.9 0.9 lin 500
plot v(out) vs -v(inn) xl -5m 1m title "DC response" 
+ xlabel "Vin" ylabel "Vout"

set units=degrees
ac dec 10 10 1g 
plot db(-v(out)/v(inn)) title "AC response"
+ xlabel "f [Hz]" ylabel "gain [dB]"
.endc
