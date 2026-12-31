"""Re-planner Agent: when the checker rejects a plan, loosen it step by step and say what changed.
Order: (1) allow up to 4h per topic per day, (2) raise daily hours up to the safe limit,
(3) trim non-weak topics by 20%. If it still does not fit, it stops and reports honestly."""

def run(state):
    s = state["settings"]
    stage = state.get("repair_stage", 0)
    state["repair_stage"] = stage + 1
    if stage == 0:
        s["per_task_cap"] = 4.0
        return "Repair 1: allow up to 4h per topic per day"
    if stage == 1 and s["daily_cap"] < s["max_safe"]:
        old, s["daily_cap"] = s["daily_cap"], s["max_safe"]
        state["changes"].append(f"Daily study hours raised from {old}h to {s['max_safe']}h")
        return f"Repair 2: daily hours {old}h -> {s['max_safe']}h"
    if stage <= 2:
        n = 0
        for t in state["tasks"]:
            if not t["weak"] and t["target"] - t["done"] > 1:
                t["target"] = round(t["done"] + (t["target"] - t["done"]) * 0.8, 1)
                n += 1
        state["changes"].append(f"Trimmed {n} non-weak topic(s) by 20% of remaining hours")
        return f"Repair 3: trimmed {n} non-weak topics by 20%"
    state["gave_up"] = True
    return "No more safe repairs. Some topics will not fit; drop or prioritise topics."
