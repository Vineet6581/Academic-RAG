"""LLM backends: local Ollama, OpenAI, or a no-LLM extractive fallback."""
import os
import re

from . import config

# A single user message works more reliably than a system + user split for
# small local models such as llama3.2 (3B), which otherwise mangle the refusal phrase.
# The refusal is worded as "only if none of the passages is relevant": the stricter
# "if the context does not contain the answer" made the model refuse whenever the
# answer was not in passage [1] or sat in a table. This wording removed those false
# refusals while off-topic questions were still all refused.
PROMPT = """Use the numbered context passages below to answer the question. The answer may be in any passage, including table rows. Give the answer that the passages support, be concise, do not add outside knowledge, and cite the passages you used like [1] or [2][3]. Only if none of the passages is relevant to the question, reply exactly: "I could not find this in the provided documents."

Context:
{context}

Question: {question}
Answer:"""


def get_chat_model(backend: str | None = None):
    """Return a LangChain chat model, or None for the extractive backend."""
    backend = (backend or config.LLM_BACKEND).lower()
    if backend == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(model=config.OLLAMA_MODEL, temperature=0)
    if backend == "openai":
        if not os.getenv("OPENAI_API_KEY"):
            raise RuntimeError("OPENAI_API_KEY is not set")
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model=config.OPENAI_MODEL, temperature=0)
    if backend == "extractive":
        return None
    raise ValueError(f"Unknown LLM backend: {backend}")


def extractive_answer(question: str, passages: list[str]) -> str:
    """Pick the sentences that share the most terms with the question.

    Used when no LLM is available. It never generates new text, so it cannot hallucinate.
    """
    q_terms = {w for w in re.findall(r"[a-z0-9]+", question.lower()) if len(w) > 2}
    scored = []
    for i, passage in enumerate(passages, 1):
        for sent in re.split(r"(?<=[.!?])\s+|\n+", passage):
            terms = set(re.findall(r"[a-z0-9]+", sent.lower()))
            overlap = len(q_terms & terms)
            if overlap and len(sent.split()) > 3:
                scored.append((overlap, -i, sent.strip(), i))
    if not scored:
        return "I could not find this in the provided documents."
    best = sorted(scored, reverse=True)[:2]
    return " ".join(f"{s} [{i}]" for _, _, s, i in best)
