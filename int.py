from cirsimlib.simulator.spiceopus import SpiceOpusInteractiveSimulator

def main():
	sim=SpiceOpusInteractiveSimulator(debug=0)

	print "Starting"
	print sim.startSimulator()

	print sim.sendScript('echo HELLO\n')

	print "Stopping"
	print sim.stopSimulator()

	
if __name__=='__main__':
	main()
	