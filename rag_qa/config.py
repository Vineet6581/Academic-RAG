"""Central configuration. Every value can be overridden with an environment variable."""
import os
from pathlib import Path

# Chroma's anonymous usage telemetry makes network calls on start-up; keep the app offline.
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

ROOT = Path(__file__).resolve().parent.parent

CORPUS_DIR = Path(os.getenv("RAG_CORPUS_DIR", ROOT / "docs_corpus"))
CHROMA_DIR = Path(os.getenv("RAG_CHROMA_DIR", ROOT / "chroma_db"))
COLLECTION = os.getenv("RAG_COLLECTION", "enterprise_docs")

# Embeddings run locally through sentence-transformers (no API key needed).
EMBEDDING_MODEL = os.getenv("RAG_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

# Chunking: ~800 characters is roughly 130-160 words, inside the 50-499 word
# range observed in dataset.csv, with overlap so sentences are not cut in half.
CHUNK_SIZE = int(os.getenv("RAG_CHUNK_SIZE", 800))
CHUNK_OVERLAP = int(os.getenv("RAG_CHUNK_OVERLAP", 120))

# 6 rather than 4: on long documents k=4 often missed the passage holding the
# answer; k=6 fixed most of those misses with no loss on the policy evaluation set.
TOP_K = int(os.getenv("RAG_TOP_K", 6))
# Chunks below this cosine similarity are dropped; if nothing survives the system
# refuses without calling the LLM. 0.25 suited short policy documents but threw away
# every passage for broad questions about long documents, so the gate is looser and
# the LLM's own refusal instruction is the second line of defence.
MIN_RELEVANCE = float(os.getenv("RAG_MIN_RELEVANCE", 0.15))

# LLM backend: "ollama" (local, default), "openai", or "extractive" (no LLM).
LLM_BACKEND = os.getenv("RAG_LLM_BACKEND", "ollama")
OLLAMA_MODEL = os.getenv("RAG_OLLAMA_MODEL", "llama3.2")
OPENAI_MODEL = os.getenv("RAG_OPENAI_MODEL", "gpt-4o-mini")

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md", ".html", ".htm"}
