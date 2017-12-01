from . import values
from .tasks import blankTask

from pprint import pprint


__all__ = [ 'projectFixer' ]


def dictFixer(data, ruleName):
	# print("Starting dict with rule", ruleName)
	# pprint(data)
	rule=fixers[ruleName]
	for key, protoVal in rule['prototype'].items():
		# Add missing dictionary entry
		if key not in data:
			data[key]=protoVal
			
	for key, childRuleName in rule['children'].items():
		childRule=fixers[childRuleName]
		engine=childRule['engine']
		engine(data[key], childRuleName)
		
def listFixer(data, ruleName):
	# print("Starting list with rule", ruleName)
	# pprint(data)
	rule=fixers[ruleName]
	# Ignore entry[0] which is the name
	childRuleName=rule['children']['*']
	childRule=fixers[childRuleName]
	engine=childRule['engine']
	for entry in data:
		engine(entry[1], childRuleName)
		
def tasksFixer(data, ruleName):
	# print("Starting tasks with rule", ruleName)
	# pprint(data)
	rule=fixers[ruleName]
	for task in data:
		# Assume task type is in the 'type' member
		taskType=task[1]['type']
		# Task prototype
		childProtoType=blankTask[taskType]
		# Rule
		childRuleName=taskType
		# Ignore entry[0] which is the task name
		dictFixer(task[1], childRuleName)
	

# Add missing fields to project
fixers = {
	'project': {
		# For a dictionary prototype, dictFixer() is used. 
		# For a list entry prototype
		#   First member of list prototype is entry name and is ignored. 
		#   Second member is the entry data. 
		#     If it is a dict, dictFixer() is used with list entry data. 
		#     If it is a list, 
		'prototype': values.blankProject, 
		'engine': dictFixer, 
		'children': {
			'info': 'project:info', 
			'files': 'project:files', 
			'heads': 'project:heads',
			# 'variables': 'project:variables', 
			'analyses': 'project:analyses', 
			'measures': 'project:measures', 
			# 'designpar': 'project:designpar', 
			# 'oppar': 'project:oppar',
			# 'statpar': 'project:statpar',
			'tasks': 'project:tasks', 
		}
	}, 
	'project:info': {
		'prototype': values.blankInfo, 
		'engine': dictFixer, 
		'children': {}
	}, 
	'project:files': {
		'prototype': values.blankFile, 
		'engine': listFixer, 
		'children': {
			'*': 'project:files:file'
		}
	},
	'project:heads': {
		'prototype': values.blankHead, 
		'engine': listFixer, 
		'children': {
			'*': 'project:heads:head'
		}
	},
	'project:heads:head': {
		'prototype': values.blankHead[1], 
		'engine': dictFixer, 
		'children': {}
	},
	'project:files:file': {
		'prototype': values.blankFile[1], 
		'engine': dictFixer, 
		'children': {}
	},
	'project:analyses': {
		'prototype': values.blankAnalysis, 
		'engine': listFixer, 
		'children': {
			'*': 'project:analyses:analysis'
		}
	},
	'project:analyses:analysis': {
		'prototype': values.blankAnalysis[1], 
		'engine': dictFixer, 
		'children': {}
	},
	'project:measures': {
		'prototype': values.blankMeasure, 
		'engine': listFixer, 
		'children': {
			'*': 'project:measures:measure'
		}
	},
	'project:measures:measure': {
		'prototype': values.blankMeasure[1], 
		'engine': dictFixer, 
		'children': {}
	},
	
	'project:tasks': {
		'engine': tasksFixer, 
	},
	
	'cbd': {
		'prototype': blankTask['cbd'], 
		'engine': dictFixer, 
		'children': {
			'settings': 'cbd:settings', 
			'output': 'cbd:output', 
			'mpi': 'cbd:mpi', 
		}
	},
	'cbd:settings': {
		'prototype': blankTask['cbd']['settings'], 
		'engine': dictFixer, 
		'children': {}
	},
	'cbd:output': {
		'prototype': blankTask['cbd']['output'], 
		'engine': dictFixer, 
		'children': {}
	},
	'cbd:mpi': {
		'prototype': blankTask['cbd']['mpi'], 
		'engine': dictFixer, 
		'children': {}
	},
}

def projectFixer(project):
	dictFixer(project, 'project')
	
