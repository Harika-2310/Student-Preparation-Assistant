"""Professor Agent: asks questions about the deck. Modes: strict, friendly, tricky.
Uses Gemini if available, otherwise mode-specific templates."""
from core.llm import ask_json

SKIP = ("question", "thank", "your phone is", "when ai lies")

PERSONAS = {
    "strict": "You are a strict university professor who asks tough, precise technical questions.",
    "friendly": "You are a friendly, supportive professor who asks clear questions that help students explain their ideas.",
    "tricky": "You are a professor who likes edge cases, hidden assumptions and trade-off questions.",
}
TEMPLATES = {
    "strict": ["Can you explain '{b}' in simple terms?", "What is the main limitation of '{t}'?",
               "Why is '{t}' important? What would go wrong without it?",
               "How would you defend '{b}' if someone disagreed?", "Give a real example where '{t}' applies."],
    "friendly": ["Could you walk us through '{b}' in your own words?", "What do you think is the biggest challenge with '{t}'?",
                 "Why does '{t}' matter, in your view?", "How would you explain '{b}' to a friend?",
                 "Can you share an example of '{t}'?"],
    "tricky": ["What happens in an edge case where '{b}' fails?", "What assumption does '{t}' rely on, and when does it break?",
               "Compare '{t}' with an alternative approach. Why is yours better?",
               "What would you change in '{t}' if resources were limited?", "A reviewer says '{b}' is wrong. How do you respond?"],
}

def _fallback(slides, n, mode):
    templates = TEMPLATES.get(mode, TEMPLATES["strict"])
    body = [s for s in slides if not any(k in s["title"].lower() for k in SKIP)] or slides
    qs = []
    for i, s in enumerate(body):
        b = s["bullets"][0] if s["bullets"] else s["title"]
        qs.append({"slide": s["n"], "question": templates[i % len(templates)].format(b=b, t=s["title"])})
    step = max(1, len(qs) // n)
    return qs[::step][:n]

def run(state):
    n, mode = state.get("num_questions", 5), state.get("mode", "strict")
    deck = "\n".join(f"Slide {s['n']}: {s['title']} | {' ; '.join(s['bullets'])} | Notes: {s['notes']}" for s in state["slides"])
    prompt = (f"{PERSONAS.get(mode, PERSONAS['strict'])} Read this seminar deck and ask {n} questions. "
              'Return ONLY JSON: [{"slide": <number>, "question": "<text>"}]\n\n' + deck)
    qs = ask_json(prompt)
    ok = isinstance(qs, list) and qs and all("question" in q for q in qs)
    state["questions"] = qs[:n] if ok else _fallback(state["slides"], n, mode)
    return f"{len(state['questions'])} {mode} questions ready ({'Gemini' if ok else 'rule-based fallback'})"
