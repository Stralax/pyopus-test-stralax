from cirsimlib.parallel.pvm import PVM
import sys

if __name__=='__main__':
	# Get task
	if len(sys.argv)>1:
		task=sys.argv[1]
	else:
		# Default
		task='info'
	
	def hexOrNone(n):
		if n is None:
			str="None"
		else:
			str="%x" % n
		return str
	
	pvm=PVM(debug=0)
	
	# Is PVM alive?
	if pvm.alive():
		# Yes, get details
		pvm.update()
		
		if task=='info':
			# Print info
			print "PVM OK"
			print "ID=%s  parent ID=%s  host ID=%s" % ( pvm.ID2str(pvm.ID), pvm.ID2str(pvm.parentID), pvm.HID2str(pvm.hostID) )
		
			# Print hosts and processes
			pvm.printConfig(hideSelf=True)
			
		elif task=='reset':
			# Reset PVM
			pvm.killAll()
	else:
		print "Something is wrong with pvm."
	
	del pvm
