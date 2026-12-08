"""
**Username retrieval module**

This module portably retrieves the username of the user that is running
the process.

The username is taken from the ``LOGNAME``, ``USER``, ``LNAME``, or
``USERNAME`` environmental variable, or from the password database. If
none of these is available (e.g. a uid without a passwd entry under
``docker exec``) ``uid<number>`` is used.

The username is stored in the *username* variable when this module is
imported.
"""

import os, getpass

__all__ = [ 'username' ]

username=None
"""
Username (string).
"""

try:
	username=getpass.getuser()
except Exception:
	# getuser() raises OSError (KeyError before Python 3.13) when the
	# environment has no username and the uid has no passwd entry.
	if hasattr(os, 'getuid'):
		username="uid"+str(os.getuid())
	else:
		username="unknown"
