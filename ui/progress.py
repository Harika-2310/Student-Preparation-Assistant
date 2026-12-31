from collections import defaultdict
import pandas as pd
import streamlit as st
from ui.common import load_plan
from core import history

def render():
    st.header("Progress and history")
    plan = load_plan()
    t1, t2, t3 = st.tabs(["Study", "Seminar practice", "Saved plans"])

    with t1:
        if not plan:
            st.info("No study plan yet.")
        else:
            done = [x for x in plan["sessions"] if x["status"] == "done"]
            missed = [x for x in plan["sessions"] if x["status"] == "missed"]
            c1, c2, c3 = st.columns(3)
            c1.metric("Hours studied", round(sum(x["hours"] for x in done), 1))
            c2.metric("Sessions finished", len(done))
            c3.metric("Sessions missed", len(missed))
            per_day = defaultdict(float)
            for x in done:
                per_day[x["date"]] += x["hours"]
            if per_day:
                st.subheader("Hours studied per day")
                st.bar_chart(pd.Series(per_day, name="hours").sort_index())
                st.download_button("Download study log (CSV)", pd.DataFrame(done).to_csv(index=False), "study_log.csv", "text/csv")
            else:
                st.info("Tick sessions on the Today screen and your study history will appear here.")

    with t2:
        rows = history.load_sessions()
        if not rows:
            st.info("No seminar practice yet. Score a practice round and it will appear here.")
        else:
            df = pd.DataFrame(rows)
            c1, c2, c3 = st.columns(3)
            c1.metric("Practice rounds", len(df))
            c2.metric("Best score", int(df["final"].max()))
            c3.metric("Latest vs first", int(df["final"].iloc[-1]), int(df["final"].iloc[-1] - df["final"].iloc[0]))
            st.line_chart(df.set_index("id")[["final", "content", "timing"]])
            st.dataframe(df[["created", "deck", "mode", "final", "content", "timing", "wpm", "fillers"]], hide_index=True)
            st.download_button("Download seminar history (CSV)", df.to_csv(index=False), "seminar_history.csv", "text/csv")

    with t3:
        plans = history.list_plans()
        if plans:
            st.dataframe(pd.DataFrame(plans), hide_index=True)
        else:
            st.info("No saved plans yet.")
        st.caption("All data is stored on this computer in the file student_success.db. Delete that file to start fresh.")
