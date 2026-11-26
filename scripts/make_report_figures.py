"""Architecture diagrams and evaluation charts used in the report (saved to figures/)."""
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from matplotlib.ticker import MaxNLocator

import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from rag_qa import config  # noqa: E402
FIG = ROOT / "figures"
RES = ROOT / "evaluation" / "results"


def box(ax, x, y, w, h, text, color):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=color, ec="#333", lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=9, wrap=True)


def arrow(ax, x1, y1, x2, y2, label="", dy=0.12):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=14, lw=1.3, color="#333"))
    if label:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + dy, label, ha="center", fontsize=7.5, color="#555")


def architecture():
    fig, ax = plt.subplots(figsize=(13, 6))
    ax.set_xlim(0, 13); ax.set_ylim(0, 6.2); ax.axis("off")
    ing, qry, store, ui = "#DCEBFA", "#E3F4E1", "#FCE9C8", "#EEE2F7"
    ax.text(0.2, 5.85, "A. Ingestion pipeline (offline)", fontsize=11, fontweight="bold")
    steps = [("Documents\nPDF / Word / TXT\nMarkdown / HTML", ing), ("Loaders\npypdf, python-docx,\nHTML parser", ing),
             ("Text splitter\n800 chars, 120 overlap\nreference lists dropped", ing),
             ("Embedding model\nall-MiniLM-L6-v2\n(ONNX, 384-dim)", ing)]
    for i, (t, c) in enumerate(steps):
        box(ax, 0.2 + i * 2.5, 4.4, 2.0, 1.1, t, c)
        if i:
            arrow(ax, 0.2 + i * 2.5 - 0.5, 4.95, 0.2 + i * 2.5, 4.95)
    box(ax, 10.4, 2.6, 2.3, 1.4, "ChromaDB\nvector store\n(cosine, persisted\non disk)", store)
    arrow(ax, 9.7, 4.6, 10.9, 4.0, "vectors +\nmetadata")

    ax.text(0.2, 3.55, "B. Question answering (online)", fontsize=11, fontweight="bold")
    box(ax, 0.2, 2.0, 2.0, 1.1, "User\n(Streamlit UI\nor CLI)", ui)
    box(ax, 2.7, 2.0, 2.0, 1.1, "Embed query\n(same model)", qry)
    box(ax, 5.2, 2.0, 2.2, 1.1, f"Top-{config.TOP_K} search\n(optional doc filter)\n+ threshold ({config.MIN_RELEVANCE})", qry)
    box(ax, 7.9, 2.0, 2.0, 1.1, "Prompt builder\nnumbered context,\ncitations, refusal\n(+ doc opening)", qry)
    arrow(ax, 2.2, 2.55, 2.7, 2.55, "question")
    arrow(ax, 4.7, 2.55, 5.2, 2.55)
    arrow(ax, 10.4, 3.35, 6.3, 3.12)
    ax.text(8.2, 3.42, "similar chunks", fontsize=7.5, color="#555")
    arrow(ax, 7.4, 2.55, 7.9, 2.55)
    box(ax, 7.9, 0.3, 2.0, 1.1, "LLM\nLlama 3.2 (Ollama)\n/ OpenAI / extractive", qry)
    arrow(ax, 8.9, 2.0, 8.9, 1.4)
    box(ax, 2.7, 0.3, 4.4, 1.1, "Answer with [n] citations\n+ source passages, file, page, similarity\n"
                                "+ latency  (or \"could not find\" refusal)", ui)
    arrow(ax, 7.9, 0.85, 7.1, 0.85)
    arrow(ax, 2.7, 0.85, 1.2, 2.0)
    plt.title("Figure 7 - System architecture of the RAG Document Q&A System", fontweight="bold")
    plt.savefig(FIG / "fig7_architecture.png", dpi=160, bbox_inches="tight")
    plt.close()


def dfd_level0():
    fig, ax = plt.subplots(figsize=(11, 4.2))
    ax.set_xlim(0, 11); ax.set_ylim(0, 4.2); ax.axis("off")
    box(ax, 0.2, 2.6, 2.2, 1.0, "Employee / User", "#EEE2F7")
    box(ax, 0.2, 0.4, 2.2, 1.0, "Document owner\n(HR, IT, Finance)", "#EEE2F7")
    ax.add_patch(plt.Circle((5.5, 2.1), 1.35, fc="#E3F4E1", ec="#333", lw=1.4))
    ax.text(5.5, 2.1, "0\nRAG Document\nQ&A System", ha="center", va="center", fontsize=10, fontweight="bold")
    box(ax, 8.6, 2.6, 2.2, 1.0, "D1 Vector store\n(ChromaDB)", "#FCE9C8")
    box(ax, 8.6, 0.4, 2.2, 1.0, "External LLM\n(Ollama / OpenAI)", "#DCEBFA")
    arrow(ax, 2.4, 3.25, 4.25, 2.65, "question", dy=0.3)
    arrow(ax, 4.3, 2.4, 2.4, 2.9, "answer + sources", dy=-0.35)
    arrow(ax, 2.4, 0.9, 4.3, 1.55, "policy documents", dy=-0.4)
    arrow(ax, 6.8, 2.6, 8.6, 3.2, "chunks + vectors", dy=0.3)
    arrow(ax, 8.6, 2.9, 6.85, 2.25, "top-k chunks", dy=-0.4)
    arrow(ax, 6.8, 1.6, 8.6, 1.05, "prompt", dy=0.25)
    arrow(ax, 8.6, 0.7, 6.6, 1.2, "generated text", dy=-0.4)
    plt.title("Figure 8 - Data Flow Diagram, Level 0 (context diagram)", fontweight="bold")
    plt.savefig(FIG / "fig8_dfd_level0.png", dpi=160, bbox_inches="tight")
    plt.close()


def evaluation_charts():
    res = {b: json.loads((RES / f"results_{b}.json").read_text()) for b in ("ollama", "extractive")}
    metrics = [("hit_at_1", "Hit@1"), ("mrr", "MRR"), ("answer_accuracy", "Answer\naccuracy"),
               ("citation_rate", "Citation\nrate"), ("refusal_accuracy", "Refusal\naccuracy")]
    fig, axes = plt.subplots(1, 2, figsize=(14, 4.6), gridspec_kw={"width_ratios": [1.6, 1]})
    w = 0.38
    for i, (b, color, label) in enumerate([("ollama", "#4C72B0", "Llama 3.2 (RAG)"),
                                           ("extractive", "#DD8452", "Extractive (no LLM)")]):
        vals = [res[b]["summary"][m] for m, _ in metrics]
        bars = axes[0].bar([j + (i - 0.5) * w for j in range(len(metrics))], vals, w, color=color, label=label)
        axes[0].bar_label(bars, fmt="%.2f", fontsize=8, padding=2)
    axes[0].set_xticks(range(len(metrics)), [l for _, l in metrics])
    axes[0].set_ylim(0, 1.15); axes[0].legend(loc="lower right"); axes[0].set_title("Quality metrics (higher is better)")

    rows = [r for r in res["ollama"]["rows"]]
    axes[1].hist([r["retrieval_ms"] for r in rows], bins=range(0, 4000, 100), alpha=.8, label="retrieval", color="#55A868")
    axes[1].hist([r["total_ms"] for r in rows], bins=range(0, 4000, 100), alpha=.8, label="end-to-end (refusals skip the LLM)", color="#4C72B0")
    s = res["ollama"]["summary"]
    axes[1].axvline(s["latency_ms_median"], ls="--", c="k", lw=1)
    axes[1].text(s["latency_ms_median"], axes[1].get_ylim()[1] * .9, f"  median {s['latency_ms_median'] / 1000:.1f} s",
                 fontsize=8)
    axes[1].set_xlabel("milliseconds"); axes[1].set_title("Latency per question (Llama 3.2, local)"); axes[1].legend()
    plt.suptitle("Figure 9 - Evaluation of the system on 29 labelled questions", fontweight="bold", y=1.02)
    plt.tight_layout(); plt.savefig(FIG / "fig9_evaluation.png", dpi=150, bbox_inches="tight"); plt.close()

    # Similarity of the top chunk: answerable vs out-of-scope questions, against the relevance gate.
    rows = res["extractive"]["rows"]
    plt.figure(figsize=(8, 3.6))
    plt.hist([r["top_score"] for r in rows if r["expected_source"]], bins=10, alpha=.8, label="answerable", color="#4C72B0")
    plt.hist([r["top_score"] for r in rows if not r["expected_source"]], bins=6, alpha=.8, label="out of scope", color="#C44E52")
    t = config.MIN_RELEVANCE
    plt.axvline(t, ls="--", c="k"); plt.text(t + 0.005, 2.5, f"threshold {t}", fontsize=8)
    plt.xlabel("cosine similarity of the best retrieved chunk"); plt.ylabel("questions"); plt.legend()
    plt.gca().yaxis.set_major_locator(MaxNLocator(integer=True))
    plt.title("Figure 10 - Best-chunk similarity vs the relevance threshold", fontweight="bold", fontsize=10)
    plt.tight_layout(); plt.savefig(FIG / "fig10_threshold.png", dpi=150, bbox_inches="tight"); plt.close()


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    architecture(); dfd_level0(); evaluation_charts()
    print("figures written to", FIG)
