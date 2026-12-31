"""More UI flows: syllabus -> topics, overdue -> re-plan, seminar scoring page, progress after activity."""
import os, tempfile
os.environ["STUDENT_DB"] = os.path.join(tempfile.mkdtemp(), "ui_test2.db")
from streamlit.testing.v1 import AppTest
from datetime import date, timedelta
import pandas as pd
from study_planner.pipeline import build_plan
from seminar_coach.pipeline import prepare

def ok(at, label, extra=""):
    errs = [e.value for e in at.exception]
    print(f"  {label:42} -> {'OK' if not errs else 'EXCEPTION ' + str(errs)[:400]} {extra}")

at = AppTest.from_file("app.py", default_timeout=60).run()
print("== Syllabus flow")
at.sidebar.radio[0].set_value("Set up plan").run()
at.text_input(key="syl_subject").set_value("DBMS")
at.text_area(key="syl_text").set_value("UNIT I: Introduction to DBMS, ER model, Keys\nUNIT II: Normalization; Functional dependencies\nText Books:\n1. Korth")
at.run()
[b for b in at.button if b.label.startswith("Find topics")][0].click().run()
ok(at, "Find topics", f"| success: {[s.value[:60] for s in at.success]} | errors: {[e.value for e in at.error]}")
[b for b in at.button if b.label.startswith("Add selected")][0].click().run()
ok(at, "Add selected topics")
df = at.session_state["topics_df"]
print("   topics table now has", len(df), "rows:", list(df["topic"])[:3], "| subject:", set(df["subject"]))

print("== Overdue -> re-plan flow")
start = (date.today() - timedelta(days=3)).isoformat()
plan = build_plan([{"subject": "OS", "topic": "Deadlocks", "hours": 6, "weak": True, "exam_date": (date.today() + timedelta(days=10)).isoformat()},
                   {"subject": "OS", "topic": "Scheduling", "hours": 5, "weak": False, "exam_date": (date.today() + timedelta(days=10)).isoformat()}], start=start)
at.session_state["plan"], at.session_state["plan_id"], at.session_state["plan_loaded"] = plan, None, True
at.sidebar.radio[0].set_value("Today").run()
ok(at, "Today with overdue sessions", f"| warnings: {[w.value[:70] for w in at.warning]}")
[b for b in at.button if b.label.startswith("Re-plan")][0].click().run()
ok(at, "Press Re-plan", f"| success: {[s.value for s in at.success]}")
new = at.session_state["plan"]
print("   missed:", sum(x["status"] == "missed" for x in new["sessions"]), "| planned in past:", sum(x["status"] == "planned" and x["date"] < date.today().isoformat() for x in new["sessions"]))

print("== Seminar scoring page")
sem = prepare("sample/Federated_Learning_Seminar.pptx", 3, 10, "friendly")
at.session_state["sem"] = sem
at.sidebar.radio[0].set_value("Seminar coach").run()
ok(at, "Seminar page with questions", f"| text areas: {len(at.text_area)}")
for i, ta in enumerate(at.text_area, 1):
    ta.set_value("Federated learning keeps data on the device and shares only model updates which the server averages with FedAvg.")
at.run()
[b for b in at.button if b.label == "Score me"][0].click().run()
ok(at, "Score me", f"| metric: {[(m.label, m.value) for m in at.metric][:1]}")
at.sidebar.radio[0].set_value("Progress").run()
ok(at, "Progress after seminar round")
