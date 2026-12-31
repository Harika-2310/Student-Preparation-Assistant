"""Read slides from a .pptx (titles, bullets, speaker notes) or from a text-based .pdf (one page = one slide)."""

def extract_slides(path):
    if path.lower().endswith(".pdf"):
        return _from_pdf(path)
    return _from_pptx(path)

def _from_pptx(path):
    from pptx import Presentation
    slides = []
    for i, slide in enumerate(Presentation(path).slides, start=1):
        texts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for p in shape.text_frame.paragraphs:
                    t = "".join(r.text for r in p.runs).strip()
                    if t:
                        texts.append(t)
        notes = slide.notes_slide.notes_text_frame.text.strip() if slide.has_notes_slide else ""
        slides.append({"n": i, "title": texts[0] if texts else f"Slide {i}", "bullets": texts[1:], "notes": notes})
    return slides

def _from_pdf(path):
    from pypdf import PdfReader
    slides = []
    for i, page in enumerate(PdfReader(path).pages, start=1):
        lines = [l.strip() for l in (page.extract_text() or "").splitlines() if l.strip()]
        slides.append({"n": i, "title": lines[0] if lines else f"Page {i}", "bullets": lines[1:12], "notes": ""})
    if not any(s["bullets"] for s in slides):
        raise ValueError("No readable text found in this PDF. It may be scanned images. "
                         "Use a .pptx file or a PDF exported with selectable text.")
    return slides
