"""Extract text without writing uploads to disk ourselves."""
import io
import zipfile
import pymupdf
from docx import Document

MAX_BYTES = 5 * 1024 * 1024
MAX_TEXT = 60_000

def extract(filename: str, data: bytes) -> str:
    if not data or len(data) > MAX_BYTES:
        raise ValueError("Choose a nonempty file under 5 MB.")
    try:
        if filename.lower().endswith(".pdf") and data.startswith(b"%PDF-"):
            with pymupdf.open(stream=data, filetype="pdf") as doc:
                if doc.needs_pass or len(doc) > 30:
                    raise ValueError("Use an unlocked PDF of at most 30 pages.")
                text = "\n".join(page.get_text(sort=True) for page in doc)
        elif filename.lower().endswith(".docx") and data.startswith(b"PK"):
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                entries = archive.infolist()
                if len(entries) > 1000 or sum(i.file_size for i in entries) > 30 * 1024 * 1024:
                    raise ValueError("DOCX expands beyond the safety limit.")
                if any(i.flag_bits & 1 for i in entries):
                    raise ValueError("Encrypted DOCX is unsupported.")
            doc = Document(io.BytesIO(data))
            text = "\n".join(p.text for p in doc.paragraphs)
            text += "\n" + "\n".join(" | ".join(c.text for c in r.cells) for t in doc.tables for r in t.rows)
        else:
            raise ValueError("Only valid PDF and DOCX files are supported.")
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Unable to read this document. Try exporting a fresh copy.") from exc
    text = text.strip()
    if len(text) < 40:
        raise ValueError("Not enough extractable text. Scanned PDFs need OCR first.")
    if len(text) > MAX_TEXT:
        raise ValueError("Document contains too much text.")
    return text
