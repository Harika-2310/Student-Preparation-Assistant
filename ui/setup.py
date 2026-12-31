from datetime import timedelta
import pandas as pd
import streamlit as st
from ui.common import load_plan, save_plan, today, go, show_plan_messages
from study_planner.pipeline import build_plan
from study_planner.syllabus_agent import extract_topics, text_from_pdf

COLS = ["subject", "topic", "hours", "weak", "exam_date"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

def _empty():
    return pd.DataFrame({"subject": pd.Series(dtype="str"), "topic": pd.Series(dtype="str"), "hours": pd.Series(dtype="float"),
                         "weak": pd.Series(dtype="bool"), "exam_date": pd.Series(dtype="datetime64[ns]")})

def render():
    st.header("Set up your study plan")
    st.caption("Three quick steps. You can come back and rebuild the plan whenever things change.")
    plan = load_plan()
    if plan:
        st.info("You already have a plan. Building a new one replaces it (the old one stays in your history).")
    if "topics_df" not in st.session_state:
        st.session_state["topics_df"] = _empty()

    # ---------- Step 1 ----------
    st.subheader("Step 1. Add subjects and topics")
    with st.expander("Optional shortcut: upload or paste a syllabus and let the app find the topics", expanded=False):
        c1, c2 = st.columns(2)
        subj = c1.text_input("Subject name", key="syl_subject")
        exam = c2.date_input("Exam date", value=today() + timedelta(days=14), key="syl_exam")
        up = st.file_uploader("Syllabus file (PDF or text)", type=["pdf", "txt"], key="syl_up")
        pasted = st.text_area("...or paste the syllabus text here", height=140, key="syl_text")
        if st.button("Find topics and suggest hours"):
            try:
                if not subj.strip():
                    raise ValueError("Type the subject name first.")
                text = pasted
                if not text.strip() and up is not None:
                    text = text_from_pdf(up.getvalue()) if up.name.lower().endswith(".pdf") else up.getvalue().decode("utf-8", "ignore")
                rows, source = extract_topics(text)
                df = pd.DataFrame(rows)
                df.insert(0, "add", True)
                df["weak"] = False
                st.session_state["suggest"] = df
                st.session_state["suggest_meta"] = {"subject": subj.strip(), "exam": exam, "source": source}
            except (ValueError, RuntimeError) as e:
                st.error(str(e))
        sug = st.session_state.get("suggest")
        if sug is not None and len(sug):
            meta = st.session_state["suggest_meta"]
            st.success(f"Found {len(sug)} topics ({'AI' if meta['source'] == 'Gemini' else 'simple rules, so please check them'}). "
                       "Untick topics you don't need, fix the hours, and mark weak topics.")
            edited = st.data_editor(sug, hide_index=True, key="sug_editor", column_config={
                "add": st.column_config.CheckboxColumn("Add?"), "unit": st.column_config.TextColumn("Unit"),
                "topic": st.column_config.TextColumn("Topic"),
                "hours": st.column_config.NumberColumn("Hours", min_value=0.5, step=0.5),
                "weak": st.column_config.CheckboxColumn("Weak topic?")})
            if st.button("Add selected topics to my list", type="primary"):
                chosen = edited[edited["add"]]
                new = pd.DataFrame({"subject": meta["subject"],
                                    "topic": [f"{u}: {t}" if u else t for u, t in zip(chosen["unit"], chosen["topic"])],
                                    "hours": chosen["hours"].astype(float), "weak": chosen["weak"].astype(bool),
                                    "exam_date": pd.Timestamp(meta["exam"])})
                base = st.session_state.get("topics_latest", st.session_state["topics_df"])
                st.session_state["topics_df"] = pd.concat([base, new], ignore_index=True)
                st.session_state.pop("topics_editor", None)
                st.session_state.pop("suggest", None)
                st.rerun()

    st.markdown("**Your topics.** Add or edit rows directly in this table. Weak topics automatically get 25% more time.")
    edited_topics = st.data_editor(st.session_state["topics_df"], num_rows="dynamic", key="topics_editor",
                                   hide_index=True, column_config={
        "subject": st.column_config.TextColumn("Subject"), "topic": st.column_config.TextColumn("Topic"),
        "hours": st.column_config.NumberColumn("Hours needed", min_value=0.5, step=0.5),
        "weak": st.column_config.CheckboxColumn("Weak topic?"),
        "exam_date": st.column_config.DateColumn("Exam date", format="DD MMM YYYY")})
    st.session_state["topics_latest"] = edited_topics

    # ---------- Step 2 ----------
    st.subheader("Step 2. Your study time")
    c1, c2, c3 = st.columns(3)
    daily = c1.slider("Study hours on a normal day", 1.0, 10.0, 5.0, 0.5)
    max_safe = c2.slider("Never plan more than (hours/day)", 4.0, 12.0, 8.0, 0.5)
    light = c3.selectbox("Lighter rest day", ["None"] + DAYS, index=7, help="This day gets half the study hours.")
    revision = st.checkbox("Add short revision sessions (1 day and 7 days after finishing each topic)", value=True)

    # ---------- Step 3 ----------
    st.subheader("Step 3. Build your plan")
    if st.button("Build my plan", type="primary"):
        try:
            settings = {"daily_cap": daily, "max_safe": max(max_safe, daily), "revision": revision,
                        "light_weekday": None if light == "None" else DAYS.index(light)}
            new_plan = build_plan(edited_topics.to_dict("records"), start=today().isoformat(), settings=settings)
            save_plan(new_plan, new=True)
            st.success("Your plan is ready and saved.")
            show_plan_messages(new_plan)
            st.button("Open today's plan", on_click=go, args=("Today",))
        except (ValueError, RuntimeError) as e:
            st.error(str(e))
