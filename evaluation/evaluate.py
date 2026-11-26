"""Measure retrieval and answer quality on evaluation/eval_set.json.

Metrics
  Hit@1 / Hit@k   correct source document ranked first / anywhere in the top-k
  MRR             mean reciprocal rank of the first correct chunk
  Answer accuracy all expected key facts appear in the generated answer
  Citation rate   answers that cite at least one passage, e.g. [1]
  Refusal acc.    out-of-scope questions correctly answered with "could not find"
  Latency         retrieval / generation / total time per question

    python evaluation/evaluate.py --backend ollama
    python evaluation/evaluate.py --backend extractive
    python evaluation/evaluate.py --backend ollama --document "My Doc.docx" --questions my_questions.json
"""
import argparse
import json
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from rag_qa import config  # noqa: E402
from rag_qa.pipeline import NOT_FOUND, answer_question, get_vectorstore, retrieve  # noqa: E402


def normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().replace("**", ""))


def is_refusal(text: str) -> bool:
    return "could not find" in text.lower() or "not in the provided" in text.lower()


def run(backend: str, k: int) -> dict:
    items = json.loads((HERE / "eval_set.json").read_text(encoding="utf-8"))
    store = get_vectorstore()
    answer_question("warm-up question about leave", backend=backend, store=store)  # load models first

    rows = []
    for item in items:
        # Rank with no threshold so we can see where the right document lands.
        ranked = retrieve(item["q"], k=k, store=store, min_relevance=-1)
        rank = next((s.rank for s in ranked if s.source == item["source"]), None)
        result = answer_question(item["q"], k=k, backend=backend, store=store)
        ans = normalise(result.answer)
        in_scope = item["source"] is not None
        rows.append({
            "question": item["q"],
            "query_type": item["query_type"],
            "expected_source": item["source"],
            "top_source": ranked[0].source if ranked else None,
            "top_score": ranked[0].score if ranked else None,
            "rank_of_correct": rank,
            "answer": result.answer,
            "answer_correct": all(normalise(e) in ans for e in item["expect"]) and not is_refusal(ans)
            if in_scope else None,
            "refused": is_refusal(result.answer),
            "cited": bool(re.search(r"\[\d+\]", result.answer)),
            "retrieval_ms": round(result.retrieval_ms, 1),
            "generation_ms": round(result.generation_ms, 1),
            "total_ms": round(result.total_ms, 1),
        })

    scoped = [r for r in rows if r["expected_source"]]
    oos = [r for r in rows if not r["expected_source"]]
    totals = sorted(r["total_ms"] for r in rows)
    summary = {
        "backend": backend,
        "llm": config.OLLAMA_MODEL if backend == "ollama" else (config.OPENAI_MODEL if backend == "openai" else "none"),
        "embedding_model": config.EMBEDDING_MODEL,
        "top_k": k,
        "chunk_size": config.CHUNK_SIZE,
        "questions_in_scope": len(scoped),
        "questions_out_of_scope": len(oos),
        "hit_at_1": round(sum(r["rank_of_correct"] == 1 for r in scoped) / len(scoped), 3),
        f"hit_at_{k}": round(sum(r["rank_of_correct"] is not None for r in scoped) / len(scoped), 3),
        "mrr": round(statistics.mean(1 / r["rank_of_correct"] if r["rank_of_correct"] else 0 for r in scoped), 3),
        "answer_accuracy": round(sum(r["answer_correct"] for r in scoped) / len(scoped), 3),
        "citation_rate": round(sum(r["cited"] for r in scoped) / len(scoped), 3),
        "refusal_accuracy": round(sum(r["refused"] for r in oos) / len(oos), 3) if oos else None,
        "false_refusals": sum(r["refused"] for r in scoped),
        "latency_ms_median": round(statistics.median(totals), 1),
        "latency_ms_p95": round(totals[int(0.95 * (len(totals) - 1))], 1),
        "retrieval_ms_median": round(statistics.median(r["retrieval_ms"] for r in rows), 1),
    }
    return {"summary": summary, "rows": rows}


def run_document(backend: str, k: int, document: str, questions: Path) -> dict:
    """Single-document evaluation: a question file in the eval_set format below, search scoped to one indexed file.

    Each item: {"q": ..., "gold": [passage substrings], "expect_any": [answer substrings], "query_type": ...}.

    Hit@k here is chunk-level: a retrieved chunk contains one of the "gold" passages.
    An answer is correct when it mentions any of the "expect_any" facts.
    """
    items = json.loads(Path(questions).read_text(encoding="utf-8"))
    store = get_vectorstore()
    if document not in {m["source"] for m in store.get(include=["metadatas"])["metadatas"]}:
        raise SystemExit(f"'{document}' is not indexed. Run: python cli.py ingest \"<path to {document}>\"")
    answer_question("warm-up", backend=backend, store=store, documents=[document])

    rows = []
    for item in items:
        result = answer_question(item["q"], k=k, backend=backend, store=store, documents=[document])
        ans = normalise(result.answer)
        rows.append({
            "question": item["q"],
            "query_type": item["query_type"],
            "gold_retrieved": any(g in s.text for s in result.sources for g in item["gold"]),
            "answer": result.answer,
            "answer_correct": any(e in ans for e in item["expect_any"]) and not is_refusal(ans),
            "refused": is_refusal(result.answer),
            "total_ms": round(result.total_ms, 1),
        })
    summary = {
        "backend": backend,
        "llm": config.OLLAMA_MODEL if backend == "ollama" else (config.OPENAI_MODEL if backend == "openai" else "none"),
        "document": document,
        "top_k": k,
        "questions": len(rows),
        f"chunk_hit_at_{k}": round(sum(r["gold_retrieved"] for r in rows) / len(rows), 3),
        "answer_accuracy": round(sum(r["answer_correct"] for r in rows) / len(rows), 3),
        "refusals": sum(r["refused"] for r in rows),
        "latency_ms_median": round(statistics.median(r["total_ms"] for r in rows), 1),
    }
    return {"summary": summary, "rows": rows}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend", default=config.LLM_BACKEND, choices=["ollama", "openai", "extractive"])
    parser.add_argument("--k", type=int, default=config.TOP_K)
    parser.add_argument("--document", help="file name of an indexed document to scope the search to")
    parser.add_argument("--questions", help="question file for --document (see run_document)")
    args = parser.parse_args()

    out_dir = HERE / "results"
    out_dir.mkdir(exist_ok=True)
    if args.document:
        if not args.questions:
            parser.error("--document needs --questions")
        out = run_document(args.backend, args.k, args.document, args.questions)
        path = out_dir / f"results_document_{args.backend}.json"
        path.write_text(json.dumps(out, indent=2), encoding="utf-8")
        print(json.dumps(out["summary"], indent=2))
        for r in out["rows"]:
            print("OK " if r["answer_correct"] else "XX ", r["question"][:55], "->", r["answer"][:90].replace("\n", " "))
        return

    out = run(args.backend, args.k)
    path = out_dir / f"results_{args.backend}.json"
    path.write_text(json.dumps(out, indent=2), encoding="utf-8")

    print(json.dumps(out["summary"], indent=2))
    for r in out["rows"]:
        flag = "OK " if (r["answer_correct"] or (r["expected_source"] is None and r["refused"])) else "XX "
        print(flag, r["rank_of_correct"], "|", r["question"][:60], "->", r["answer"][:90].replace("\n", " "))
    print(f"\nSaved {path} ({NOT_FOUND!r} is the refusal phrase)")


if __name__ == "__main__":
    main()
