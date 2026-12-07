"""SQLite layer (standard library sqlite3). Migrations are non-destructive (IF NOT EXISTS / ADD COLUMN)."""
import sqlite3, threading, os, time
from .config import ROOT
_lock = threading.RLock()
_path = os.environ.get('OMNI_DB') or os.path.join(ROOT, 'data', 'omniagent.db')
os.makedirs(os.path.dirname(_path), exist_ok=True)
conn = sqlite3.connect(_path, check_same_thread=False, isolation_level=None)
conn.row_factory = sqlite3.Row
SCHEMA = """PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE NOT NULL,name TEXT,pw TEXT NOT NULL,created INTEGER);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,expires INTEGER);
CREATE TABLE IF NOT EXISTS settings(user_id INTEGER NOT NULL,k TEXT NOT NULL,v TEXT,PRIMARY KEY(user_id,k));
CREATE TABLE IF NOT EXISTS credentials(user_id INTEGER NOT NULL,name TEXT NOT NULL,enc TEXT NOT NULL,PRIMARY KEY(user_id,name));
CREATE TABLE IF NOT EXISTS conversations(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL,title TEXT,created INTEGER,updated INTEGER);
CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY,conv_id INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,role TEXT,content TEXT,meta TEXT,created INTEGER);
CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL,title TEXT,category TEXT,priority TEXT DEFAULT 'medium',deadline TEXT,done INTEGER DEFAULT 0,created INTEGER,done_at INTEGER);
CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL,title TEXT,body TEXT,folder TEXT,tags TEXT,pinned INTEGER DEFAULT 0,created INTEGER,updated INTEGER);
CREATE TABLE IF NOT EXISTS study_plans(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL,title TEXT,plan TEXT,created INTEGER);
CREATE TABLE IF NOT EXISTS goals(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL,title TEXT,steps TEXT,created INTEGER);
CREATE TABLE IF NOT EXISTS reminders(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL,text TEXT,due TEXT,done INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS agent_runs(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL,conv_id INTEGER,provider TEXT,model TEXT,steps TEXT,created INTEGER);"""
with _lock:
    conn.executescript(SCHEMA)
    if 'done_at' not in [r['name'] for r in conn.execute('PRAGMA table_info(tasks)')]:
        conn.execute('ALTER TABLE tasks ADD COLUMN done_at INTEGER')

def now(): return int(time.time() * 1000)
def q(sql, *a):
    with _lock: return [dict(r) for r in conn.execute(sql, a).fetchall()]
def one(sql, *a):
    with _lock:
        r = conn.execute(sql, a).fetchone(); return dict(r) if r else None
def run(sql, *a):
    with _lock: return conn.execute(sql, a).lastrowid
