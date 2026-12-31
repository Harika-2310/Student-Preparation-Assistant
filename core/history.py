"""Local SQLite database (student_success.db). Built into Python, nothing to install.
Tables: plans (the study plan, saved as JSON) and seminar_sessions (practice history)."""
import json, os, sqlite3
from contextlib import closing
from datetime import datetime

DB = os.getenv("STUDENT_DB", "student_success.db")

def _conn(path=None):
    c = sqlite3.connect(path or DB)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS seminar_sessions(
        id INTEGER PRIMARY KEY AUTOINCREMENT, created TEXT, deck TEXT, mode TEXT,
        content REAL, timing REAL, final REAL, wpm REAL, fillers INTEGER, filler_per_100 REAL, details TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS plans(
        id INTEGER PRIMARY KEY AUTOINCREMENT, created TEXT, updated TEXT, active INTEGER, state TEXT)""")
    return c

def _now():
    return datetime.now().isoformat(timespec="seconds")

# ---- seminar practice history ----
def save_session(rec, path=None):
    with closing(_conn(path)) as c, c:
        c.execute("INSERT INTO seminar_sessions(created, deck, mode, content, timing, final, wpm, fillers, filler_per_100, details)"
                  " VALUES (?,?,?,?,?,?,?,?,?,?)",
                  (rec.get("created") or _now(), rec.get("deck", ""), rec.get("mode", ""), rec.get("content"), rec.get("timing"),
                   rec.get("final"), rec.get("wpm"), rec.get("fillers"), rec.get("filler_per_100"), json.dumps(rec.get("details", {}))))

def load_sessions(path=None):
    with closing(_conn(path)) as c:
        return [dict(r) for r in c.execute("SELECT * FROM seminar_sessions ORDER BY id")]

# ---- study plans ----
def save_plan(state, plan_id=None, path=None):
    """Save a plan. plan_id=None creates a new active plan and archives the old one. Returns the plan id."""
    data = json.dumps(state)
    with closing(_conn(path)) as c, c:
        if plan_id is None:
            c.execute("UPDATE plans SET active=0")
            cur = c.execute("INSERT INTO plans(created, updated, active, state) VALUES (?,?,1,?)", (_now(), _now(), data))
            return cur.lastrowid
        c.execute("UPDATE plans SET updated=?, state=? WHERE id=?", (_now(), data, plan_id))
        return plan_id

def load_active_plan(path=None):
    with closing(_conn(path)) as c:
        r = c.execute("SELECT id, state FROM plans WHERE active=1 ORDER BY id DESC LIMIT 1").fetchone()
        return (r["id"], json.loads(r["state"])) if r else None

def list_plans(path=None):
    with closing(_conn(path)) as c:
        out = []
        for r in c.execute("SELECT id, created, updated, active, state FROM plans ORDER BY id DESC"):
            st = json.loads(r["state"])
            out.append({"id": r["id"], "created": r["created"], "updated": r["updated"], "active": bool(r["active"]),
                        "subjects": ", ".join(dict.fromkeys(t["subject"] for t in st["tasks"]))})
        return out
