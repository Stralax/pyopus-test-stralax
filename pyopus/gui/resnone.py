from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from .table import *
from .widgets import *
from ..design.sqlite import *
from . import resources
from .style import styleWidget
from .resbase import *

import datetime

from .indicators import *

__all__ = [ "QPResultsNone" ]

class QPResultsNone(QPResultsWidget):
	def __init__(self, rec, aspect, parent=None):
		QPResultsWidget.__init__(self, rec, aspect, parent)
		
