"""Syllabus Agent: reads syllabus text and suggests units, topics and study hours.
Uses Gemini when available; otherwise simple rules (units like 'Unit I', topics separated by commas)."""
import io, re
from core.llm import ask_json

UNIT_RE = re.compile(r"^\s*(unit|module|chapter)\s*[-:.]?\s*([ivxlc\d]+)\b[\s:.\-]*(.*)$", re.I)
STOP_RE = re.compile(r"^\s*(text ?books?|reference ?books?|references|course outcomes?|outcomes?|suggested reading)\b", re.I)
HEADER_RE = re.compile(r"\b(syllabus|curriculum|course code|semester|credits?|l-t-p|regulation)\b", re.I)
MAX_TOPICS = 80

def text_from_pdf(data):
    from pypdf import PdfReader
    pages = PdfReader(io.BytesIO(data)).pages
    text = "\n".join((p.extract_text() or "") for p in pages)
    if not text.strip():
        raise ValueError("No readable text found in this PDF (it may be scanned images). Paste the syllabus text instead.")
    return text

def _hours(topic):
    words = len(topic.split())
    return 1.5 if words <= 2 else 2.5 if words <= 5 else 3.5

def _split(s):
    parts = re.split(r"[;,\u2022\u00b7|]|\s[-\u2013]\s", s)
    return [p.strip(" .:-\u2013\t") for p in parts if 3 <= len(p.strip(" .:-\u2013\t")) <= 90 and not p.strip().isdigit()]

def _rules(text):
    unit, rows, seen = "", [], set()
    for raw in text.splitlines():
        if STOP_RE.match(raw):
            break
        if HEADER_RE.search(raw) and not UNIT_RE.match(raw):
            continue  # title or header lines such as "DBMS Syllabus" or "Semester 5"
        m = UNIT_RE.match(raw)
        if m:
            unit = f"{m.group(1).title()} {m.group(2).upper()}"
            items = _split(m.group(3))
        else:
            items = _split(raw.strip(" \t\u2022\u00b7-*"))
        for it in items:
            if it.lower() not in seen:
                seen.add(it.lower())
                rows.append({"unit": unit, "topic": it, "hours": _hours(it)})
    return rows[:MAX_TOPICS]

def extract_topics(text):
    """Returns (rows, source) where rows = [{unit, topic, hours}] and source is 'Gemini' or 'rules'."""
    text = text.strip()
    if not text:
        raise ValueError("Paste syllabus text or upload a syllabus file first.")
    ai = ask_json("Extract the units and topics from this university syllabus. For each topic suggest realistic study hours "
                  "for an average student (between 1 and 8; broader or harder topics get more). Skip books, references and "
                  'course outcomes. Return ONLY JSON: [{"unit": "<unit name>", "topic": "<topic>", "hours": <number>}]\n\n' + text[:12000])
    if isinstance(ai, list) and ai and all(isinstance(r, dict) and r.get("topic") for r in ai):
        rows = []
        for r in ai[:MAX_TOPICS]:
            try:
                h = min(12.0, max(0.5, float(r.get("hours", 2))))
            except (TypeError, ValueError):
                h = 2.0
            rows.append({"unit": str(r.get("unit", "")), "topic": str(r["topic"]).strip(), "hours": round(h * 2) / 2})
        return rows, "Gemini"
    rows = _rules(text)
    if not rows:
        raise ValueError("Could not find topics in this text. Try pasting a cleaner version, or type the topics manually.")
    return rows, "rules"
