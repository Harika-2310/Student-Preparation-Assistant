"""Timing Coach Agent: compares time spent per slide with the target length."""

def run(state):
    times = state.get("slide_seconds")
    target = state.get("target_minutes", 10) * 60
    n = len(state["slides"])
    if not times or len(times) != n:
        state["timing_score"] = None
        state["timing_notes"] = ["No per-slide times given, so timing was not scored."]
        return "Timing skipped (no times given)"
    ideal = target / n
    notes, off = [], 0
    for s, t in zip(state["slides"], times):
        if t < ideal * 0.4 or t > ideal * 1.8:
            off += 1
            verdict = "too fast" if t < ideal else "too slow"
            notes.append(f"Slide {s['n']} ({s['title']}): {t}s vs about {round(ideal)}s, {verdict}.")
    total = sum(times)
    total_pen = min(60, abs(total - target) / target * 100)
    score = max(0, round(100 - total_pen - min(40, off * 5)))
    notes.insert(0, f"Total {round(total / 60, 1)} min vs target {state.get('target_minutes', 10)} min.")
    state["timing_score"], state["timing_notes"] = score, notes
    return f"Timing scored {score}/100"
