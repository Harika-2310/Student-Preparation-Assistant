"""Delivery Coach Agent: summarises pace and filler words across all voice answers."""
from collections import Counter

def run(state):
    stats = [s for s in state.get("voice_stats", []) if s]
    if not stats:
        state["delivery"] = None
        return "No delivery report (no voice answers)"
    words = sum(s["words"] for s in stats)
    secs = sum(s["seconds"] for s in stats)
    fillers = Counter()
    for s in stats:
        fillers.update(s["fillers"])
    total = sum(fillers.values())
    wpm = round(words / (secs / 60), 1) if secs else None
    per100 = round(total / words * 100, 1) if words else 0.0
    from seminar_coach.speech import pace_verdict
    advice = []
    if wpm and wpm > 160: advice.append("Slow down. Pause for a breath after each key point.")
    if wpm and wpm < 110: advice.append("Speed up a little and cut long pauses.")
    if per100 > 5: advice.append("Too many filler words. Replace them with a short silent pause.")
    elif per100 > 2: advice.append("A few filler words. Practise the answers once more.")
    if not advice: advice.append("Delivery sounds clear. Keep practising.")
    state["delivery"] = {"words": words, "seconds": round(secs, 1), "wpm": wpm, "pace": pace_verdict(wpm) if wpm else "n/a",
                         "fillers": dict(fillers.most_common()), "filler_total": total, "filler_per_100": per100, "advice": advice}
    return f"Delivery: {wpm} wpm, {total} filler word(s) ({per100} per 100 words)"
