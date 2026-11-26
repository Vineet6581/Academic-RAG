"""Ingestion (load -> chunk -> embed -> ChromaDB) and question answering (retrieve -> prompt -> LLM)."""
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import config

# langchain_text_splitters eagerly imports sentence_transformers (and with it
# PyTorch, ~25-90 s on Windows) for an optional splitter we never use. When the
# ONNX embedding path is active, mark the package unavailable so it is skipped.
if config.EMBEDDING_MODEL.endswith("all-MiniLM-L6-v2"):
    sys.modules.setdefault("sentence_transformers", None)

from langchain_chroma import Chroma  # noqa: E402
from langchain_core.documents import Document  # noqa: E402
from langchain_core.embeddings import Embeddings  # noqa: E402
from langchain_core.messages import HumanMessage  # noqa: E402
from langchain_text_splitters import RecursiveCharacterTextSplitter  # noqa: E402

from .llm import PROMPT, extractive_answer, get_chat_model
from .loaders import load_directory, load_file

NOT_FOUND = "I could not find this in the provided documents."
OPENING_CHUNKS = 2


@dataclass
class Source:
    rank: int
    source: str
    doc_type: str
    page: int
    chunk_id: str
    score: float
    text: str


@dataclass
class Answer:
    question: str
    answer: str
    sources: list[Source] = field(default_factory=list)
    retrieval_ms: float = 0.0
    generation_ms: float = 0.0
    backend: str = ""

    @property
    def total_ms(self) -> float:
        return self.retrieval_ms + self.generation_ms


class MiniLMEmbeddings(Embeddings):
    """all-MiniLM-L6-v2 run through ONNX Runtime (bundled with ChromaDB).

    Produces the same vectors as sentence-transformers (cosine 1.0) but avoids
    importing PyTorch, which cut app start-up from ~2 minutes to seconds.
    """

    def __init__(self):
        from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2
        self._fn = ONNXMiniLM_L6_V2()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [list(map(float, v)) for v in self._fn(texts)]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]


_embeddings = None


def get_embeddings():
    global _embeddings
    if _embeddings is None:
        if config.EMBEDDING_MODEL.endswith("all-MiniLM-L6-v2"):
            _embeddings = MiniLMEmbeddings()
        else:  # any other sentence-transformers model goes through HuggingFace (needs PyTorch)
            from langchain_huggingface import HuggingFaceEmbeddings
            _embeddings = HuggingFaceEmbeddings(model_name=config.EMBEDDING_MODEL,
                                                encode_kwargs={"normalize_embeddings": True})
    return _embeddings


def get_vectorstore() -> Chroma:
    return Chroma(
        collection_name=config.COLLECTION,
        embedding_function=get_embeddings(),
        persist_directory=str(config.CHROMA_DIR),
        collection_metadata={"hnsw:space": "cosine"},
    )


_REFERENCE_LINE = re.compile(r"^\s*\[\d+\]\s*[A-Z]")


def is_bibliography(text: str) -> bool:
    """True for chunks that are mostly reference-list entries ("[12] Author, A. ...").

    These are dense with technical terms, so they win similarity searches while
    never containing an answer; in academic papers they can be a fifth of all chunks.
    """
    lines = [line for line in text.split("\n") if line.strip()]
    return bool(lines) and sum(bool(_REFERENCE_LINE.match(line)) for line in lines) / len(lines) >= 0.5


def chunk_documents(docs: list[Document]) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.CHUNK_SIZE,
        chunk_overlap=config.CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = [c for c in splitter.split_documents(docs) if not is_bibliography(c.page_content)]
    counters: dict[str, int] = {}
    for chunk in chunks:
        doc_id = chunk.metadata["doc_id"]
        counters[doc_id] = counters.get(doc_id, 0) + 1
        chunk.metadata["chunk_id"] = f"{doc_id}-CHK{counters[doc_id]:04d}"
        chunk.metadata["word_count"] = len(chunk.page_content.split())
        chunk.metadata["embedding_model"] = config.EMBEDDING_MODEL
    return chunks


def ingest_documents(docs: list[Document], store: Chroma | None = None) -> int:
    """Chunk and index documents, replacing any earlier version of the same file."""
    store = store or get_vectorstore()
    chunks = chunk_documents(docs)
    for doc_id in {c.metadata["doc_id"] for c in chunks}:
        store.delete(where={"doc_id": doc_id})
    if chunks:
        store.add_documents(chunks, ids=[c.metadata["chunk_id"] for c in chunks])
    return len(chunks)


def ingest_path(path: Path, store: Chroma | None = None) -> int:
    path = Path(path)
    docs = load_directory(path) if path.is_dir() else load_file(path)
    return ingest_documents(docs, store)


def reset_index():
    store = get_vectorstore()
    store.delete_collection()


def indexed_sources(store: Chroma | None = None) -> dict[str, int]:
    """Map of source file name -> chunk count currently in the index."""
    store = store or get_vectorstore()
    metas = store.get(include=["metadatas"])["metadatas"]
    counts: dict[str, int] = {}
    for m in metas:
        counts[m["source"]] = counts.get(m["source"], 0) + 1
    return dict(sorted(counts.items()))


def _source_filter(documents: list[str] | None) -> dict | None:
    if not documents:
        return None
    return {"source": documents[0]} if len(documents) == 1 else {"source": {"$in": list(documents)}}


def retrieve(question: str, k: int | None = None, store: Chroma | None = None,
             min_relevance: float | None = None, documents: list[str] | None = None) -> list[Source]:
    """Top-k chunks above the relevance threshold, optionally limited to some source files."""
    store = store or get_vectorstore()
    k = k or config.TOP_K
    threshold = config.MIN_RELEVANCE if min_relevance is None else min_relevance
    # Chroma returns cosine distance; convert to cosine similarity (1 = identical).
    hits = [(d, 1 - dist) for d, dist in
            store.similarity_search_with_score(question, k=k, filter=_source_filter(documents))]
    hits = [(d, score) for d, score in hits if score >= threshold]

    # Searching a single document: always include its opening chunks (title,
    # authors, abstract). Whole-document questions such as "what is this about?"
    # match no single passage well, but these chunks are what they need. Two,
    # because the first is often just the title block and the abstract follows.
    if documents and len(documents) == 1:
        doc = store.get(where=_source_filter(documents), include=["documents", "metadatas"])
        order = sorted(range(len(doc["ids"])), key=lambda i: doc["metadatas"][i]["chunk_id"])
        have = {d.metadata["chunk_id"] for d, _ in hits}
        for i in order[:OPENING_CHUNKS]:
            if doc["metadatas"][i]["chunk_id"] not in have:
                hits.append((Document(page_content=doc["documents"][i], metadata=doc["metadatas"][i]), 0.0))

    return [
        Source(rank=i + 1, source=d.metadata["source"], doc_type=d.metadata["doc_type"],
               page=d.metadata.get("page", 1), chunk_id=d.metadata["chunk_id"],
               score=round(score, 4), text=d.page_content)
        for i, (d, score) in enumerate(hits)
    ]


def answer_question(question: str, k: int | None = None, backend: str | None = None,
                    store: Chroma | None = None, documents: list[str] | None = None) -> Answer:
    backend = (backend or config.LLM_BACKEND).lower()
    t0 = time.perf_counter()
    sources = retrieve(question, k=k, store=store, documents=documents)
    t1 = time.perf_counter()

    if not sources:
        return Answer(question, NOT_FOUND, [], (t1 - t0) * 1000, 0.0, backend)

    model = get_chat_model(backend)
    if model is None:
        text = extractive_answer(question, [s.text for s in sources])
    else:
        context = "\n\n".join(f"[{s.rank}] (source: {s.source}, page {s.page})\n{s.text}" for s in sources)
        reply = model.invoke([HumanMessage(PROMPT.format(context=context, question=question))])
        text = reply.content.strip()
    t2 = time.perf_counter()
    return Answer(question, text, sources, (t1 - t0) * 1000, (t2 - t1) * 1000, backend)
