EESchema Schematic File Version 2
LIBS:power
LIBS:device
LIBS:transistors
LIBS:conn
LIBS:linear
LIBS:regul
LIBS:74xx
LIBS:cmos4000
LIBS:adc-dac
LIBS:memory
LIBS:xilinx
LIBS:microcontrollers
LIBS:dsp
LIBS:microchip
LIBS:analog_switches
LIBS:motorola
LIBS:texas
LIBS:intel
LIBS:audio
LIBS:interface
LIBS:digital-audio
LIBS:philips
LIBS:display
LIBS:cypress
LIBS:siliconi
LIBS:opto
LIBS:atmel
LIBS:contrib
LIBS:valves
LIBS:pyopus
LIBS:tb-cache
EELAYER 25 0
EELAYER END
$Descr A4 11693 8268
encoding utf-8
Sheet 1 1
Title ""
Date ""
Rev ""
Comp ""
Comment1 ""
Comment2 ""
Comment3 ""
Comment4 ""
$EndDescr
$Comp
L INCLUDE A2
U 1 1 59BA74DD
P 3200 3050
F 0 "A2" H 2800 3100 60  0000 L CNN
F 1 "INCLUDE" H 3200 2950 60  0000 C CNN
F 2 "" H 3200 3050 60  0001 C CNN
F 3 "" H 3200 3050 60  0001 C CNN
F 4 "miller.inc" H 2800 2800 60  0000 L CNN "Filename"
F 5 "top" H 3600 3100 60  0000 R CNN "Position"
	1    3200 3050
	1    0    0    -1  
$EndComp
$Comp
L OPAMP X1
U 1 1 59BA790D
P 5500 3600
F 0 "X1" H 5500 3800 50  0000 C CNN
F 1 "miller" H 5575 3400 50  0000 C CNN
F 2 "" H 5400 3300 50  0000 L CNN
F 3 "" H 5500 3800 50  0000 C CNN
F 4 "ibias" H 5500 3600 60  0001 C CNN "Parameters"
F 5 "100u" H 5500 3600 60  0001 C CNN "ibias"
	1    5500 3600
	1    0    0    1   
$EndComp
$Comp
L VSRC Vdd1
U 1 1 59BA7B22
P 5350 4150
F 0 "Vdd1" V 5200 4150 50  0000 C CNN
F 1 "VSRC" V 5100 4150 50  0001 C CNN
F 2 "" V 5080 3400 50  0000 C CNN
F 3 "" V 5150 3400 50  0000 C CNN
F 4 "dc=0.9" V 5500 4150 60  0000 C CNN "Specification"
	1    5350 4150
	1    0    0    -1  
$EndComp
$Comp
L VSRC Vss1
U 1 1 59BA7B53
P 4550 2750
F 0 "Vss1" V 4400 2750 50  0000 C CNN
F 1 "VSRC" V 4300 2750 50  0001 C CNN
F 2 "" V 4280 2000 50  0000 C CNN
F 3 "" V 4350 2000 50  0000 C CNN
F 4 "dc=-0.9" V 4700 2750 60  0000 C CNN "Specification"
	1    4550 2750
	1    0    0    -1  
$EndComp
$Comp
L GND #PWR01
U 1 1 59BA7C2D
P 4550 3000
F 0 "#PWR01" H 4550 2750 50  0001 C CNN
F 1 "GND" H 4550 2850 50  0000 C CNN
F 2 "" H 4550 3000 50  0000 C CNN
F 3 "" H 4550 3000 50  0000 C CNN
	1    4550 3000
	1    0    0    -1  
$EndComp
$Comp
L GND #PWR02
U 1 1 59BA7C4B
P 5350 4400
F 0 "#PWR02" H 5350 4150 50  0001 C CNN
F 1 "GND" H 5350 4250 50  0000 C CNN
F 2 "" H 5350 4400 50  0000 C CNN
F 3 "" H 5350 4400 50  0000 C CNN
	1    5350 4400
	1    0    0    -1  
$EndComp
Wire Wire Line
	4550 2600 4550 2500
Wire Wire Line
	5350 2500 5350 3300
Wire Wire Line
	4550 3000 4550 2900
Wire Wire Line
	5350 4000 5350 3900
Wire Wire Line
	5350 4400 5350 4300
$Comp
L RES R2
U 1 1 59BA7D12
P 5600 3150
F 0 "R2" V 5500 3150 50  0000 C CNN
F 1 "RES" V 5400 3150 50  0001 C CNN
F 2 "" V 5530 3150 50  0000 C CNN
F 3 "" V 5680 3150 50  0000 C CNN
F 4 "500k" V 5700 3150 60  0000 C CNN "r"
	1    5600 3150
	0    1    1    0   
$EndComp
$Comp
L RES R1
U 1 1 59BA7E19
P 4750 3450
F 0 "R1" V 4650 3450 50  0000 C CNN
F 1 "RES" V 4550 3450 50  0001 C CNN
F 2 "" V 4680 3450 50  0000 C CNN
F 3 "" V 4830 3450 50  0000 C CNN
F 4 "50k" V 4850 3450 60  0000 C CNN "r"
	1    4750 3450
	0    1    1    0   
$EndComp
Wire Wire Line
	4550 2500 5350 2500
Wire Wire Line
	4900 3150 5450 3150
Wire Wire Line
	4900 3450 5100 3450
Wire Wire Line
	5000 3450 5000 3150
Connection ~ 5000 3450
Wire Wire Line
	5750 3150 6100 3150
Wire Wire Line
	6100 3150 6100 3600
Wire Wire Line
	5900 3600 6350 3600
$Comp
L VSRC Vin1
U 1 1 59BA7F63
P 4250 3700
F 0 "Vin1" V 4100 3700 50  0000 C CNN
F 1 "VSRC" V 4000 3700 50  0001 C CNN
F 2 "" V 3980 2950 50  0000 C CNN
F 3 "" V 4050 2950 50  0000 C CNN
F 4 "dc=0 ac=1" V 4400 3600 60  0000 C CNN "Specification"
	1    4250 3700
	1    0    0    -1  
$EndComp
Wire Wire Line
	4050 3450 4600 3450
Wire Wire Line
	4250 3450 4250 3550
$Comp
L GND #PWR03
U 1 1 59BA8008
P 4250 3950
F 0 "#PWR03" H 4250 3700 50  0001 C CNN
F 1 "GND" H 4250 3800 50  0000 C CNN
F 2 "" H 4250 3950 50  0000 C CNN
F 3 "" H 4250 3950 50  0000 C CNN
	1    4250 3950
	1    0    0    -1  
$EndComp
Wire Wire Line
	4250 3850 4250 3950
$Comp
L GND #PWR04
U 1 1 59BA80A4
P 5000 3850
F 0 "#PWR04" H 5000 3600 50  0001 C CNN
F 1 "GND" H 5000 3700 50  0000 C CNN
F 2 "" H 5000 3850 50  0000 C CNN
F 3 "" H 5000 3850 50  0000 C CNN
	1    5000 3850
	1    0    0    -1  
$EndComp
Wire Wire Line
	5000 3750 5000 3850
Text GLabel 6350 3600 2    60   Output ~ 0
out
Text GLabel 4050 3450 0    60   Input ~ 0
in
Connection ~ 4250 3450
Connection ~ 6100 3600
Text GLabel 4900 3150 0    60   Input ~ 0
inn
Connection ~ 5000 3150
Wire Wire Line
	5000 3750 5100 3750
$Comp
L LIB A1
U 1 1 59BA8900
P 3200 2500
F 0 "A1" H 2800 2550 60  0000 L CNN
F 1 "LIB" H 3200 2400 60  0000 C CNN
F 2 "" H 3200 2500 60  0001 C CNN
F 3 "" H 3200 2500 60  0001 C CNN
F 4 "cmos180n.lib" H 2800 2250 60  0000 L CNN "Filename"
F 5 "tm" H 2800 2150 60  0000 L CNN "Section"
F 6 "top" H 3600 2550 60  0000 R CNN "Position"
	1    3200 2500
	1    0    0    -1  
$EndComp
Text Notes 6800 4150 0    80   ~ 0
Text1 position=bottom\n.control\ndestroy all\ndelete all\n\ndc vin1 -0.9 0.9 lin 500\nplot v(out) vs -v(inn) xl -5m 1m title "DC response"\n+xlabel "Vin" ylabel "Vout"\n\nset units=degrees\nac dec 10 10 1g\nplot db(-v(out)/v(inn)) title "AC response"\n+ xlabel "f [Hz]" ylabel "gain [dB]"\n.endc
$Comp
L OUTPUT_FILE A3
U 1 1 59C20933
P 3200 2000
F 0 "A3" H 2800 2050 60  0000 L CNN
F 1 "OUTPUT_FILE" H 3200 1900 60  0000 C CNN
F 2 "" H 3200 2000 60  0001 C CNN
F 3 "" H 3200 2000 60  0001 C CNN
F 4 "tb.cir" H 2800 1750 60  0000 L CNN "Name"
	1    3200 2000
	1    0    0    -1  
$EndComp
$EndSCHEMATC
