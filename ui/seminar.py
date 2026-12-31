import os, tempfile
import streamlit as st
from seminar_coach.pipeline import prepare, evaluate

def render():
    st.header("Seminar coach")
    st.caption("A practice professor asks questions about your slides. Answer by typing or speaking, then get a score and a delivery report.")

    st.subheader("Step 1. Upload your slides")
    f = st.file_uploader("PowerPoint (.pptx) or text-based PDF", type=["pptx", "pdf"])
    c1, c2, c3 = st.columns(3)
    target = c1.number_input("Seminar length (minutes)", 5, 30, 10)
    nq = c2.slider("Number of questions", 3, 8, 5)
    mode = c3.selectbox("Professor style", ["strict", "friendly", "tricky"],
                        help="strict: tough questions. friendly: supportive. tricky: edge cases and assumptions.")
    if f and st.button("Ask me questions", type="primary"):
        with tempfile.NamedTemporaryFile(suffix=os.path.splitext(f.name)[1], delete=False) as tmp:
            tmp.write(f.read())
        try:
            sem = prepare(tmp.name, nq, target, mode)
            sem["deck_name"] = f.name
            st.session_state["sem"] = sem
            st.session_state.pop("sem_done", None)
        except (ValueError, RuntimeError) as e:
            st.error(str(e))

    sem = st.session_state.get("sem")
    if not sem:
        st.info("Upload your slides and press **Ask me questions** to begin.")
        return

    st.subheader("Step 2. Answer the questions")
    st.caption("Type your answer, or press the microphone to speak it. If you do both, the typed answer is scored and the recording is used for the delivery report.")
    answers, audio = [], []
    for i, q in enumerate(sem["questions"], 1):
        with st.container(border=True):
            st.markdown(f"**Question {i}** (slide {q['slide']}): {q['question']}")
            answers.append(st.text_area("Your typed answer", key=f"a{i}", label_visibility="collapsed", placeholder="Type your answer here..."))
            if hasattr(st, "audio_input"):
                rec = st.audio_input("Or record your answer", key=f"au{i}")
                audio.append(rec.getvalue() if rec else None)
            else:
                audio.append(None)
    if not hasattr(st, "audio_input"):
        st.info("Voice answers need Streamlit 1.40 or newer: pip install --upgrade streamlit")
    with st.expander("Optional: time spent on each slide (seconds)"):
        secs = [st.number_input(f"Slide {s['n']}: {s['title']}", 0, 600, 0, key=f"t{s['n']}") for s in sem["slides"]]

    st.subheader("Step 3. Get your score")
    if st.button("Score me", type="primary"):
        with st.spinner("Scoring..."):
            sem = evaluate(sem, answers, secs if sum(secs) > 0 else None, audio, save=True)
        st.session_state["sem_done"] = sem
    done = st.session_state.get("sem_done")
    if done:
        st.metric("Practice score", f"{done['final_score']}/100")
        st.caption("Score = 60% answer quality + 40% timing (answer quality only if you did not enter timings). This is a practice aid, not a grade.")
        for r in done["evaluations"]:
            with st.container(border=True):
                st.markdown(f"**Slide {r['slide']}: {r['score']}/10**")
                st.write(r["feedback"] + (f" Expect a follow-up: {r['expect_followup']}" if r["expect_followup"] else ""))
        d = done.get("delivery")
        if d:
            st.subheader("Delivery report")
            c1, c2, c3 = st.columns(3)
            c1.metric("Pace", f"{d['wpm']} wpm", d["pace"], delta_color="off")
            c2.metric("Filler words", d["filler_total"])
            c3.metric("Fillers per 100 words", d["filler_per_100"])
            if d["fillers"]:
                st.write("Fillers used: " + ", ".join(f"{k} x{v}" for k, v in d["fillers"].items()))
            for tip in d["advice"]:
                st.write("- " + tip)
            st.caption("Short answers give rough pace numbers. Some speech tools remove 'um' and 'uh' from transcripts.")
        for w in done.get("voice_warnings", []):
            st.warning(w)
        for note in done["timing_notes"]:
            st.write(note)
        st.success("Saved to your progress history.")
        with st.expander("Agent activity"):
            st.write("\n\n".join(done["log"]))
