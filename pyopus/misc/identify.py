"""
**A unique identifier generator module** 

Also provides the PyOPUS revision number. 

This module is imported automatically when PyOPUS is imported.  
"""

from os import getpid
from socket import gethostname

__all__ = [ 'locationID', 'revision' ] 

revision_str="$Rev$" 
"""
Temporary storage for revision number where Subversion writes the 
revision number.
"""

revision=int(revision_str.split(' ')[1])
"PyOPUS revision number."

# Unique location fingerprint for debug output
# Get host ID (IP and hostname), works only for IPv4
# (myName, myAliases, myIPs)=gethostbyname_ex(gethostname())
myName=gethostname()

# Task id
pid=getpid()

# Microthread id - set by parallel.cooperative module
tid=0

# Fingerprint: hostname_pid_microthread
def locationID():
	"""
	Generates a unique identifier for every microthread. 
	
	The identifier has the form ``hostname_processID_microthread_ID``. 
	"""
	return "%s_%x_%x" % (myName, pid, tid)
