"""
Document parsing utilities for PDF, DOCX, and TXT files.
Returns a list of (text, page_number) tuples.
"""
import io
import math
from typing import BinaryIO


def parse_pdf(file_bytes: bytes) -> list[tuple[str, int]]:
    """Parse PDF bytes → list of (page_text, page_number) 1-indexed."""
    import fitz  # PyMuPDF

    pages: list[tuple[str, int]] = []
    with fitz.open(stream=file_bytes, filetype="pdf") as doc:
        for page_num, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            if text:
                pages.append((text, page_num))
    return pages


def parse_docx(file_bytes: bytes) -> list[tuple[str, int]]:
    """Parse DOCX bytes → list of (section_text, approx_section_number)."""
    from docx import Document

    doc = Document(io.BytesIO(file_bytes))
    full_text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    return _split_into_sections(full_text)


def parse_txt(file_bytes: bytes) -> list[tuple[str, int]]:
    """Parse TXT bytes → list of (section_text, approx_section_number)."""
    text = file_bytes.decode("utf-8", errors="replace")
    return _split_into_sections(text)


def _split_into_sections(text: str, chars_per_section: int = 3000) -> list[tuple[str, int]]:
    """Split a long string into approximate sections of ~chars_per_section chars."""
    sections: list[tuple[str, int]] = []
    total = len(text)
    num_sections = max(1, math.ceil(total / chars_per_section))
    section_size = math.ceil(total / num_sections)
    for i in range(num_sections):
        chunk = text[i * section_size : (i + 1) * section_size].strip()
        if chunk:
            sections.append((chunk, i + 1))
    return sections


def parse_file(filename: str, file_bytes: bytes) -> list[tuple[str, int]]:
    """Dispatch to the right parser based on file extension."""
    lower = filename.lower()
    if lower.endswith(".pdf"):
        return parse_pdf(file_bytes)
    elif lower.endswith(".docx"):
        return parse_docx(file_bytes)
    elif lower.endswith(".txt"):
        return parse_txt(file_bytes)
    else:
        raise ValueError(f"Unsupported file type: {filename}")
