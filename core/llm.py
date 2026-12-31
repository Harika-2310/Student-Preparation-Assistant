"""Optional Gemini helper. Returns None when no key is set or the call fails,
so every agent can fall back to simple rules and the demo always runs."""
import json, os, re

try:  # load GEMINI_API_KEY from a .env file if python-dotenv is installed
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

def ask_json(prompt):
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return None
    try:
        from google import genai
        model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")  # change if the name differs
        text = genai.Client(api_key=key).models.generate_content(model=model, contents=prompt).text
        text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
        return json.loads(text)
    except Exception:
        return None


def transcribe_audio(wav_bytes):
    """Verbatim transcript via Gemini (keeps 'um', 'uh'). Returns None if no key or on failure."""
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return None
    try:
        from google import genai
        from google.genai import types
        model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        resp = genai.Client(api_key=key).models.generate_content(
            model=model,
            contents=[types.Part.from_bytes(data=wav_bytes, mime_type="audio/wav"),
                      "Transcribe this audio exactly as spoken, including filler words such as um, uh and like. "
                      "Return only the transcript."])
        return resp.text.strip()
    except Exception:
        return None
