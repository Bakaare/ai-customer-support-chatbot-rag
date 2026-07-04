from pathlib import Path

import fitz


class TextExtractionError(Exception):
    pass


def extract_text(file_path: Path, content_type: str) -> str:
    suffix = file_path.suffix.lower()
    try:
        if suffix == ".pdf" or content_type == "application/pdf":
            return _extract_pdf_text(file_path)
        if suffix == ".txt" or content_type.startswith("text/"):
            return _extract_txt_text(file_path)
    except Exception as exc:
        raise TextExtractionError(f"Unable to extract text from {file_path.name}") from exc

    raise TextExtractionError("Only PDF and TXT documents are supported")


def _extract_pdf_text(file_path: Path) -> str:
    parts: list[str] = []
    with fitz.open(file_path) as pdf:
        for page_number, page in enumerate(pdf, start=1):
            text = page.get_text("text").strip()
            if text:
                parts.append(f"[Page {page_number}]\n{text}")
    return "\n\n".join(parts).strip()


def _extract_txt_text(file_path: Path) -> str:
    for encoding in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            return file_path.read_text(encoding=encoding).strip()
        except UnicodeDecodeError:
            continue
    raise TextExtractionError("Unable to decode text file")

