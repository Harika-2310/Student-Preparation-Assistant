"""Student Preparation Assistant:  streamlit run app.py"""
import streamlit as st
from ui import home, setup, today, countdown, seminar, progress

st.set_page_config(page_title="Student Preparation Assistant", layout="wide")

PAGES = {"Home": home.render, "Set up plan": setup.render, "Today": today.render,
         "Exam countdown": countdown.render, "Seminar coach": seminar.render, "Progress": progress.render}
st.session_state.setdefault("page", "Home")
st.sidebar.title("Student Preparation")
st.sidebar.radio("Go to", list(PAGES), key="page")
st.sidebar.caption("Your data is saved on this computer.")
PAGES[st.session_state["page"]]()
