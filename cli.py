"""Command-line entry point.

    python cli.py ingest [path]        index a file or folder (default: docs_corpus/)
    python cli.py ask "question"       answer a question with cited sources
    python cli.py list                 show indexed documents
    python cli.py reset                clear the vector store
"""
import argparse
import sys

from rag_qa import config
from rag_qa.pipeline import answer_question, indexed_sources, ingest_path, reset_index


def main():
    parser = argparse.ArgumentParser(description="RAG Document Q&A")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_ingest = sub.add_parser("ingest")
    p_ingest.add_argument("path", nargs="?", default=str(config.CORPUS_DIR))
    p_ask = sub.add_parser("ask")
    p_ask.add_argument("question")
    p_ask.add_argument("--k", type=int, default=config.TOP_K)
    p_ask.add_argument("--backend", default=config.LLM_BACKEND, choices=["ollama", "openai", "extractive"])
    sub.add_parser("list")
    sub.add_parser("reset")
    args = parser.parse_args()

    if args.cmd == "ingest":
        print(f"Indexed {ingest_path(args.path)} chunks from {args.path}")
    elif args.cmd == "ask":
        result = answer_question(args.question, k=args.k, backend=args.backend)
        print(f"\nAnswer ({result.backend}, {result.total_ms:.0f} ms):\n{result.answer}\n")
        print("Sources:")
        for s in result.sources:
            print(f"  [{s.rank}] {s.source} p.{s.page} ({s.chunk_id}) score={s.score}")
            print("      " + s.text[:200].replace("\n", " ") + "...")
    elif args.cmd == "list":
        for name, n in indexed_sources().items():
            print(f"{n:4d} chunks  {name}")
    elif args.cmd == "reset":
        reset_index()
        print("Vector store cleared.")


if __name__ == "__main__":
    sys.exit(main())
