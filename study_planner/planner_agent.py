"""Planner Agent: spreads study hours across days so every topic is finished before its exam,
then adds short revision sessions (spaced repetition: 1 day and 7 days after finishing a topic).
Rule-based on purpose: scheduling is arithmetic, which code does more reliably than an LLM."""
from collections import defaultdict
from datetime import date, datetime, timedelta

DEFAULT_SETTINGS = {
    "daily_cap": 5.0,        # planned study hours per normal day
    "max_safe": 8.0,         # never plan more than this in a day
    "per_task_cap": 2.0,     # max hours on one topic per day (keeps days varied)
    "light_weekday": 6,      # Sunday (Mon=0) is a lighter day; None = no light day
    "light_factor": 0.5,     # light day = 50% of the cap
    "weak_factor": 1.25,     # weak topics get 25% more time
    "revision": True,        # add revision sessions
}
REVISION_OFFSETS = ((1, 1), (2, 7))   # (revision number, days after finishing the topic)

def _filled(v):
    return v is not None and str(v).strip() not in ("", "nan", "None", "NaT")

def to_iso_date(v):
    """Accept YYYY-MM-DD, DD-MM-YYYY, DD/MM/YYYY, date or Timestamp objects."""
    if not _filled(v):
        raise ValueError(f"Exam date '{v}' is missing or not valid. Use YYYY-MM-DD, for example 2027-01-12.")
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    s = str(v).strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            pass
    raise ValueError(f"Exam date '{v}' is not valid. Use YYYY-MM-DD, for example 2027-01-12.")

def make_tasks(rows, weak_factor):
    tasks = []
    for n, r in enumerate(rows, 1):
        if not _filled(r.get("subject")) and not _filled(r.get("topic")):
            continue  # ignore empty rows
        if not _filled(r.get("subject")) or not _filled(r.get("topic")):
            raise ValueError(f"Row {n}: fill in both subject and topic.")
        try:
            hours = float(r.get("hours"))
        except (TypeError, ValueError):
            raise ValueError(f"Row {n}: hours must be a number.")
        if not hours > 0:
            raise ValueError(f"Row {n}: hours must be greater than 0.")
        weak = r.get("weak")
        weak = weak is True or str(weak).strip().lower() in ("true", "1", "yes")
        try:
            exam = to_iso_date(r.get("exam_date"))
        except ValueError as e:
            raise ValueError(f"Row {n}: {e}")
        target = round(hours * (weak_factor if weak else 1), 1)
        tasks.append({"subject": str(r["subject"]).strip(), "topic": str(r["topic"]).strip(), "weak": weak,
                      "exam_date": exam, "target": target, "orig_target": target, "done": 0.0})
    if not tasks:
        raise ValueError("Add at least one topic with subject, topic, hours and exam date.")
    return tasks

def day_cap(day, s):
    light = s.get("light_weekday")
    return s["daily_cap"] * (s["light_factor"] if light is not None and day.weekday() == light else 1)

def schedule(tasks, start, s):
    rem = [max(0.0, t["target"] - t["done"]) for t in tasks]
    deadline = [date.fromisoformat(t["exam_date"]) - timedelta(days=1) for t in tasks]
    order = sorted(range(len(tasks)), key=lambda i: (deadline[i], not tasks[i]["weak"], i))
    out, day = [], start
    last = max(deadline) if deadline else start
    while day <= last:
        cap = day_cap(day, s)
        given, progressed = {}, True
        while cap > 1e-9 and progressed:
            progressed = False
            for i in order:
                if cap <= 1e-9:
                    break
                if rem[i] > 1e-9 and deadline[i] >= day:
                    g = min(1.0, rem[i], cap, s["per_task_cap"] - given.get(i, 0))
                    if g > 1e-9:
                        given[i] = given.get(i, 0) + g
                        rem[i] -= g
                        cap -= g
                        progressed = True
        for i, h in given.items():
            out.append({"date": day.isoformat(), "subject": tasks[i]["subject"], "topic": tasks[i]["topic"],
                        "hours": round(h, 1), "status": "planned", "kind": "study", "rev_no": 0})
        day += timedelta(days=1)
    leftover = {f"{tasks[i]['subject']} - {tasks[i]['topic']}": round(rem[i], 1) for i in range(len(tasks)) if rem[i] > 0.05}
    return out, leftover

def add_revision(state):
    """Add short revision sessions after each topic's last study session, using free time before the exam."""
    s, start = state["settings"], date.fromisoformat(state["plan_start"])
    load = defaultdict(float)
    for x in state["sessions"]:
        if x["date"] >= state["plan_start"] and x["status"] != "done":
            load[x["date"]] += x["hours"]
    notes, added = [], []
    for t in state["tasks"]:
        mine = [x for x in state["sessions"] if x["subject"] == t["subject"] and x["topic"] == t["topic"]]
        study = [x for x in mine if x.get("kind", "study") == "study"]
        if not study:
            continue
        last = max(date.fromisoformat(x["date"]) for x in study)
        deadline = date.fromisoformat(t["exam_date"]) - timedelta(days=1)
        hrs = 0.5 if t["target"] <= 4 else 1.0
        for rev_no, offset in REVISION_OFFSETS:
            if any(x.get("kind") == "revision" and x.get("rev_no") == rev_no and x["status"] == "done" for x in mine):
                continue
            slot = None
            for use_safe_limit in (False, True):   # first free time within the normal cap, then up to the safe limit
                day = max(last + timedelta(days=offset), start)
                while day <= deadline and slot is None:
                    limit = s["max_safe"] if use_safe_limit else day_cap(day, s)
                    if load[day.isoformat()] + hrs <= limit + 1e-9:
                        slot = day
                    day += timedelta(days=1)
                if slot:
                    break
            if slot:
                load[slot.isoformat()] += hrs
                added.append({"date": slot.isoformat(), "subject": t["subject"], "topic": t["topic"], "hours": hrs,
                              "status": "planned", "kind": "revision", "rev_no": rev_no})
            else:
                notes.append(f"No room for revision {rev_no} of {t['subject']} - {t['topic']} before the exam.")
    state["sessions"] += added
    return notes

def run(state):
    start = date.fromisoformat(state["plan_start"])
    keep = [x for x in state["sessions"] if x["date"] < state["plan_start"]]
    new, leftover = schedule(state["tasks"], start, state["settings"])
    state["sessions"] = keep + new
    state["unscheduled"] = leftover
    state["notes"] = add_revision(state) if state["settings"].get("revision", True) else []
    state["sessions"].sort(key=lambda x: (x["date"], x.get("kind") != "study", x["subject"]))
    study = round(sum(x["hours"] for x in state["sessions"] if x["date"] >= state["plan_start"] and x.get("kind") == "study"), 1)
    rev = round(sum(x["hours"] for x in state["sessions"] if x["date"] >= state["plan_start"] and x.get("kind") == "revision"), 1)
    return f"Planned {study}h study + {rev}h revision from {state['plan_start']}"
