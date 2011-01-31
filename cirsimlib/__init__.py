from os import getpid
from socket import gethostname, gethostbyname, gethostbyname_ex

# Unique location fingerprint for debug output
# Get host ID (IP and hostname), works only for IPv4
(myName, myAliases, myIPs)=gethostbyname_ex(gethostname())
# Fingerprint: hostname_pid
locationID=("%s_%x" % (myName, getpid()))

print("Circuit simulation and design library @%s, (c)2008 Arpad Buermen" % locationID)

from optimizer.base import OptReporter
from optimizer.methods import *
from performance import *

