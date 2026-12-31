import io, math, os, struct, tempfile, wave, subprocess, glob
from seminar_coach.pipeline import prepare, evaluate
from seminar_coach import speech
from core import history

PPTX = "sample/Federated_Learning_Seminar.pptx"
print("== 1. Professor modes (first question each)")
for m in ("strict", "friendly", "tricky"):
    st = prepare(PPTX, 3, mode=m); print(f"  {m:9}", st["questions"][0]["question"])

print("== 2. PDF support")
out = tempfile.mkdtemp()
subprocess.run(["python", "/mnt/skills/public/pptx/scripts/office/soffice.py", "--headless", "--convert-to", "pdf", "--outdir", out, PPTX],
               capture_output=True)
pdfs = glob.glob(out + "/*.pdf")
st = prepare(pdfs[0], 3)
print("  pages:", len(st["slides"]), "| titles:", [s["title"] for s in st["slides"][:4]])
print("  ", st["log"][0], "|", st["log"][1])

print("== 3. Voice + delivery (transcribe replaced by fake transcripts; WAV durations are real)")
def make_wav(sec):
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
        w.writeframes(b"".join(struct.pack("<h", int(3000 * math.sin(i / 20))) for i in range(int(16000 * sec))))
    return b.getvalue()
transcripts = iter(["So um federated learning is basically like when the phone trains the model and um the server averages the weights you know",
                    "The server sends the model to the devices and each device trains locally on its own data then returns only the updates"])
speech.transcribe = lambda wav: next(transcripts)
st = prepare(PPTX, 3, mode="friendly")
st = evaluate(st, ["", "", "typed answer about federated averaging of model weights on devices"], audio=[make_wav(6), make_wav(7), None])
print("  ", "\n   ".join(st["log"][2:]))
print("   per-answer:", [(s["wpm"], s["filler_total"], s["pace"]) if s else None for s in st["voice_stats"]])
print("   delivery:", st["delivery"])
print("   answers used:", [a[:30] for a in st["answers"]])

print("== 4. History")
db = os.path.join(tempfile.mkdtemp(), "h.db")
evaluate(st, st["answers"], save=True, db_path=db); evaluate(st, st["answers"], save=True, db_path=db)
rows = history.load_sessions(db); print("  saved sessions:", len(rows), "| first row:", {k: rows[0][k] for k in ("deck", "mode", "final", "wpm", "fillers")})
