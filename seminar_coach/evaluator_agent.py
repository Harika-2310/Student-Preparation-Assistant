"""Evaluator Agent: scores each answer 0-10 against what the slides actually say."""
import re
from collections import Counter
from core.llm import ask_json

STOP = set("the and for that this with from are was were have has not but you your can will what when how why "
           "its they their them into than then which would could should about also only more some such".split())

def _keywords(text, k=12):
    words = [w for w in re.findall(r"[a-zA-Z]{4,}", text.lower()) if w not in STOP]
    return [w for w, _ in Counter(words).most_common(k)]

def _heuristic(slide, answer):
    ref = " ".join([slide["title"]] + slide["bullets"] + [slide["notes"]])
    kws = _keywords(ref)
    ans = answer.lower()
    hits = [w for w in kws if w in ans]
    coverage = len(hits) / len(kws) if kws else 0
    words = len(answer.split())
    content = min(1, coverage / 0.4) * 7
    length = 3 if 15 <= words <= 90 else 2 if words > 90 else 1.5 if words >= 8 else 0
    fb = []
    if coverage < 0.25:
        missing = [w for w in kws if w not in ans][:4]
        fb.append(f"Your answer misses key ideas from the slide, for example: {', '.join(missing)}.")
    if words < 15:
        fb.append("Too short. Add one reason and one example.")
    if words > 90:
        fb.append("Too long. Keep answers under about 30 seconds.")
    return round(content + length, 1), " ".join(fb) or "Good coverage of the slide's key ideas."

def run(state):
    results = []
    by_n = {s["n"]: s for s in state["slides"]}
    used_ai = False
    for q, ans in zip(state["questions"], state["answers"]):
        slide = by_n.get(q["slide"], state["slides"][0])
        tone = {"strict": "Be demanding and give no credit for vague answers.",
                "friendly": "Be encouraging but honest.", "tricky": "Be precise and note missing edge cases."}.get(state.get("mode", "strict"), "")
        ai = ask_json(
            f"You are a fair examiner. {tone} Score the student's answer from 0 to 10 for correctness and clarity "
            "using the slide as reference. Return ONLY JSON: "
            '{"score": <number>, "feedback": "<one or two sentences>"}\n'
            f"Slide: {slide['title']} | {' ; '.join(slide['bullets'])} | Notes: {slide['notes']}\n"
            f"Question: {q['question']}\nAnswer: {ans}")
        if isinstance(ai, dict) and "score" in ai:
            score, fb, used_ai = float(ai["score"]), str(ai.get("feedback", "")), True
        else:
            score, fb = _heuristic(slide, ans)
        if not used_ai and state.get("mode") == "friendly":
            fb = ("Nice effort. " if score >= 5 else "Good start. ") + fb
        followup = "Can you give a concrete example?" if score < 5 else ""
        results.append({"slide": q["slide"], "question": q["question"], "answer": ans,
                        "score": score, "feedback": fb, "expect_followup": followup})
    state["evaluations"] = results
    avg = sum(r["score"] for r in results) / len(results) if results else 0
    state["content_avg"] = round(avg, 1)
    return f"{len(results)} answers scored, average {state['content_avg']}/10 ({'Gemini' if used_ai else 'keyword heuristic'})"
