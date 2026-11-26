"""Reads uploaded brand guides and briefs (PDF, Word, text) into plain text."""
import io

from docx import Document
from pypdf import PdfReader

# Keep prompts a sensible size. About 60,000 characters is ~15,000 tokens.
MAX_CHARS = 60_000


def read_file(name: str, data: bytes) -> str:
    """Turn an uploaded file into plain text."""
    lower = name.lower()
    if lower.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(data))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    elif lower.endswith(".docx"):
        doc = Document(io.BytesIO(data))
        text = "\n".join(p.text for p in doc.paragraphs)
    else:  # .txt, .md and anything else text-like
        text = data.decode("utf-8", errors="ignore")
    return text.strip()[:MAX_CHARS]


def read_uploads(files) -> str:
    """Combine several uploaded files into one block of text, labelled by file name."""
    parts = []
    for f in files or []:
        text = read_file(f.name, f.getvalue())
        if text:
            parts.append(f"=== {f.name} ===\n{text}")
    return "\n\n".join(parts)[:MAX_CHARS]
