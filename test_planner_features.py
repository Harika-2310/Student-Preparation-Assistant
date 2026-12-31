"""Tests for syllabus extraction, revision slots, check-off, re-planning, countdown and the database."""
import json, os, tempfile
from datetime import date
from study_planner.pipeline import build_plan, complete_sessions, replan
from study_planner.summary import subject_summary
from study_planner.syllabus_agent import extract_topics
from core import history

print("== 1. Syllabus extraction (rule-based fallback)")
syl = """DBMS Syllabus
UNIT I: Introduction to DBMS, ER model, Relational model, Keys
UNIT II: Normalization; Functional dependencies; 1NF, 2NF, 3NF, BCNF
Unit III - Transactions, ACID properties, Concurrency control
Text Books:
1. Korth, Database System Concepts"""
rows, src = extract_topics(syl)
print("  source:", src, "| topics:", len(rows))
for r in rows[:6]: print("  ", r)
assert not any("Korth" in r["topic"] for r in rows), "textbook lines must be ignored"

print("== 2. Plan with revision slots")
topics = json.load(open("sample/sample_topics.json"))
plan = build_plan(topics, start="2026-12-28")
rev = [x for x in plan["sessions"] if x["kind"] == "revision"]
print("  log:", plan["log"][0], "|", plan["log"][1])
print("  revision sessions:", len(rev), "| notes:", plan["notes"])
for t in topics[:2]:
    mine = [x for x in plan["sessions"] if x["topic"] == t["topic"]]
    last_study = max(x["date"] for x in mine if x["kind"] == "study")
    print("  ", t["topic"], "| last study", last_study, "| revisions", [(x["rev_no"], x["date"]) for x in mine if x["kind"] == "revision"], "| exam", t["exam_date"])
    for x in mine:
        if x["kind"] == "revision":
            assert x["date"] > last_study and x["date"] < t["exam_date"]
assert plan["checks_ok"], plan["issues"]

print("== 3. Tick sessions done, miss days, re-plan, countdown")
upto = [i for i, x in enumerate(plan["sessions"]) if x["date"] <= "2026-12-29"]
complete_sessions(plan, upto)
as_of = date(2027, 1, 3)
before = subject_summary(plan, as_of)
print("  countdown before re-plan:", [(r["subject"], r["days_left"], r["study_done"], r["study_remaining"]) for r in before])
plan2 = replan(plan, as_of.isoformat())
print("  after replan:", plan2["log"][-2], "|", plan2["log"][-1])
missed = [x for x in plan2["sessions"] if x["status"] == "missed"]
print("  missed sessions:", len(missed), "| issues:", plan2["issues"], "| ok:", plan2["checks_ok"])
future = [x for x in plan2["sessions"] if x["status"] == "planned"]
assert all(x["date"] >= "2027-01-03" for x in future)
after = subject_summary(plan2, as_of)
print("  countdown after:", [(r["subject"], r["days_left"], r["study_done"], r["study_remaining"], r["revision_planned"]) for r in after])

print("== 4. Tight case still repairs honestly")
tight = build_plan([{"subject": "DBMS", "topic": "Normalization", "hours": 10, "weak": True, "exam_date": "2026-12-31"},
                    {"subject": "DBMS", "topic": "SQL", "hours": 8, "weak": False, "exam_date": "2026-12-31"}], start="2026-12-28")
print("  changes:", tight["changes"], "| issues:", tight["issues"])

print("== 5. Database save/load")
db = os.path.join(tempfile.mkdtemp(), "t.db")
pid = history.save_plan(plan2, None, db)
history.save_plan(plan2, pid, db)
row = history.load_active_plan(db)
print("  loaded plan id:", row[0], "| sessions:", len(row[1]["sessions"]), "| same as saved:", row[1]["sessions"] == json.loads(json.dumps(plan2["sessions"])))
pid2 = history.save_plan(plan, None, db)
print("  after saving a new plan, active id:", history.load_active_plan(db)[0], "| all plans:", [(p["id"], p["active"]) for p in history.list_plans(db)])
