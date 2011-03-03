from os import getpid
from socket import gethostname

__all__ = [ 'locationID' ] 

revision="$Rev$"

# Unique location fingerprint for debug output
# Get host ID (IP and hostname), works only for IPv4
# (myName, myAliases, myIPs)=gethostbyname_ex(gethostname())
myName=gethostname()
# Fingerprint: hostname_pid
locationID=("%s_%x" % (myName, getpid()))
