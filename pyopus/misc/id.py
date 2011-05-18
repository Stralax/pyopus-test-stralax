from os import getpid
from socket import gethostname

__all__ = [ 'locationID', 'revision' ] 

revision_str="$Rev$"

revision=int(revision_str.split(' ')[1])

# Unique location fingerprint for debug output
# Get host ID (IP and hostname), works only for IPv4
# (myName, myAliases, myIPs)=gethostbyname_ex(gethostname())
myName=gethostname()
# Fingerprint: hostname_pid
locationID=("%s_%x" % (myName, getpid()))
