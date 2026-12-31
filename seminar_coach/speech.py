"""Speech helpers: transcription, speaking pace and filler words."""
import io, re, wave
from core.llm import transcribe_audio

FILLER_PATTERNS = {
    "um": r"\bu+m+\b", "uh": r"\bu+h+\b", "you know": r"\byou know\b", "i mean": r"\bi mean\b",
    "kind of": r"\bkind of\b", "sort of": r"\bsort of\b", "basically": r"\bbasically\b",
    "actually": r"\bactually\b", "literally": r"\bliterally\b",
    # 'like' is only counted as a filler when it is not part of common phrases like 'looks like'
    "like": r"(?<!would )(?<!looks )(?<!look )(?<!feels )(?<!feel )(?<!i )(?<!to )\blike\b",
}

def wav_seconds(wav_bytes):
    with wave.open(io.BytesIO(wav_bytes), "rb") as w:
        return w.getnframes() / float(w.getframerate())

def transcribe(wav_bytes):
    """Gemini first (verbatim, keeps 'um'), then free Google Web Speech via SpeechRecognition."""
    text = transcribe_audio(wav_bytes)
    if text:
        return text
    import speech_recognition as sr
    r = sr.Recognizer()
    with sr.AudioFile(io.BytesIO(wav_bytes)) as src:
        audio = r.record(src)
    return r.recognize_google(audio, language="en-IN")

def pace_verdict(wpm):
    if wpm < 100: return "too slow"
    if wpm < 110: return "slightly slow"
    if wpm <= 160: return "good pace"
    if wpm <= 180: return "slightly fast"
    return "too fast"

def analyse(text, seconds):
    low = text.lower()
    words = len(re.findall(r"[A-Za-z']+", text))
    counts = {k: len(re.findall(p, low)) for k, p in FILLER_PATTERNS.items()}
    counts = {k: v for k, v in counts.items() if v}
    total = sum(counts.values())
    wpm = round(words / (seconds / 60), 1) if seconds and seconds > 0 else None
    return {"words": words, "seconds": round(seconds or 0, 1), "wpm": wpm, "pace": pace_verdict(wpm) if wpm else "n/a",
            "fillers": counts, "filler_total": total,
            "filler_per_100": round(total / words * 100, 1) if words else 0.0}
