"""Numbers for the Exam Countdown screen."""
from datetime import date

def subject_summary(state, today):
    out = []
    for subj in dict.fromkeys(t["subject"] for t in state["tasks"]):
        tasks = [t for t in state["tasks"] if t["subject"] == subj]
        sess = [x for x in state["sessions"] if x["subject"] == subj]
        exam = min(t["exam_date"] for t in tasks)
        target = round(sum(t["target"] for t in tasks), 1)
        done = round(sum(x["hours"] for x in sess if x.get("kind", "study") == "study" and x["status"] == "done"), 1)
        rev = [x for x in sess if x.get("kind") == "revision"]
        out.append({"subject": subj, "exam_date": exam, "days_left": (date.fromisoformat(exam) - today).days,
                    "topics": len(tasks), "study_target": target, "study_done": done,
                    "study_remaining": round(max(0.0, target - done), 1),
                    "progress": min(1.0, done / target) if target else 0.0,
                    "revision_planned": round(sum(x["hours"] for x in rev if x["status"] != "done"), 1),
                    "revision_done": round(sum(x["hours"] for x in rev if x["status"] == "done"), 1)})
    return sorted(out, key=lambda r: r["exam_date"])
