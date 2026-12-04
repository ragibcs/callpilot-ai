"""Local self-hosted KB document parser & chunker (replaces Dograh external MPS parsing)."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class TextChunk:
    index: int
    content: str
    token_estimate: int


def extract_text_from_file(file_path: str | Path) -> str:
    """Extract UTF-8 text locally from PDF, DOCX, or TXT/MD files without MPS."""
    path = Path(file_path)
    ext = path.suffix.lower()
    if ext in {".txt", ".md", ".csv"}:
        return path.read_text(encoding="utf-8", errors="replace")
    if ext == ".pdf":
        try:
            import fitz  # pymupdf

            doc = fitz.open(str(path))
            return "\n\n".join(page.get_text("text") for page in doc)
        except ImportError as exc:
            raise RuntimeError("Install pymupdf to parse PDF files locally") from exc
    if ext == ".docx":
        try:
            import docx

            doc = docx.Document(str(path))
            return "\n\n".join(p.text for p in doc.paragraphs if p.text.strip())
        except ImportError as exc:
            raise RuntimeError("Install python-docx to parse DOCX files locally") from exc
    raise ValueError(f"Unsupported KB file extension: {ext}")


def chunk_text(text: str, *, max_words: int = 120, overlap_words: int = 20) -> list[TextChunk]:
    """Chunk Bangla/English/Banglish text cleanly without breaking Unicode words."""
    words = text.split()
    if not words:
        return []
    chunks: list[TextChunk] = []
    step = max(1, max_words - overlap_words)
    idx = 0
    for start in range(0, len(words), step):
        slice_words = words[start : start + max_words]
        if not slice_words:
            break
        content = " ".join(slice_words)
        chunks.append(
            TextChunk(index=idx, content=content, token_estimate=int(len(slice_words) * 1.35))
        )
        idx += 1
        if start + max_words >= len(words):
            break
    return chunks
