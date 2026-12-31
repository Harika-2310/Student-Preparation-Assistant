from datetime import timedelta
import pandas as pd
import streamlit as st
from ui.common import load_plan, save_plan, today, need_plan, show_plan_messages
from study_planner.pipeline import complete_sessions, replan

def _label(x):
    tag = "  [revision]" if x.get("kind") == "revision" else ""
    return f"{x['subject']}: {x['topic']} ({x['hours']}h){tag}"

def render():
    st.header("Today's study plan")
    plan = load_plan()
    if not plan:
        need_plan()
        return
    iso = today().isoformat()
    sessions = plan["sessions"]
    todays = [(i, x) for i, x in enumerate(sessions) if x["status"] == "planned" and x["date"] == iso]
    overdue = [(i, x) for i, x in enumerate(sessions) if x["status"] == "planned" and x["date"] < iso]
    done_today = [x for x in sessions if x["status"] == "done" and x["date"] == iso]
    st.caption(today().strftime("%A, %d %B %Y"))

    if overdue:
        hrs = round(sum(x["hours"] for _, x in overdue), 1)
        st.warning(f"You have {len(overdue)} unfinished session(s) from earlier days ({hrs}h). "
                   "Tick them if you did finish them, or let the planner reschedule them.")
    if not todays and not overdue:
        st.success("Nothing left to do for today. Well done!" if done_today else "No sessions planned for today. Enjoy the rest day.")
    else:
        with st.form("today_form"):
            checks = {}
            if overdue:
                st.markdown("**Earlier days (not finished)**")
                for i, x in overdue:
                    checks[i] = st.checkbox(f"{x['date']}  |  {_label(x)}", key=f"chk{i}")
            if todays:
                st.markdown("**Today**")
                for i, x in todays:
                    checks[i] = st.checkbox(_label(x), key=f"chk{i}")
            if st.form_submit_button("Save my progress", type="primary"):
                ticked = [i for i, v in checks.items() if v]
                save_plan(complete_sessions(plan, ticked))
                st.success(f"Saved. {len(ticked)} session(s) marked as done.")
                st.rerun()
    for x in done_today:
        st.write(f"Done: {_label(x)}")

    if overdue:
        st.divider()
        st.markdown("**Missed some days?** The planner will spread the unfinished work over the remaining days "
                    "and check that the new plan is realistic.")
        if st.button("Re-plan the rest of my plan"):
            new_plan = replan(plan, iso)
            save_plan(new_plan)
            st.success("Plan repaired from today.")
            show_plan_messages(new_plan)

    with st.expander("Coming up in the next 7 days"):
        end = (today() + timedelta(days=7)).isoformat()
        nxt = [x for x in sessions if x["status"] == "planned" and iso < x["date"] <= end]
        if nxt:
            df = pd.DataFrame(nxt)[["date", "subject", "topic", "hours", "kind"]]
            df.columns = ["Date", "Subject", "Topic", "Hours", "Type"]
            st.dataframe(df, hide_index=True)
        else:
            st.write("Nothing planned for the next 7 days.")
