import pandas as pd
import streamlit as st
from ui.common import load_plan, today, need_plan
from study_planner.summary import subject_summary

def render():
    st.header("Exam countdown")
    plan = load_plan()
    if not plan:
        need_plan()
        return
    rows = subject_summary(plan, today())
    st.caption("Days left, hours done and hours remaining for each subject.")
    for start in range(0, len(rows), 3):
        cols = st.columns(3)
        for col, r in zip(cols, rows[start:start + 3]):
            with col.container(border=True):
                st.subheader(r["subject"])
                if r["days_left"] < 0:
                    st.write("Exam date has passed.")
                else:
                    msg = "Exam is TODAY" if r["days_left"] == 0 else f"{r['days_left']} days left"
                    (st.error if r["days_left"] <= 3 else st.warning if r["days_left"] <= 7 else st.success)(msg)
                st.write(f"Exam date: {r['exam_date']}")
                st.progress(r["progress"], text=f"{round(100 * r['progress'])}% of study hours done")
                m1, m2 = st.columns(2)
                m1.metric("Done", f"{r['study_done']}h")
                m2.metric("Remaining", f"{r['study_remaining']}h")
                st.caption(f"{r['topics']} topics | Revision: {r['revision_done']}h done, {r['revision_planned']}h planned")
    with st.expander("Show as a table"):
        df = pd.DataFrame(rows)[["subject", "exam_date", "days_left", "study_target", "study_done", "study_remaining",
                                 "revision_done", "revision_planned"]]
        df.columns = ["Subject", "Exam date", "Days left", "Study target (h)", "Done (h)", "Remaining (h)", "Revision done (h)", "Revision planned (h)"]
        st.dataframe(df, hide_index=True)
