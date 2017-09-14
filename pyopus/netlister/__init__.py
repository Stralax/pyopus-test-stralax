# -*- coding: UTF-8 -*-
"""
Netlister modules for CAD tools. 
"""

__all__ = [ 'PyNetlisterError' ]

class PyNetlisterError(Exception):
	def __init__(self, message, *args):
		super(PyNetlisterError, self).__init__(message, *args)
