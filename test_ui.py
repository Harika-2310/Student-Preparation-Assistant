"""Click through every screen with Streamlit's built-in test runner. Uses a temporary database."""
import os, tempfile, json
os.environ["STUDENT_DB"] = os.path.join(tempfile.mkdtemp(), "ui_test.db")
from streamlit.testing.v1 import AppTest
import pandas as pd
from datetime import date, timedelta

def check(at, label):
    errs = [e.value for e in at.exception]
    print(f"  {label:38} -> {'OK' if not errs else 'EXCEPTION: ' + str(errs)[:300]}")
    return not errs

at = AppTest.from_file("app.py", default_timeout=60).run()
check(at, "Home (no plan yet)")
for page in ["Set up plan", "Today", "Exam countdown", "Seminar coach", "Progress"]:
    at.sidebar.radio[0].set_value(page).run()
    check(at, f"{page} (no plan yet)")

# build a plan through the real UI logic: put topics in session state, then press the build button
at.sidebar.radio[0].set_value("Set up plan").run()
exam1, exam2 = date.today() + timedelta(days=12), date.today() + timedelta(days=16)
df = pd.DataFrame({"subject": ["DBMS", "DBMS", "OS"], "topic": ["Normalization", "SQL", "Deadlocks"], "hours": [6.0, 4.0, 5.0],
                   "weak": [True, False, False], "exam_date": [pd.Timestamp(exam1), pd.Timestamp(exam1), pd.Timestamp(exam2)]})
at.session_state["topics_df"] = df
at.run()
btn = [b for b in at.button if b.label == "Build my plan"][0]
btn.click().run()
check(at, "Set up plan -> Build my plan")
print("   messages:", [s.value for s in at.success][:2], "| errors:", [e.value for e in at.error])

for page in ["Home", "Today", "Exam countdown", "Progress"]:
    at.sidebar.radio[0].set_value(page).run()
    check(at, f"{page} (with plan)")
at.sidebar.radio[0].set_value("Today").run()
print("   today checkboxes:", len(at.checkbox))
if at.checkbox:
    for cb in at.checkbox: cb.check()
    [b for b in at.button if "Save my progress" in b.label][0].click().run()
    check(at, "Today -> Save my progress")
    at.sidebar.radio[0].set_value("Exam countdown").run()
    print("   countdown metrics:", [(m.label, m.value) for m in at.metric][:4])
