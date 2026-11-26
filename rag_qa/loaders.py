"""Load PDF, Word, TXT, Markdown and HTML files into LangChain Documents."""
import hashlib
import re
from html.parser import HTMLParser
from pathlib import Path

import docx
from docx.table import Table
from docx.text.paragraph import Paragraph
from langchain_core.documents import Document
from pypdf import PdfReader

from .config import SUPPORTED_EXTENSIONS

DOC_TYPE = {".pdf": "PDF", ".docx": "Word", ".txt": "TXT", ".md": "Markdown",
            ".html": "HTML", ".htm": "HTML"}


class _HTMLText(HTMLParser):
    """Collects visible text, skipping script/style blocks."""

    def __init__(self):
        super().__init__()
        self.parts, self._skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1
        elif tag in ("p", "br", "li", "h1", "h2", "h3", "h4", "tr", "div"):
            self.parts.append("\n")
        elif tag in ("td", "th"):
            self.parts.append(" | ")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def _clean(text: str) -> str:
    text = text.replace("\x00", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text.strip()


def doc_id_for(path: Path) -> str:
    return "DOC-" + hashlib.md5(path.name.encode()).hexdigest()[:8].upper()


def load_file(path: Path) -> list[Document]:
    """Return one Document per page (PDF) or one per file (other formats)."""
    path = Path(path)
    ext = path.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type: {ext}")
    base = {"source": path.name, "doc_id": doc_id_for(path), "doc_type": DOC_TYPE[ext]}

    if ext == ".pdf":
        pages = PdfReader(str(path)).pages
        return [Document(page_content=_clean(p.extract_text() or ""), metadata={**base, "page": i + 1})
                for i, p in enumerate(pages) if (p.extract_text() or "").strip()]

    if ext == ".docx":
        # Walk the body in document order so tables stay next to the text that
        # introduces them (d.paragraphs + d.tables would push every table to the end).
        d = docx.Document(str(path))
        paras = []
        for block in d.element.body.iterchildren():
            if block.tag.endswith("}p"):
                paras.append(Paragraph(block, d).text)
            elif block.tag.endswith("}tbl"):
                paras.extend(" | ".join(c.text for c in row.cells) for row in Table(block, d).rows)
        text = "\n\n".join(p for p in paras if p.strip())
    elif ext in (".html", ".htm"):
        parser = _HTMLText()
        parser.feed(path.read_text(encoding="utf-8", errors="ignore"))
        text = "".join(parser.parts)
    else:
        text = path.read_text(encoding="utf-8", errors="ignore")

    text = _clean(text)
    return [Document(page_content=text, metadata={**base, "page": 1})] if text else []


def load_directory(directory: Path) -> list[Document]:
    docs = []
    for path in sorted(Path(directory).iterdir()):
        if path.suffix.lower() in SUPPORTED_EXTENSIONS:
            docs.extend(load_file(path))
    return docs
