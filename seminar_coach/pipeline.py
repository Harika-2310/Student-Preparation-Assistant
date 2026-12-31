"""Seminar Coach pipeline: Extract -> Professor -> (answers by text or voice) -> Voice -> Evaluator -> Timing -> Delivery."""
import os
from core.runner import step
from core import history
from seminar_coach.slides import extract_slides
from seminar_coach import professor_agent, evaluator_agent, timing_agent, voice_agent, delivery_agent

def prepare(path, num_questions=5, target_minutes=10, mode="strict"):
    state = {"slides": extract_slides(path), "num_questions": num_questions, "target_minutes": target_minutes,
             "mode": mode, "deck_name": os.path.basename(path), "log": []}
    state["log"].append(f"[Extract] {len(state['slides'])} slides/pages read from {state['deck_name']}")
    step(state, "Professor", professor_agent.run)
    return state

def evaluate(state, answers, slide_seconds=None, audio=None, deck_name=None, save=False, db_path=None):
    state["answers"], state["slide_seconds"], state["audio"] = list(answers), slide_seconds, audio
    step(state, "Voice", voice_agent.run)
    step(state, "Evaluator", evaluator_agent.run)
    step(state, "Timing", timing_agent.run)
    step(state, "Delivery", delivery_agent.run)
    content = state["content_avg"] / 10 * 100
    state["final_score"] = round(content) if state["timing_score"] is None else round(0.6 * content + 0.4 * state["timing_score"])
    d = state.get("delivery") or {}
    state["session_record"] = {"deck": deck_name or state.get("deck_name", ""), "mode": state["mode"], "content": round(content, 1),
                               "timing": state["timing_score"], "final": state["final_score"], "wpm": d.get("wpm"),
                               "fillers": d.get("filler_total"), "filler_per_100": d.get("filler_per_100"),
                               "details": {"questions": len(state["questions"])}}
    if save:
        history.save_session(state["session_record"], db_path)
    return state
