from __future__ import annotations

from pathlib import Path

from docx import Document
from pptx import Presentation
from pypdf import PdfReader

SUPPORTED_FILE_EXTENSIONS = {
    ".bicep",
    ".cfg",
    ".docx",
    ".ini",
    ".json",
    ".md",
    ".pdf",
    ".pptx",
    ".py",
    ".sh",
    ".tf",
    ".txt",
    ".yaml",
    ".yml",
}


def list_supported_files(root: Path) -> list[Path]:
    return sorted(
        [
            path
            for path in root.rglob("*")
            if path.is_file() and path.suffix.lower() in SUPPORTED_FILE_EXTENSIONS
        ]
    )


def read_document_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if suffix == ".docx":
        document = Document(str(path))
        return "\n".join(paragraph.text for paragraph in document.paragraphs)
    if suffix == ".pptx":
        presentation = Presentation(str(path))
        lines: list[str] = []
        for slide in presentation.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text:
                    lines.append(shape.text)
        return "\n".join(lines)
    return path.read_text(encoding="utf-8", errors="ignore")
