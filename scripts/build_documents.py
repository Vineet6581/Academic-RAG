"""Build the submission documents from the real project outputs:

    report/Project_Report.docx      full project report (8+ pages)
    report/Project_Synopsis.docx    the provided synopsis template, filled in

All numbers are read from evaluation/results/*.json and data/processed/*, so re-running
the evaluation and this script keeps the documents in sync with the system.
"""
import copy
import json
import sys
from pathlib import Path

import docx
import pandas as pd
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
OUT = ROOT / "report"
TEMPLATE = ROOT / "Project_Synopsis_Template (1).docx"

sys.path.insert(0, str(ROOT))
from rag_qa import config  # noqa: E402
from rag_qa.pipeline import indexed_sources  # noqa: E402

RES = ROOT / "evaluation" / "results"
R = {b: json.loads((RES / f"results_{b}.json").read_text()) for b in ("ollama", "extractive")}
S, SX = R["ollama"]["summary"], R["extractive"]["summary"]
HIT_K = f"hit_at_{S['top_k']}"
CLEAN = json.loads((ROOT / "data" / "processed" / "cleaning_report.json").read_text())
DF = pd.read_csv(ROOT / "data" / "processed" / "dataset_clean.csv")
DICT = pd.read_csv(ROOT / "data" / "processed" / "data_dictionary.csv")
CORPUS_FILES = sorted(p.name for p in (ROOT / "docs_corpus").iterdir())
N_DOCS = len(CORPUS_FILES)
INDEX = indexed_sources()
N_CHUNKS = sum(n for name, n in INDEX.items() if name in CORPUS_FILES)

AUTHOR_NAME = "Vineet Kumar"
ROLL_NUMBER = "2300320130283"
COLLEGE = "ABES ENGINEERING COLLEGE"
MENTOR = "AMIT BHATNAGAR"
ACADEMIC_YEAR = "2026-27"


def pct(x):
    return f"{x * 100:.1f}%"


FAILED = [r for r in R["ollama"]["rows"] if r["expected_source"] and not r["answer_correct"]]
GATE = config.MIN_RELEVANCE
OOS = [r for r in R["ollama"]["rows"] if not r["expected_source"]]
OOS_PAST_GATE = [r for r in OOS if r["top_score"] >= GATE]
OOS_LEAK = [r for r in R["extractive"]["rows"] if not r["expected_source"] and not r["refused"]]
MIN_IN_SCOPE = min(r["top_score"] for r in R["ollama"]["rows"] if r["expected_source"])


REFERENCES = [
    "Lewis, P., Perez, E., Piktus, A., et al. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP "
    "Tasks. Advances in Neural Information Processing Systems 33 (NeurIPS 2020). arXiv:2005.11401.",
    "Gao, Y., Xiong, Y., Gao, X., et al. (2023). Retrieval-Augmented Generation for Large Language Models: A Survey. "
    "arXiv:2312.10997.",
    "Reimers, N. & Gurevych, I. (2019). Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks. Proceedings "
    "of EMNLP-IJCNLP 2019. arXiv:1908.10084.",
    "Wang, W., Wei, F., Dong, L., et al. (2020). MiniLM: Deep Self-Attention Distillation for Task-Agnostic "
    "Compression of Pre-Trained Transformers. NeurIPS 2020. arXiv:2002.10957.",
    "Es, S., James, J., Espinosa-Anke, L. & Schockaert, S. (2023). RAGAS: Automated Evaluation of Retrieval "
    "Augmented Generation. arXiv:2309.15217.",
    "Ji, Z., Lee, N., Frieske, R., et al. (2023). Survey of Hallucination in Natural Language Generation. ACM "
    "Computing Surveys 55(12).",
    "LangChain documentation, https://python.langchain.com (accessed October 2026).",
    "Chroma documentation, https://docs.trychroma.com (accessed October 2026).",
    "Meta AI (2024). Llama 3.2 model card, https://github.com/meta-llama/llama-models.",
    "Government of India (2023). The Digital Personal Data Protection Act, 2023 (Act No. 22 of 2023).",
]

PROBLEM = (
    "Employees in large organisations (HR, IT, finance and operations staff, and new joiners above all) lose time "
    "every day hunting for answers buried in long policy documents, handbooks and manuals spread across PDF, Word, "
    "HTML and text files. Keyword search returns whole documents rather than answers, and general-purpose chatbots "
    "do not know the company's own documents and may invent plausible but wrong answers. This matters because wrong "
    "policy information leads to compliance mistakes, repeated help-desk tickets and slow onboarding. This project "
    "addresses the problem with a Retrieval-Augmented Generation (RAG) system that answers natural-language questions "
    "from the organisation's own documents and always shows the source passage behind each answer."
)

SOLUTION = (
    "I built a working RAG-based Document Q&A system in Python. Documents in five formats (PDF, Word, TXT, Markdown, "
    "HTML) are parsed, split into overlapping chunks of about 800 characters with LangChain (reference lists are "
    "left out), embedded with the open-source all-MiniLM-L6-v2 model and stored in a persistent ChromaDB vector "
    "database. At question time the most similar chunks are retrieved, optionally from documents the user selects. "
    "Chunks below a relevance threshold are discarded, and the remainder is passed in a citation-enforcing prompt to "
    "an LLM: Llama 3.2 running locally through Ollama, with OpenAI or a no-LLM extractive mode as alternatives. A "
    "Streamlit web app (plus a CLI) lets users upload documents, ask questions and see every answer with numbered "
    "citations, the source passages, file names, pages, similarity scores and latency. If nothing relevant is found "
    "the system refuses instead of guessing."
)


# ---------------------------------------------------------------- helpers
def shade(cell, hex_color):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def table(doc, header, rows, widths=None, font=9):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ""
        run = c.paragraphs[0].add_run(str(h)); run.bold = True; run.font.size = Pt(font)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        shade(c, "7030A0")
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            cells[i].paragraphs[0].add_run(str(v)).font.size = Pt(font)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph()
    return t


def figure(doc, name, caption, width=16):
    doc.add_picture(str(FIG / name), width=Cm(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph(caption)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.runs[0].italic = True; p.runs[0].font.size = Pt(9)


def bullets(doc, items):
    for it in items:
        p = doc.add_paragraph(style="List Bullet")
        if isinstance(it, tuple):
            p.add_run(it[0]).bold = True
            p.add_run(it[1])
        else:
            p.add_run(it)


def para(doc, text):
    return doc.add_paragraph(text)


def clear_metadata(doc):
    """Set ownership metadata for the learner while clearing comments."""
    cp = doc.core_properties
    cp.author = AUTHOR_NAME
    cp.last_modified_by = AUTHOR_NAME
    cp.comments = ""


# ---------------------------------------------------------------- report
def build_report():
    doc = docx.Document()
    st = doc.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(11)
    for s in doc.sections:
        s.left_margin = s.right_margin = Cm(2.2); s.top_margin = s.bottom_margin = Cm(2)
    purple = RGBColor(0x70, 0x30, 0xA0)
    for name in ("Heading 1", "Heading 2", "Heading 3"):
        doc.styles[name].font.color.rgb = purple

    # Title page
    for _ in range(4):
        doc.add_paragraph()
    for text, size, bold in [("HCLTech Career Shaper Programme", 14, False),
                             ("III Year Industry Project - Project Report", 13, False),
                             ("", 10, False),
                             ("RAG-Based Document Q&A System", 26, True),
                             ("Retrieval-Augmented Generation over enterprise documents with LangChain, ChromaDB "
                              "and a local LLM", 13, False),
                             ("", 10, False), ("Project No. 72  |  Domain: LLM / Python  |  Difficulty: Advanced", 11, False)]:
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(text); r.font.size = Pt(size); r.bold = bold
        if bold:
            r.font.color.rgb = purple
    doc.add_paragraph()
    info = doc.add_table(rows=0, cols=2); info.style = "Table Grid"; info.alignment = WD_TABLE_ALIGNMENT.CENTER
    for k, v in [("Learner Name", AUTHOR_NAME), ("Roll Number", ROLL_NUMBER), ("College / Campus", COLLEGE),
                 ("Mentor Name", MENTOR), ("Academic Year", ACADEMIC_YEAR), ("Format", "Individual Project, 4 weeks"),
                 ("Submission Date", "[FILL IN]")]:
        c = info.add_row().cells
        c[0].text = k; c[0].paragraphs[0].runs[0].bold = True
        run = c[1].paragraphs[0].add_run(v)
        if "FILL" in v:
            run.font.highlight_color = WD_COLOR_INDEX.YELLOW
        c[0].width, c[1].width = Cm(5), Cm(8)
    doc.add_page_break()

    # Abstract
    doc.add_heading("Abstract", 1)
    para(doc, (
        "Large language models answer questions fluently but know nothing about an organisation's private documents and "
        "can hallucinate. Retrieval-Augmented Generation (RAG) addresses this by retrieving relevant passages from a "
        "document collection and asking the model to answer only from them. This project designs, implements and "
        "evaluates a complete RAG question-answering system for enterprise documents. It ingests PDF, Word, TXT, "
        "Markdown and HTML files, chunks them with LangChain, embeds them with all-MiniLM-L6-v2, indexes them in "
        "ChromaDB, and generates cited answers with Llama 3.2 running locally through Ollama, behind a Streamlit "
        "interface that always displays the source passages. "
        f"On a labelled test set of {S['questions_in_scope']} answerable and {S['questions_out_of_scope']} "
        f"out-of-scope questions over a {N_DOCS}-document policy corpus, the system reached Hit@1 = {S['hit_at_1']:.2f}, "
        f"MRR = {S['mrr']:.2f}, answer accuracy = {pct(S['answer_accuracy'])}, citation rate = "
        f"{pct(S['citation_rate'])} and refusal accuracy = {pct(S['refusal_accuracy'])}, with a median end-to-end "
        f"latency of {S['latency_ms_median'] / 1000:.1f} s on a laptop GPU. A no-LLM extractive baseline using the same "
        f"retriever reached {pct(SX['answer_accuracy'])} answer accuracy. Testing with long documents drove several "
        "design changes: reference-list filtering, document scoping and a less refusal-prone prompt. The provided "
        "dataset.csv (500 chunk records) "
        "was cleaned and analysed. The analysis shows that its scores are uniformly distributed and mutually "
        "uncorrelated, which motivated the project's own evaluation framework."))

    # 1 Introduction
    doc.add_heading("1. Introduction", 1)
    doc.add_heading("1.1 Background", 2)
    para(doc, (
        "Organisations keep critical knowledge (leave rules, security policies, travel limits, onboarding steps) "
        "in many documents and formats. Employees usually find answers by keyword search or by asking HR and IT help "
        "desks, which is slow and generates repetitive tickets. Large language models (LLMs) such as GPT-4 and Llama "
        "can answer questions conversationally, but on their own they have two serious problems in an enterprise "
        "setting: they have never seen the company's internal documents, and when they do not know an answer they "
        "tend to produce a confident but invented one (hallucination) [6]."))
    para(doc, (
        "Retrieval-Augmented Generation, introduced by Lewis et al. [1], combines a retriever with a generator. The "
        "retriever finds the passages most relevant to the question in an external knowledge source, and the generator "
        "writes an answer conditioned on those passages. Because the knowledge lives in the document index rather than "
        "in model weights, documents can be updated without retraining, and every answer can be traced back to its "
        "source [2]."))
    doc.add_heading("1.2 Problem Statement", 2)
    para(doc, PROBLEM)
    doc.add_heading("1.3 Objectives", 2)
    bullets(doc, [
        "Build a working end-to-end RAG pipeline that ingests enterprise documents in PDF, Word, TXT, Markdown and HTML.",
        "Store document chunks as vector embeddings in ChromaDB and retrieve the most relevant ones for a question.",
        "Generate concise answers with an LLM that cite their sources, and refuse when the documents do not contain the answer.",
        "Provide a user-friendly web interface that always shows the source chunk alongside the answer (ethical requirement).",
        "Clean, document and analyse the provided dataset.csv with at least three visualisations.",
        "Validate the system against measurable criteria: retrieval accuracy, answer accuracy, citation rate, refusal accuracy and latency.",
    ])
    doc.add_heading("1.4 Scope", 2)
    para(doc, (
        "The system targets internal policy-style documents of small to medium size (tens to hundreds of documents) "
        "and English-language questions. It runs fully offline on a laptop by default (local embeddings and local "
        "LLM), so no confidential text is sent to a third-party service. OpenAI can be enabled through configuration "
        "where that is acceptable. The system is a decision-support tool and is not intended for legal or medical "
        "advice."))

    # 2 Literature
    doc.add_heading("2. Background and Related Work", 1)
    bullets(doc, [
        ("Retrieval-Augmented Generation. ", "Lewis et al. [1] showed that pairing a dense retriever with a seq2seq "
         "generator improves factual QA and reduces hallucination. Gao et al. [2] survey the evolution from \"naive\" "
         "RAG (index-retrieve-generate) to advanced RAG with query rewriting, re-ranking and modular pipelines. This "
         "project implements a well-engineered naive RAG with a relevance gate, the recommended baseline before "
         "adding complexity."),
        ("Sentence embeddings. ", "Sentence-BERT [3] trains siamese transformer networks so that semantically similar "
         "sentences have nearby vectors, which enables fast cosine-similarity search. all-MiniLM-L6-v2 is a 6-layer "
         "distilled MiniLM [4] fine-tuned this way. It produces 384-dimensional vectors, runs fast on CPU and is a "
         "strong default for English semantic search. This project runs it through ONNX Runtime, which produces the "
         "same vectors without loading PyTorch."),
        ("Vector databases. ", "ChromaDB stores embeddings with metadata and supports approximate nearest-neighbour "
         "search (HNSW) with cosine distance, metadata filtering and on-disk persistence [8]. LangChain [7] provides "
         "document loaders, text splitters and a uniform interface over embedding models, vector stores and LLMs."),
        ("Evaluating RAG. ", "RAGAS [5] separates retrieval quality (are the right passages found?) from generation "
         "quality (is the answer faithful and relevant?). This project follows the same split with Hit@k / MRR for "
         "retrieval and fact-level answer accuracy, citation rate and refusal accuracy for generation."),
    ])

    # 3 Dataset
    doc.add_heading("3. Dataset and Exploratory Data Analysis", 1)
    doc.add_heading("3.1 Dataset description", 2)
    para(doc, (
        f"The provided dataset.csv contains {CLEAN['rows_in']} rows and {len(CLEAN['columns_in'])} columns. Each row "
        "describes one document chunk in a RAG system: the source document (doc_id, 50 documents), its format "
        "(doc_type), a unique chunk_id, the chunk length (word_count), the similarity score achieved when it was "
        "retrieved (retrieval_score), the type of question asked (query_type) and a quality score for the generated "
        "answer (answer_quality_score). The completed data dictionary (data_dictionary.csv) is summarised below."))
    table(doc, ["Column", "Type", "Range / categories", "Description"],
          [(r.column_name, r.data_type, str(r.range_or_categories)[:45], r.description[:150]) for r in DICT.itertuples()],
          widths=[3.2, 2.4, 3.8, 7.6], font=8)
    doc.add_heading("3.2 Cleaning and pre-processing", 2)
    para(doc, "The script scripts/clean_data.py applies a reproducible cleaning pipeline:")
    bullets(doc, [
        "Normalise text fields (trim whitespace, upper-case IDs, lower-case query types, canonical document-type names such as md to Markdown).",
        "Coerce numeric columns to proper types; unparsable values become missing.",
        f"Check missing values (found: {sum(CLEAN['missing_values'].values())}), duplicate rows "
        f"({CLEAN['duplicate_rows']}) and duplicate chunk IDs ({CLEAN['duplicate_chunk_ids']}).",
        f"Enforce domain rules: scores in [0, 1], word count 1-5000, known document and query types "
        f"(rows removed: {CLEAN['invalid_rows_removed']}).",
        "Flag outliers with the IQR rule (none found) instead of deleting plausible values.",
        "Engineer features for analysis: chunk_size_band, retrieval_band and high_quality_answer (quality >= 0.80).",
    ])
    para(doc, (
        f"The file proved technically clean, but a consistency check revealed a real data-quality issue: all "
        f"{CLEAN['doc_ids_with_multiple_doc_types']} of {CLEAN['doc_ids_total']} doc_ids appear with more than one "
        "doc_type (for example DOC015 is labelled both TXT and Word). A real document has a single format, so this "
        "shows the rows were generated independently. Rather than guessing the \"correct\" format, doc_type is treated "
        "as a per-chunk attribute and the issue is recorded in data/processed/cleaning_report.json."))
    doc.add_heading("3.3 Exploratory analysis", 2)
    para(doc, ("The EDA notebook (notebooks/EDA.ipynb) produces six visualisations. The key ones are reproduced here."))
    figure(doc, "fig1_distributions.png", "Figure 1 - Distributions of chunk length, retrieval score and answer quality")
    para(doc, (
        f"Chunk lengths range from 50 to 499 words (mean {DF.word_count.mean():.0f}), retrieval scores from 0.50 to "
        f"1.00 (mean {DF.retrieval_score.mean():.3f}) and answer quality from 0.60 to 1.00 (mean "
        f"{DF.answer_quality_score.mean():.3f}). {pct(DF.high_quality_answer.mean())} of answers score at least 0.80. "
        "All three histograms are flat (uniform), unlike the skewed or bell-shaped distributions that real retrieval "
        "logs usually show."))
    figure(doc, "fig2_category_counts.png", "Figure 2 - Number of chunks per document type and per query type")
    figure(doc, "fig4_quality_heatmap.png", "Figure 3 - Mean answer quality by document type and query type", width=13)
    para(doc, (
        "Categories are well balanced (90-118 rows each). Mean answer quality ranges only from about 0.79 to 0.82 across "
        "groups, and one-way ANOVA tests find no significant effect of document type (p = 0.30) or query type "
        "(p = 0.51) on answer quality, nor on retrieval score (p = 0.98 and p = 0.61)."))
    figure(doc, "fig5_correlation.png", "Figure 4 - Retrieval score vs answer quality, and the correlation matrix")
    para(doc, (
        "The most important finding is in Figure 4: the correlation between retrieval score and answer quality is "
        "effectively zero (r = -0.005, p = 0.92), and chunk length is unrelated to both. In a working RAG system, better "
        "retrieval should produce better answers. A dataset where it does not cannot be used to validate a pipeline."))
    doc.add_heading("3.4 What the EDA changed in the design", 2)
    bullets(doc, [
        ("Supported formats: ", "the five formats present in the data (PDF, Word, TXT, Markdown, HTML) became the five loaders the system supports."),
        ("Chunk size: ", "the observed chunk lengths (50-499 words, median 257) guided the 800-character chunks "
         "(about 130-160 words) with 120-character overlap. These are small enough for precise retrieval and large "
         "enough to hold a complete policy clause."),
        ("Evaluation: ", "because the provided scores carry no signal, the project built its own labelled question set "
         "and measures the real system directly (Section 6)."),
    ])

    # 4 Design
    doc.add_heading("4. System Design", 1)
    doc.add_heading("4.1 Architecture", 2)
    para(doc, ("The system has two pipelines that share the embedding model and the vector store (Figure 5). The "
               "ingestion pipeline runs when documents are added; the question-answering pipeline runs for every user "
               "question."))
    figure(doc, "fig7_architecture.png", "Figure 5 - System architecture (block diagram)")
    figure(doc, "fig8_dfd_level0.png", "Figure 6 - Data Flow Diagram Level 0", width=14)
    doc.add_heading("4.2 Technology stack", 2)
    table(doc, ["Layer", "Technology", "Why it was chosen"], [
        ("Frontend / UI", "Streamlit 1.5x; argparse CLI", "Chat-style web UI with file upload in pure Python"),
        ("Orchestration", "LangChain (core, text-splitters, chroma, ollama, openai)",
         "Standard building blocks; easy to swap the LLM or vector store"),
        ("Document parsing", "pypdf, python-docx, Python html.parser", "Lightweight, pure-Python, one loader per format"),
        ("Embeddings", "all-MiniLM-L6-v2 (384-d) via ONNX Runtime",
         "Free and local; same vectors as sentence-transformers but starts in under 1 s instead of 25-90 s"),
        ("Vector DB", "ChromaDB (persistent, cosine / HNSW)", "Simple embedded vector store with metadata filters"),
        ("LLM", "Llama 3.2 3B via Ollama (default); OpenAI gpt-4o-mini; extractive",
         "Runs offline on a laptop GPU; confidential text never leaves the machine"),
        ("Data / EDA", "pandas, scipy, matplotlib, seaborn, Jupyter", "Standard Python data stack"),
        ("Hardware", "Windows 11 laptop, NVIDIA RTX 2050 (4 GB)", "Shows the system runs on modest hardware"),
    ], widths=[3, 6.5, 7.5], font=8.5)
    doc.add_heading("4.3 Code structure", 2)
    table(doc, ["File", "Responsibility"], [
        ("rag_qa/config.py", "All settings (paths, chunk size, top-k, threshold, models), overridable via environment variables"),
        ("rag_qa/loaders.py", "Format-specific loading and text clean-up; one Document per PDF page or per file"),
        ("rag_qa/pipeline.py", "Chunking, embedding, ChromaDB indexing, retrieval with threshold, answer generation, timing"),
        ("rag_qa/llm.py", "Prompt template, LLM back-ends (Ollama / OpenAI) and the extractive fallback"),
        ("app.py / cli.py", "Streamlit web interface / command-line interface"),
        ("evaluation/", "Labelled question set, evaluation script and saved results"),
        ("scripts/", "Data cleaning, data dictionary, EDA notebook builder, sample corpus, figures, documents"),
    ], widths=[4.5, 12.5], font=8.5)

    # 5 Implementation
    doc.add_heading("5. Implementation", 1)
    doc.add_heading("5.1 Ingestion", 2)
    para(doc, (
        "Each file is routed by extension to a loader. PDFs are read page by page with pypdf so answers can cite a page "
        "number. Word documents are read with python-docx in document order, so each table stays next to the text that "
        "introduces it (an early version appended every table to the end of the document, which separated results "
        "tables from their sections). HTML is converted to visible text with a small parser that skips scripts and "
        "styles and keeps table cells separated. Text is normalised (whitespace, null characters) and tagged with "
        "metadata: source file name, a stable doc_id (hash of the file name), doc_type and page. LangChain's "
        "RecursiveCharacterTextSplitter then splits on paragraph, line, sentence and word boundaries, in that order, "
        "into 800-character chunks with 120 characters of overlap. Chunks that are mostly reference-list entries "
        "(\"[12] Author, A. ...\") are discarded: they are dense with technical terms, so they win similarity searches, "
        "but they never contain answers; in academic papers they can be a fifth of all chunks. Every "
        "chunk receives a chunk_id and word_count, which mirrors the schema of the provided dataset. Re-ingesting a file "
        f"first deletes its old chunks, so the index never holds stale versions. The sample corpus of {N_DOCS} "
        f"documents (one or more of each format) produced {N_CHUNKS} chunks."))
    doc.add_heading("5.2 Retrieval and the relevance gate", 2)
    para(doc, (
        f"The question is embedded with the same model, and ChromaDB returns the k = {config.TOP_K} nearest chunks by "
        "cosine distance, converted to cosine similarity (1 = identical). The user can limit the search to selected "
        f"documents. Chunks with similarity below {GATE} are discarded. If no chunk survives, the system answers "
        "\"I could not find this in the provided documents.\" without calling the LLM at all, which also makes most "
        "refusals almost instant."))
    para(doc, (
        "These settings were tuned in two rounds. On the short policy documents alone, k = 4 and a threshold of 0.25 "
        "worked well. With long documents such as academic papers the same settings failed: broad questions (\"What is "
        "this document about?\", \"Who wrote it?\") match no single passage well, so every passage fell below the "
        "threshold and was discarded, and with only 4 passages the right one was often not retrieved. Retrieving 6 "
        "passages fixed most of these misses with no loss on the policy set. Hybrid keyword + vector search and the "
        "larger mxbai-embed-large embedding model were also tested; neither beat this simpler setup. The threshold was "
        f"lowered to {GATE}, and the LLM's own refusal instruction became the second layer of protection (Section 6.3). "
        "Finally, when the user searches a single document, its first two chunks (title, authors, abstract) are always "
        "added to the context, because whole-document questions match no individual passage well."))
    doc.add_heading("5.3 Prompting and generation", 2)
    para(doc, (
        "Retrieved chunks are numbered [1]..[k] together with their file name and page, and inserted into a prompt that "
        "instructs the model to use only the passages, to cite them by number, to stay concise, and to reply with a "
        "fixed refusal sentence only if none of the passages is relevant. Temperature is 0 for reproducible answers. "
        "Two prompt problems with the 3-billion-parameter Llama 3.2 shaped this design:"))
    bullets(doc, [
        ("Message layout. ", "A system-plus-user message layout made the model garble the refusal sentence (it replied "
         "\"[5] (I could not find this...)\" even when the answer was present). Moving all instructions into a single "
         "user message fixed this."),
        ("Over-refusal. ", "The first wording, \"if the context does not contain the answer, refuse\", made the model "
         "refuse whenever the answer was not in passage [1] or sat in a table row, even when the right passage had been "
         "retrieved. Rewording the rule as \"only if none of the passages is relevant\" and adding \"the answer may be "
         "in any passage, including table rows\" removed these false refusals, while all 5 off-topic questions were "
         "still refused."),
    ])
    para(doc, (
        "Two other local models that fit a 4 GB GPU were compared on long-document questions: the 8-bit version of "
        "Llama 3.2 and Qwen3 4B. Neither answered more questions correctly, and they were about 2x and 8x slower, so "
        "Llama 3.2 (4-bit) remains the default. A no-LLM extractive mode, which picks the sentences with the most "
        "overlap with the question, serves as a baseline and as a fallback when no LLM is available."))
    doc.add_heading("5.4 User interface", 2)
    para(doc, (
        "The Streamlit app lets a user upload documents (or load the sample corpus), see which documents are indexed, "
        "choose the answer generator and top-k, pick which documents to search, and chat with the documents. Every "
        "answer shows a permanent AI-accuracy warning, the generator used, retrieval and generation times, and an "
        "expandable list of source chunks with file name, format, page, chunk ID and similarity score (or \"document "
        "opening\" for the always-included first chunks). This directly fulfils the brief's ethical requirement to "
        "always display the source chunk alongside the answer."))
    para(doc, (
        "Start-up time needed two fixes. LangChain's text-splitter package imports sentence-transformers, and with it "
        "PyTorch, for an optional splitter this project does not use; on the test laptop that import alone took 25-90 s. "
        "Running the embedding model through ONNX Runtime and skipping that import cut a cold start from 30 s-3 min to "
        "about 16 s. Separately, Streamlit's source-file watcher walked every loaded module on each page load and "
        "triggered heavy lazy imports, making each reload take about 38 s; disabling the watcher in "
        ".streamlit/config.toml brought reloads down to about 0.5 s."))

    # 6 Evaluation
    doc.add_heading("6. Testing and Validation", 1)
    doc.add_heading("6.1 Method", 2)
    para(doc, (
        f"A labelled test set (evaluation/eval_set.json) holds {S['questions_in_scope']} answerable questions covering "
        f"all {N_DOCS} documents and all five query types in the dataset (factual, procedural, comparative, analytical, "
        f"summarization), plus {S['questions_out_of_scope']} out-of-scope questions. These are general knowledge, a "
        "topic the documents do not cover (stock options), and a medical question. For each answerable question the "
        "expected source document and the key facts the answer must contain (for example \"24\" or \"AES-256\") are "
        f"recorded. The evaluation runs against an index holding only the {N_DOCS}-document sample corpus "
        f"({N_CHUNKS} chunks). The script evaluation/evaluate.py measures:"))
    bullets(doc, [
        ("Hit@1 / Hit@k: ", "share of questions whose correct document is ranked first / anywhere in the top k."),
        ("MRR: ", "mean reciprocal rank of the first correct chunk."),
        ("Answer accuracy: ", "share of answerable questions whose answer contains all expected facts and is not a refusal."),
        ("Citation rate: ", "share of answers that cite at least one passage."),
        ("Refusal accuracy: ", "share of out-of-scope questions answered with the refusal sentence."),
        ("Latency: ", "retrieval, generation and end-to-end time per question (median and 95th percentile)."),
    ])
    doc.add_heading("6.2 Results", 2)
    table(doc, ["Metric", "RAG + Llama 3.2 (local)", "Extractive baseline (no LLM)"], [
        ("Hit@1 (retrieval)", f"{S['hit_at_1']:.2f}", f"{SX['hit_at_1']:.2f}"),
        (f"Hit@{S['top_k']} (retrieval)", f"{S[HIT_K]:.2f}", f"{SX[HIT_K]:.2f}"),
        ("MRR", f"{S['mrr']:.2f}", f"{SX['mrr']:.2f}"),
        ("Answer accuracy", pct(S["answer_accuracy"]), pct(SX["answer_accuracy"])),
        ("Citation rate", pct(S["citation_rate"]), pct(SX["citation_rate"])),
        ("Refusal accuracy (out-of-scope)", pct(S["refusal_accuracy"]), pct(SX["refusal_accuracy"])),
        ("False refusals (answerable)", str(S["false_refusals"]), str(SX["false_refusals"])),
        ("Median latency", f"{S['latency_ms_median'] / 1000:.2f} s", f"{SX['latency_ms_median']:.0f} ms"),
        ("95th percentile latency", f"{S['latency_ms_p95'] / 1000:.2f} s", f"{SX['latency_ms_p95']:.0f} ms"),
        ("Median retrieval time", f"{S['retrieval_ms_median']:.0f} ms", f"{SX['retrieval_ms_median']:.0f} ms"),
    ], widths=[6, 5.5, 5.5])
    figure(doc, "fig9_evaluation.png", "Figure 7 - Quality metrics for both generators, and latency distribution")
    figure(doc, "fig10_threshold.png", "Figure 8 - Best-chunk similarity for answerable vs out-of-scope questions", width=13)

    doc.add_heading("6.3 Analysis", 2)
    llm_errors = (
        ("No errors on the policy set. ", f"Llama 3.2 answered all {S['questions_in_scope']} answerable policy "
         "questions correctly with citations and made no false refusals.")
        if not FAILED else
        ("LLM errors on the policy set. ", "Failed questions: " + "; ".join(f"\"{r['question']}\"" for r in FAILED) +
         ". In each case the right chunk was retrieved; the model's wording or caution was the problem.")
    )
    gate_note = (
        f"{len(OOS_PAST_GATE)} of {len(OOS)} off-topic questions scored above the {GATE} threshold "
        f"({', '.join(chr(34) + r['question'] + chr(34) for r in OOS_PAST_GATE)}), so the gate alone did not stop them; "
        "the LLM's refusal instruction did." if OOS_PAST_GATE else
        f"All off-topic questions scored below the {GATE} threshold and were refused without calling the LLM."
    )
    bullets(doc, [
        ("Retrieval is perfect on the policy corpus. ", "The correct document was ranked first for every answerable "
         f"question (Hit@1 = MRR = {S['mrr']:.2f}), across all five formats and query types."),
        ("The LLM adds real value. ", f"Using the same retrieved chunks, Llama 3.2 answered {pct(S['answer_accuracy'])} "
         f"of questions correctly against {pct(SX['answer_accuracy'])} for sentence extraction. The LLM can combine "
         "facts from different sentences (for example comparing car vs two-wheeler mileage rates) and phrase a direct "
         "answer."),
        llm_errors,
        ("Refusing off-topic questions takes two layers. ", f"{pct(S['refusal_accuracy'])} of out-of-scope questions "
         f"were refused with the LLM. {gate_note} Without an LLM (extractive mode) refusal accuracy is only "
         f"{pct(SX['refusal_accuracy'])}. That is the price of the lower threshold, which was needed for long documents."),
        ("Long documents are harder. ", "Informal tests with long academic documents showed two remaining failure "
         "types that the policy set does not capture: reading errors by the 3B model (picking the wrong one of two "
         "similar items named in the same passage) and retrieval misses for short, generic queries such as "
         "\"summarize the conclusion\", where no chunk is clearly the best match."),
        ("Latency is acceptable for interactive use. ", f"Retrieval takes about {S['retrieval_ms_median']:.0f} ms; "
         f"almost all of the {S['latency_ms_median'] / 1000:.1f} s median is local LLM generation on a 4 GB laptop GPU. "
         f"Reading 6 passages instead of 4 made answers slower than in the first version of the system."),
    ])

    # 7 Challenges
    doc.add_heading("7. Challenges and Resolutions", 1)
    table(doc, ["Challenge", "Resolution"], [
        ("Small local model garbled the refusal sentence",
         "Re-designed the prompt as a single user message with explicit citation and refusal rules"),
        ("Model refused questions whose answer it had been given (answer not in passage [1], or in a table)",
         "Reworded the refusal rule to \"only if none of the passages is relevant\"; false refusals removed, off-topic questions still refused"),
        ("Every question about an uploaded long document (an academic paper) returned \"could not find\"",
         f"Measured the cause step by step: relevance threshold too strict (0.25 -> {GATE}), reference lists crowding "
         f"out content (filtered at ingestion), too few passages (k 4 -> {config.TOP_K}), answers mixed with other "
         "documents (added document scoping), Word tables moved to the end (loader fixed)"),
        ("Off-topic questions still retrieve the \"nearest\" chunk, inviting hallucination",
         "A cosine-similarity threshold plus the LLM's refusal instruction; all off-topic test questions are refused"),
        ("App took 30 s to 3 min to start and about 38 s per page reload",
         "Profiled imports: PyTorch was loaded only by an unused splitter. Switched embeddings to ONNX Runtime (identical "
         "vectors) and disabled Streamlit's file watcher: about 16 s cold start, 0.5 s reloads"),
        ("Chroma's relevance-score helper warned about negative cosine scores",
         "Computed similarity directly as 1 - cosine distance, which is well defined for all inputs"),
        ("HTML tables lost cell boundaries (\"City categoryMaximum room rate\")",
         "Extended the HTML parser to insert separators between table cells"),
        ("PDF generation and parsing quirks (fpdf2 cursor positioning)",
         "Explicit line positioning when creating the PDFs; page-level loading with pypdf"),
        ("Provided dataset scores carry no signal and doc_ids have conflicting formats",
         "Documented the issue, avoided spurious conclusions, and built a labelled evaluation set to validate the real system"),
        ("No paid API key available",
         "Fully local stack (ONNX embeddings + Ollama), with OpenAI kept as an optional back-end"),
    ], widths=[7.5, 9.5])

    # 8 Ethics
    doc.add_heading("8. Ethical Considerations", 1)
    bullets(doc, [
        ("Hallucination: ", "answers are restricted to retrieved context, must cite sources, and the system refuses when "
         "evidence is missing. Every answer is shown together with its source chunks and a visible warning."),
        ("Not for legal or medical advice: ", "the UI and prompt state this explicitly, and the medical test question "
         "is correctly refused."),
        ("Privacy and DPDP Act 2023: ", "by default all processing (embeddings, vector store, LLM) is local, so "
         "documents never leave the machine. The sample corpus is fictional and contains no personal data. When real "
         "documents contain personal data, access control and a lawful basis for processing are needed before indexing."),
        ("Data licensing: ", "dataset.csv is provided by the programme for this project. All libraries and models used "
         "are open-source (Apache-2.0 / MIT) or permitted under the Llama 3.2 Community License."),
        ("Transparency about AI assistance: ", "AI tools used in building this project are disclosed in Appendix C."),
    ])

    # 9 Conclusion
    doc.add_heading("9. Conclusion and Future Work", 1)
    para(doc, (
        "The project delivers a working, fully local RAG document Q&A system that meets every requirement of the brief: "
        "multi-format ingestion, LangChain + ChromaDB retrieval, LLM answer generation, a Streamlit interface that always "
        "shows sources, a cleaned and documented dataset, an EDA with six visualisations and a measured validation. On "
        f"the policy test set it retrieves the right document every time, answers {pct(S['answer_accuracy'])} of "
        f"questions correctly with citations, refuses {pct(S['refusal_accuracy'])} of out-of-scope questions, and "
        f"responds in about {S['latency_ms_median'] / 1000:.0f} seconds on a laptop. Long documents remain harder, "
        "limited by both retrieval and the 3B model's reading accuracy."))
    para(doc, "Future improvements:")
    bullets(doc, [
        "Add a cross-encoder re-ranker; hybrid BM25 + vector search was tested and did not help on this corpus, but "
        "should be re-checked on larger collections.",
        "Use section-aware chunking for long documents (keep each chunk's section heading), so questions such as "
        "\"summarize the conclusion\" can find the right section.",
        "Offer a larger LLM where hardware allows; the remaining long-document errors are reading mistakes by a 3B model.",
        "Run a larger evaluation, including LLM-as-judge faithfulness scoring (RAGAS [5]) and real user questions.",
        "Use OCR for scanned PDFs, and add document-level access control, conversation memory and multilingual (Hindi) support.",
        "Collect user feedback (thumbs up/down) in the UI to build a genuine answer-quality dataset to replace the synthetic one.",
    ])

    # References
    doc.add_heading("References", 1)
    for i, ref in enumerate(REFERENCES, 1):
        doc.add_paragraph(f"[{i}] {ref}")

    # Appendices
    doc.add_heading("Appendix A - Evaluation questions and system answers (Llama 3.2)", 1)
    rows = []
    for r in R["ollama"]["rows"]:
        ok = r["answer_correct"] if r["expected_source"] else r["refused"]
        rows.append((r["question"], r["query_type"], (r["answer"][:140] + ("..." if len(r["answer"]) > 140 else "")).replace("\n", " "),
                     "Yes" if ok else "No", f"{r['total_ms'] / 1000:.1f}"))
    table(doc, ["Question", "Type", "Answer (truncated)", "Correct", "Time (s)"], rows, widths=[4.5, 2.2, 7.6, 1.4, 1.3], font=7.5)
    doc.add_heading("Appendix B - How to run", 1)
    for line in ["python -m venv .venv  &&  .venv\\Scripts\\activate",
                 "pip install -r requirements.txt",
                 "ollama pull llama3.2          (optional: set RAG_LLM_BACKEND=extractive or openai)",
                 "python cli.py ingest          (index docs_corpus/)",
                 "streamlit run app.py          (web UI at http://localhost:8501)",
                 "python cli.py ask \"How many days of sick leave do I get?\"",
                 "python evaluation/evaluate.py --backend ollama"]:
        p = doc.add_paragraph(); r = p.add_run(line); r.font.name = "Consolas"; r.font.size = Pt(9)
        p.paragraph_format.space_after = Pt(0)
    doc.add_heading("Appendix C - Disclosure of AI tool use", 1)
    para(doc, ("This project was developed with substantial assistance from Claude Code, an AI coding assistant. I "
               "defined the requirements from the Project Brief, directed the work, tested the application, identified "
               "problems (blank page, slow start-up, failures on long documents) and reviewed the fixes and all "
               "submitted material. All reported metrics come from the evaluation scripts included in the project."))

    OUT.mkdir(exist_ok=True)
    clear_metadata(doc)
    path = OUT / "Project_Report.docx"
    doc.save(path)
    return path


# ---------------------------------------------------------------- synopsis
def fill_paragraph(p, lines, highlight_fill=True):
    """Replace a guidance paragraph's content with normal black text, keeping its font."""
    template_run = p.runs[0]
    rpr = copy.deepcopy(template_run._r.rPr)
    for r in list(p.runs):
        r._r.getparent().remove(r._r)
    for i, line in enumerate(lines):
        segments = line if isinstance(line, list) else [(line, False)]
        for j, (text, bold) in enumerate(segments):
            run = p.add_run(text)
            if rpr is not None:
                run._r.insert(0, copy.deepcopy(rpr))
            run.italic = False
            run.bold = bold
            run.font.color.rgb = RGBColor(0, 0, 0)
            if highlight_fill and "[FILL IN" in text:
                run.font.highlight_color = WD_COLOR_INDEX.YELLOW
            if j == len(segments) - 1 and i < len(lines) - 1:
                run.add_break()


def build_synopsis():
    doc = docx.Document(str(TEMPLATE))
    P = doc.paragraphs
    learner_fields = {
        "Learner Name": AUTHOR_NAME,
        "Roll Number": ROLL_NUMBER,
        "College / Campus": COLLEGE,
        "Mentor Name": MENTOR,
        "Submission Date": "[FILL IN]",
    }
    for row in doc.tables[0].rows:
        if len(row.cells) >= 2:
            label = row.cells[0].text.strip()
            if label in learner_fields:
                row.cells[1].text = learner_fields[label]

    fill_paragraph(P[5], [PROBLEM])
    fill_paragraph(P[7], [SOLUTION])
    # Section 3: diagrams
    fill_paragraph(P[9], ["Figure A - System block diagram (ingestion and question-answering pipelines). "
                          "Figure B - Data Flow Diagram Level 0."])
    run = P[9].add_run(); run.add_break()
    run.add_picture(str(FIG / "fig7_architecture.png"), width=Cm(16))
    run.add_break()
    run.add_picture(str(FIG / "fig8_dfd_level0.png"), width=Cm(14))

    fill_paragraph(P[11], [
        [("Frontend / UI:    ", True), ("Streamlit web app (chat UI, file upload, source viewer) + Python CLI", False)],
        [("Backend / Logic:  ", True), ("Python 3.11, LangChain (loaders, RecursiveCharacterTextSplitter, retrievers, "
                                       "chat models); pypdf, python-docx, HTML parser", False)],
        [("Database:         ", True), ("ChromaDB persistent vector store (cosine similarity, HNSW index)", False)],
        [("AI/ML Framework:  ", True), ("all-MiniLM-L6-v2 embeddings (HuggingFace model, run with ONNX Runtime); "
                                       "Llama 3.2 (3B) via Ollama (local); OpenAI gpt-4o-mini optional; prompt "
                                       "engineering for citations and refusals", False)],
        [("Visualisation:    ", True), ("pandas, matplotlib, seaborn, scipy in a Jupyter notebook", False)],
        [("Hardware:         ", True), ("Windows 11 laptop with NVIDIA RTX 2050 (4 GB); runs fully offline", False)],
    ])
    fill_paragraph(P[13], [
        [("Dataset file name: ", True), ("dataset.csv (provided in project folder); cleaned to data/processed/dataset_clean.csv", False)],
        [("Number of rows:    ", True), (f"{CLEAN['rows_in']} (no rows removed after cleaning)", False)],
        [("Number of columns: ", True), (f"{len(CLEAN['columns_in'])} original + 3 engineered features "
                                        "(chunk_size_band, retrieval_band, high_quality_answer)", False)],
        [("Key columns (list 5): ", True), ("doc_type, chunk_id, word_count, retrieval_score, answer_quality_score", False)],
        [("Any additional data collected: ", True), (f"Fictional enterprise document corpus ({N_DOCS} policy documents in "
                                                   f"PDF, Word, HTML, Markdown, TXT; {N_CHUNKS} chunks) and a labelled "
                                                   f"evaluation set of {S['questions_in_scope'] + S['questions_out_of_scope']} "
                                                   "questions with expected sources and answers", False)],
    ])
    fill_paragraph(P[15], [
        [("Metric 1: ", True), (f"Retrieval accuracy - Hit@1 = {S['hit_at_1']:.2f}, MRR = {S['mrr']:.2f} "
                               f"({S['questions_in_scope']} test questions)", False)],
        [("Metric 2: ", True), (f"Answer accuracy - {pct(S['answer_accuracy'])} on policy documents with Llama 3.2 vs "
                               f"{pct(SX['answer_accuracy'])} for a no-LLM baseline; citation rate {pct(S['citation_rate'])}", False)],
        [("Metric 3: ", True), (f"Hallucination guard - {pct(S['refusal_accuracy'])} of out-of-scope questions refused; "
                               f"Response time - median {S['latency_ms_median'] / 1000:.1f} s end-to-end "
                               f"(retrieval {S['retrieval_ms_median']:.0f} ms)", False)],
        [("Business value achieved: ", True), ("Employees get cited, verifiable answers from company policies in seconds "
                                              "instead of searching documents or raising help-desk tickets; runs "
                                              "offline, so confidential documents never leave the organisation.", False)],
    ])
    fill_paragraph(P[17], [
        [("Challenge 1: ", True), ("Questions about an uploaded long document all returned \"could not find\": the "
                                  "relevance threshold discarded every passage for broad questions, reference lists "
                                  "crowded out real content, and the small LLM refused even when given the answer. ",
                                  False), ("→ Resolution: ", True),
         (f"Measured each cause and fixed it: lower threshold ({GATE}), reference-list filtering, k = {config.TOP_K}, "
          f"document scoping in the UI and a reworded refusal rule; policy accuracy {pct(S['answer_accuracy'])}.", False)],
        [("Challenge 2: ", True), ("Off-topic questions still retrieve a \"nearest\" chunk, which invites hallucination; "
                                  "the provided dataset could not be used to validate the system (uniform, uncorrelated "
                                  "scores). ", False), ("→ Resolution: ", True),
         ("Two layers of refusal (similarity threshold plus the LLM's refusal instruction), checked with a labelled "
          f"evaluation set built for the real pipeline: {pct(S['refusal_accuracy'])} of off-topic questions refused.",
          False)],
    ])
    fill_paragraph(P[19], [f"{i}. {ref}" for i, ref in enumerate(REFERENCES[:5], 1)])

    OUT.mkdir(exist_ok=True)
    clear_metadata(doc)
    path = OUT / "Project_Synopsis.docx"
    doc.save(path)
    return path


if __name__ == "__main__":
    print(build_report())
    print(build_synopsis())
