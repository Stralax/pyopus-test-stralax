from os import getpid
from socket import gethostname, gethostbyname, gethostbyname_ex

__all__ = [ 'locationID' ] 

# Unique location fingerprint for debug output
# Get host ID (IP and hostname), works only for IPv4
(myName, myAliases, myIPs)=gethostbyname_ex(gethostname())
# Fingerprint: hostname_pid
locationID=("%s_%x" % (myName, getpid()))
