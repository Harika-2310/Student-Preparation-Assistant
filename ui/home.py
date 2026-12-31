import streamlit as st
from ui.common import load_plan, today, go
from study_planner.summary import subject_summary
from core import history

def render():
    st.title("Student Preparation Assistant")
    st.write("Plan your exams, practise your seminar, and watch your progress. Everything is saved on this computer.")
    plan = load_plan()
    if not plan:
        st.subheader("Get started in 3 steps")
        c1, c2, c3 = st.columns(3)
        c1.markdown("**1. Set up plan**\n\nAdd subjects, topics and exam dates. You can upload a syllabus and let the app find the topics.")
        c2.markdown("**2. Study and tick**\n\nEach day, open *Today* and tick what you finished.")
        c3.markdown("**3. Stay on track**\n\nMissed a day? Press one button and the plan repairs itself.")
        st.button("Set up my plan", type="primary", on_click=go, args=("Set up plan",))
    else:
        rows = subject_summary(plan, today())
        upcoming = [r for r in rows if r["days_left"] >= 0]
        iso = today().isoformat()
        pending = [x for x in plan["sessions"] if x["status"] == "planned" and x["date"] <= iso]
        c1, c2, c3 = st.columns(3)
        if upcoming:
            nxt = upcoming[0]
            c1.metric("Next exam", nxt["subject"], f"{nxt['days_left']} days left", delta_color="off")
        else:
            c1.metric("Next exam", "None upcoming")
        c2.metric("Sessions to do today", len(pending))
        total_t = sum(r["study_target"] for r in rows)
        total_d = sum(r["study_done"] for r in rows)
        c3.metric("Study progress", f"{round(100 * total_d / total_t) if total_t else 0}%", f"{total_d}h of {total_t}h", delta_color="off")
        b1, b2, b3 = st.columns(3)
        b1.button("Open today's plan", type="primary", on_click=go, args=("Today",))
        b2.button("See exam countdown", on_click=go, args=("Exam countdown",))
        b3.button("Practise a seminar", on_click=go, args=("Seminar coach",))
    sem = history.load_sessions()
    if sem:
        st.caption(f"Last seminar practice score: {int(sem[-1]['final'])}/100 ({sem[-1]['created'][:10]})")
