# Record
# - id
# - parent id
# - datetime
# - name
# - payload type name
# - pickled payload data (dict, list, tuple)

# Payload types
# - id
# - type name

# Sample record sequence
#   Task (projectData, mpiData, vmLayout)
#   Verification OptIter
#   Folder
#     OptIter
#     OptIter
#     ...
#     OptIter
#   Verification OptIter
#   Folder
#     OptIter
#     OptIter
#     ...
#     OptIter
#   ...
#   Verification OptIter
#   Conclusion

import sqlite3 as lite
import cPickle as pickle
import time

from debug import DbgMsgOut

__all__ = [ 
	'SQLiteDatabase', 'SQLDataRoot', 'SQLDataTask', 
	'SQLDataFolder', 'SQLDataCorners', 'SQLDataOptIter', 
	'SQLDataOptIter', 'SQLDataConclusion'
] 

class SQLDataRoot(object):
	def __init__(self):
		pass
	
class SQLDataTask(object):
	def __init__(self, project, task):
		self.project=project
		self.task=task
	
class SQLDataFolder(object):
	def __init__(self):
		pass

class SQLDataCorners(object):
	def __init__(self, measureCorners, addedCorners):
		self.measureCorners=measureCorners
		self.addedCorners=addedCorners
	
class SQLDataOptIter(object):
	def __init__(self, aggregatorData, evaluatorData, waveformData=None):
		self.aggregatorData=aggregatorData
		self.evaluatorData=evaluatorData
		self.waveformData=waveformData

class SQLDataConclusion(object):
	def __init__(self, analysisCount, time):
		self.analysisCount=analysisCount
		self.time=time


class SQLiteDatabase(object):
	def __init__(self, fpath):
		self.fpath=fpath
		self.rootId=None
		self.rootTypeId=None
		self.processedPayloadTypes={}
		
	def openDb(self):
		try:
			return lite.connect(self.fpath)
		except lite.Error as e:
			# Log failure
			DbgMsgOut("SQLITE", "Failed to open database")
			return None
	
	def payloadTypeId(self, typeName, cur):
		# Did we see it
		if typeName not in self.processedPayloadTypes:
			# No, check if it is in the database
			cur.execute("SELECT id FROM payloads WHERE typename=?", (typeName,))
			row=cur.fetchone()
			if row is None:
				# No it is not, add it
				cur.execute("INSERT INTO payloads (typename) VALUES (?)", (typeName,))
				typeId=cur.lastrowid
				
			else:
				# Yes it is there, get it
				typeId=row[0]
			
			self.processedPayloadTypes[typeName]=typeId
			
		else:
			# Yes, we saw it
			typeId=self.processedPayloadTypes[typeName]
		
		return typeId
			
	# Drop all tables, rebuild database
	def reset(self):
		with self.openDb() as con:
			cur=con.cursor()
			
			# Drop tables
			cur.execute("DROP TABLE IF EXISTS payloads")
			cur.execute("DROP TABLE IF EXISTS data")
			
			# Create tables
			cur.execute("""
				CREATE TABLE payloads(
					id INTEGER PRIMARY KEY, 
					typename TEXT NOT NULL
				)
			""")
			cur.execute("CREATE UNIQUE INDEX idx_typename ON payloads(typename)")
			
			cur.execute("""
					CREATE TABLE data(
						id INTEGER PRIMARY KEY, 
						parent INTEGER, 
						timestamp TIMESTAMP, 
						name TEXT, 
						type INTEGER, 
						data BLOB
					)
			""")
			cur.execute("CREATE INDEX idx_parent ON data(parent)")
			cur.execute("CREATE INDEX idx_timestamp ON data(timestamp)")
			cur.execute("CREATE INDEX idx_name ON data(name)")
			cur.execute("CREATE INDEX idx_type ON data(type)")
			
			# Add root type
			self.rootTypeId=self.payloadTypeId(SQLDataRoot.__name__, cur)
			
			# Insert root record
			payload=SQLDataRoot()
			tname=type(payload).__name__
			t=time.time()
			cur.execute(
				"INSERT INTO data (id, parent, timestamp, name, type, data) VALUES (0,-1,?,'root',(SELECT rowid FROM payloads WHERE typename=?),?)", 
				(t, tname, lite.Binary(pickle.dumps(payload)))
			)
			self.rootId=cur.lastrowid
			return self.rootId
	
	# Get root entry type id and id
	def root(self):
		# Did we see it
		if self.rootId is None:
			# No, it must already be there. Get it. 
			with self.openDb() as con:
				cur=con.cursor()
				cur.execute("""
					SELECT payloads.id, data.id FROM payloads, data 
					WHERE payloads.typename=? AND data.type=payloads.id
				""", (SQLDataRoot.__name__,))
				row=cur.fetchone()
				self.rootTypeId, self.rootId = row
		
		return self.rootTypeId, self.rootId
	
	# Add a record
	def newRecord(self, name, payload, parent=None):
		# Epoch time
		t=time.time()
		tname=type(payload).__name__
		
		# Default parent is root
		if parent is None:
			_, parent = self.root()
		
		with self.openDb() as con:
			cur=con.cursor()
			
			# Add type
			self.payloadTypeId(tname, cur)
			
			# Add entry
			cur.execute(
				"INSERT INTO data (parent, timestamp, name, type, data) VALUES (?,?,?,(SELECT rowid FROM payloads WHERE typename=?),?)", 
				(parent, t, name, tname, lite.Binary(pickle.dumps(payload)))
			)
			
			return cur.lastrowid
	
	
if __name__ == '__main__':
	# Root type is registered automatically
	s=SQLiteDatabase("testdb.sqlite")
	
	ii=s.reset()
	rootTypeId, rootId = s.root()
	
	print "root", ii
	print "root type=", rootTypeId, "root=", rootId
	print "inserted id", s.newRecord("test", SQLDataFolder())
	
