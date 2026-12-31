"""Study Planner pipeline: Planner -> Workload Checker -> (Re-planner -> Planner -> Checker)*"""
from copy import deepcopy
from datetime import date
from core.runner import step
from study_planner import planner_agent, checker_agent, replanner_agent
from study_planner.planner_agent import DEFAULT_SETTINGS, make_tasks

MAX_LOOPS = 5

def _stabilise(state):
    for _ in range(MAX_LOOPS):
        step(state, "Planner", planner_agent.run)
        step(state, "Checker", checker_agent.run)
        if state["checks_ok"]:
            return state
        step(state, "Re-planner", replanner_agent.run)
        if state.get("gave_up"):
            step(state, "Planner", planner_agent.run)   # final best-effort plan
            step(state, "Checker", checker_agent.run)
            return state
    return state

def build_plan(rows, start=None, settings=None):
    s = {**DEFAULT_SETTINGS, **(settings or {})}
    start = start or date.today().isoformat()
    tasks = make_tasks(rows, s["weak_factor"])
    for t in tasks:
        if t["exam_date"] <= start:
            raise ValueError(f"{t['subject']} - {t['topic']}: exam date {t['exam_date']} must be after the start date {start}.")
    state = {"tasks": tasks, "settings": s, "base_settings": deepcopy(s), "plan_start": start, "sessions": [],
             "unscheduled": {}, "changes": [], "notes": [], "log": [], "repair_stage": 0}
    return _stabilise(state)

def refresh_done(state):
    for t in state["tasks"]:
        t["done"] = round(sum(x["hours"] for x in state["sessions"]
                              if x["status"] == "done" and x.get("kind", "study") == "study"
                              and x["subject"] == t["subject"] and x["topic"] == t["topic"]), 1)

def complete_sessions(state, indices):
    """Mark planned sessions (by position in state['sessions']) as done."""
    for i in indices:
        if state["sessions"][i]["status"] == "planned":
            state["sessions"][i]["status"] = "done"
    refresh_done(state)
    return state

def replan(state, as_of):
    """Anything planned before `as_of` that is not done counts as missed. The rest is re-planned from `as_of`."""
    state = deepcopy(state)
    for x in state["sessions"]:
        if x["date"] < as_of and x["status"] == "planned":
            x["status"] = "missed"
    refresh_done(state)
    for t in state["tasks"]:
        t["target"] = t["orig_target"]            # undo old trimming, then re-check from scratch
    state["settings"] = deepcopy(state["base_settings"])
    missed = round(sum(x["hours"] for x in state["sessions"] if x["status"] == "missed"), 1)
    state["plan_start"], state["repair_stage"], state["gave_up"], state["changes"] = as_of, 0, False, []
    state["log"].append(f"[Missed days] {missed}h missed so far; re-planning from {as_of}")
    return _stabilise(state)
