# Environment handling
import os
from binascii import a2b_hex, b2a_hex
from platform import system
from subprocess import Popen, PIPE
from cPickle import dumps, loads

environ={}

# Unpack environment from hex stream
def unhexEnv(txt):
	return loads(a2b_hex(txt))
	
prefix="---- Environment ----"
suffix="---- End of environemnt ----"
	
# Dump hex environment to stdout, start with prefix, end with suffix
def dumpEnv():
	print prefix
	print b2a_hex(dumps(os.environ))
	print suffix

# Extract environment from string
def extractEnv(txt):
	# Find prefix and suffix
	start=txt.rfind(prefix)+len(prefix)
	end=txt.rfind(suffix)
	return loads(a2b_hex(txt[start+1:end]))
	
	
# Collect environment (Unix/Windows)
if system()=='Windows':
	# Windows
	# This is easy. Just get the environment. It is always there. 
	# No need to start a login shell. 
	environ.update(os.environ)
else:
	# Unix
	# Get user's login shell. Default to /bin/sh. 
	from pwd import getpwuid
	pwent=pwd.getpwuid(os.getuid())
	home=pwent[5]
	shell=pwent[6]
	if len(shell)==0:
		shell='/bin/sh'
	
	# Run login shell
	p=Popen([shell, '-l'], stdin=PIPE, stdout=PIPE, universal_newlines=True)
	p.stdin.write('python -c "from cirsimlib.misc.env import dumpEnv; dumpEnv()"')
	p.stdin.close()
	out=p.stdout.read()
	p.wait()
	
	# Extract hex dump and update environment
	environ.update(extractEnv(out))
	