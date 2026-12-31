"""Voice Agent: turns recorded answers into text. A typed answer, if present, is used for scoring;
the recording is always analysed for pace and filler words."""
from seminar_coach import speech

def run(state):
    audio = state.get("audio") or [None] * len(state["answers"])
    state["voice_stats"], state["voice_warnings"] = [None] * len(audio), []
    done = 0
    for i, wav in enumerate(audio):
        if not wav:
            continue
        try:
            text = speech.transcribe(wav)
            secs = speech.wav_seconds(wav)
        except Exception as e:
            state["voice_warnings"].append(f"Q{i + 1}: could not transcribe ({e})")
            continue
        state["voice_stats"][i] = {"transcript": text, **speech.analyse(text, secs)}
        if not str(state["answers"][i]).strip():
            state["answers"][i] = text
        done += 1
    if not any(audio):
        return "No voice answers"
    return f"{done} voice answer(s) transcribed" + (f", {len(state['voice_warnings'])} failed" if state["voice_warnings"] else "")
