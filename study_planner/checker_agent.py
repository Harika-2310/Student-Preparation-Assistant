"""Workload Checker Agent: rejects plans that are unrealistic or leave topics unfinished."""
from collections import defaultdict
from datetime import date, timedelta

def run(state):
    s = state["settings"]
    per_day = defaultdict(float)
    for x in state["sessions"]:
        if x["status"] != "done":
            per_day[x["date"]] += x["hours"]
    issues, warnings = [], []
    for d, h in sorted(per_day.items()):
        if h > s["max_safe"] + 1e-9:
            issues.append(f"{d}: {round(h, 1)}h planned, above the safe limit of {s['max_safe']}h")
    for name, h in state["unscheduled"].items():
        issues.append(f"Not enough time before the exam for {name}: {h}h unscheduled")
    # warn about long heavy streaks (5+ days at or above the daily cap)
    streak, day = 0, min((date.fromisoformat(d) for d in per_day), default=None)
    while day and day <= max(date.fromisoformat(d) for d in per_day):
        if per_day.get(day.isoformat(), 0) >= s["daily_cap"] - 1e-9:
            streak += 1
            if streak == 5:
                warnings.append(f"5+ heavy days in a row around {day.isoformat()}. Consider a rest day.")
        else:
            streak = 0
        day += timedelta(days=1)
    state["issues"], state["warnings"] = issues, warnings
    state["checks_ok"] = not issues
    return "Plan OK" if not issues else f"Plan REJECTED: {len(issues)} issue(s)"
