"""Small helpers shared by all screens."""
from datetime import date
import streamlit as st
from core import history

def today():
    return date.today()

def load_plan():
    """Load the active plan from the database once per browser session."""
    if "plan_loaded" not in st.session_state:
        row = history.load_active_plan()
        st.session_state["plan"], st.session_state["plan_id"] = (row[1], row[0]) if row else (None, None)
        st.session_state["plan_loaded"] = True
    return st.session_state["plan"]

def save_plan(state, new=False):
    st.session_state["plan"] = state
    st.session_state["plan_id"] = history.save_plan(state, None if new else st.session_state.get("plan_id"))

def go(page):
    st.session_state["page"] = page

def need_plan(message="You don't have a study plan yet."):
    st.info(message + " Start with **Set up plan** in the menu on the left.")
    st.button("Go to Set up plan", on_click=go, args=("Set up plan",))

def show_plan_messages(plan):
    for msg in plan.get("issues", []):
        st.error(msg)
    for msg in plan.get("changes", []):
        st.info("Plan adjusted: " + msg)
    for msg in plan.get("notes", []) + plan.get("warnings", []):
        st.warning(msg)
