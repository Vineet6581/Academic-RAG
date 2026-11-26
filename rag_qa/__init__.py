"""RAG-Based Document Q&A System (HCLTech Career Shaper, Project 72)."""
from . import config  # noqa: F401  (first: sets environment before chromadb is imported)
from .pipeline import answer_question, ingest_path, indexed_sources, retrieve  # noqa: F401
