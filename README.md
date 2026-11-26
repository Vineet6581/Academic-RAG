# RAG-Based Document Q&A System

**Author:** Vineet Kumar  
**Roll Number:** 2300320130283  
**College:** ABES Engineering College  
**Mentor:** Amit Bhatnagar

HCLTech Career Shaper Programme · Project 72 · LLM / Python

Ask questions in plain English about your organisation's documents (PDF, Word, TXT, Markdown, HTML) and get
short answers with numbered citations. The source passages are always shown next to each answer. Everything
runs locally: all-MiniLM-L6-v2 embeddings (through ONNX Runtime), a ChromaDB vector store and Llama 3.2
through Ollama.

## Results

Test set: 24 answerable and 5 off-topic questions over the 6-document sample corpus.

| Metric | RAG + Llama 3.2 | Extractive baseline (no LLM) |
|---|---|---|
| Hit@1 / MRR (retrieval) | 1.00 / 1.00 | 1.00 / 1.00 |
| Answer accuracy | 100% | 83.3% |
| Citation rate | 100% | 100% |
| Refusal accuracy (off-topic questions) | 100% | 80% |
| Median end-to-end latency | 2.0 s | 28 ms |

```bash
python evaluation/evaluate.py --backend ollama
python evaluation/evaluate.py --backend extractive
```

Results are saved to `evaluation/results/`. Long documents such as academic papers are harder than these short
policy files: the 3B model sometimes picks the wrong one of two similar items named in the same passage, and
short, generic questions ("summarize the conclusion") can miss the right section. To test your own document, index
it and run `evaluate.py --document "<file name>" --questions <your_questions.json>` (format in
`evaluate.py`, `run_document`).

## Setting up from the submitted files

The portal takes individual files, so the code arrives without its folders. Put the files back like this first
(the five `rag_qa` files must sit in a folder called `rag_qa`, or the imports fail):

```
project/
├── app.py  cli.py  requirements.txt  README.md
├── rag_qa/       __init__.py  config.py  llm.py  loaders.py  pipeline.py
├── evaluation/   evaluate.py  eval_set.json
└── scripts/      make_sample_docs.py  clean_data.py
```

Then create the sample documents with `python scripts/make_sample_docs.py` and follow the quick start below. Start
the app with `streamlit run app.py --server.fileWatcherType none`. Without that flag, every page load can take
about 40 seconds, because the full project normally sets it in `.streamlit/config.toml`.

## Quick start

```bash
python -m venv .venv
.venv\Scripts\activate                 # Windows  (source .venv/bin/activate on Linux/macOS)
pip install -r requirements.txt
ollama pull llama3.2                   # optional; otherwise use the "extractive" or "openai" generator

python cli.py ingest                   # index the sample corpus in docs_corpus/
streamlit run app.py                   # web UI -> http://localhost:8501
python cli.py ask "How many days of sick leave do I get?"
```

The first start takes about 15 seconds to load the libraries; after that, page loads take under a second. The
first question also waits a few seconds while Ollama loads the model.

## Using the app

- **Upload** files in the sidebar and click **Index uploaded files**, or click **Load sample corpus**.
- **Search in:** pick one or more documents to restrict answers to them. This matters as soon as you mix
  unrelated documents. With exactly one document selected, its opening (title, authors, abstract) is always given
  to the model, so questions like "What is this paper about?" work.
- **Sources** under each answer show the passages used, with file, page and similarity score.
- If nothing relevant is found, the app says "I could not find this in the provided documents." instead of
  guessing.

## Configuration

Settings live in `rag_qa/config.py`, and every one can be overridden with an environment variable:

| Variable | Default | Meaning |
|---|---|---|
| `RAG_LLM_BACKEND` | `ollama` | `ollama`, `openai` (needs `OPENAI_API_KEY`) or `extractive` |
| `RAG_OLLAMA_MODEL` | `llama3.2` | any model pulled into Ollama |
| `RAG_TOP_K` | `6` | passages retrieved per question |
| `RAG_MIN_RELEVANCE` | `0.15` | cosine similarity below which passages are dropped |
| `RAG_CHUNK_SIZE` / `RAG_CHUNK_OVERLAP` | `800` / `120` | characters per chunk / overlap |

`.streamlit/config.toml` disables Streamlit's file watcher (it made every page load take about 38 s), so
**restart the app after editing code**.

## Design notes

- **Embeddings run through ONNX Runtime**, not sentence-transformers: identical vectors, but PyTorch is never
  loaded, which cut startup from 30 s–3 min to about 15 s.
- **Reference lists are skipped at ingestion.** They are dense with technical terms, so they win similarity
  searches, but they never contain answers.
- **Word tables stay in document order**, next to the text that introduces them.
- **The prompt only refuses when no passage is relevant.** The stricter "if the context doesn't contain the
  answer" made the 3B model refuse answers it had been given.
- Tested and not adopted: hybrid BM25 + vector search, the larger `mxbai-embed-large` embeddings, Llama 3.2 8-bit
  and Qwen3 4B. None improved accuracy, and the alternative LLMs were 2–8× slower.

## Project layout

```
app.py                      Streamlit web app (upload, document filter, chat, source viewer)
cli.py                      ingest / ask / list / reset from the terminal
.streamlit/config.toml      Streamlit settings (file watcher off)
rag_qa/                     the RAG package
  config.py                 settings
  loaders.py                PDF, Word, TXT, Markdown, HTML loaders
  pipeline.py               chunk -> embed -> ChromaDB; retrieve -> threshold -> prompt -> LLM
  llm.py                    prompt, Ollama / OpenAI back-ends, extractive fallback
docs_corpus/                sample enterprise documents (fictional company, all 5 formats)
data/raw/                   dataset.csv and data-dictionary template as provided
data/processed/             dataset_clean.csv, data_dictionary.csv (completed), cleaning_report.json
notebooks/EDA.ipynb         exploratory analysis with 6 visualisations (executed)
figures/                    EDA charts, architecture diagram, DFD level 0, evaluation charts
evaluation/                 eval_set.json, evaluate.py, results/
report/                     Project_Report.docx, Project_Synopsis.docx (filled template)
scripts/                    reproducible builders for every artefact above
```

## Rebuilding every artefact

```bash
python scripts/make_sample_docs.py      # sample corpus
python scripts/clean_data.py            # cleaned dataset + cleaning report
python scripts/make_data_dictionary.py  # completed data dictionary
python scripts/build_eda_notebook.py    # executes notebooks/EDA.ipynb, writes figures 1-6
python cli.py reset && python cli.py ingest
python evaluation/evaluate.py --backend ollama
python evaluation/evaluate.py --backend extractive
python scripts/make_report_figures.py   # figures 7-10
python scripts/build_documents.py       # report + synopsis (numbers read from the results)
```

## Deliverables checklist (from the Project Brief)

- [x] Working prototype: `app.py`, `cli.py`, `rag_qa/`
- [x] Project report, at least 8 pages: `report/Project_Report.docx`
- [x] EDA notebook with 3+ visualisations: `notebooks/EDA.ipynb` (6 figures)
- [x] dataset.csv cleaned and pre-processed: `data/processed/dataset_clean.csv`
- [x] data_dictionary.csv with every column described: `data/processed/data_dictionary.csv`
- [ ] Demo video (1-2 min) or live demo: record it with the script below
- [ ] Signed Ethical Compliance Declaration: section 9 of `report/Project_Synopsis.docx`
- [ ] Fill in your name, roll number, college, mentor and date (highlighted yellow in both documents), and
      rename the synopsis to `Project_Synopsis_[YourName]_[RollNo].docx`

## Demo video script (about 90 seconds)

1. (10 s) Problem: employees waste time searching policy documents, and chatbots hallucinate.
2. (15 s) `streamlit run app.py`, click **Load sample corpus** and show the 6 documents in 5 formats.
3. (20 s) Ask *"How many unused annual leave days can be carried forward?"*, then open **Sources** to show the
   PDF chunk, page and similarity score behind the "[1]" citation.
4. (15 s) Ask a comparative question: *"How is the reimbursement rate for a personal car different from a two-wheeler?"*
5. (10 s) Ask an off-topic question, *"What is the capital of France?"*, and show the refusal.
6. (20 s) Upload a longer report of your own, select it under **Search in**, and ask what it is about and who
   wrote it. Close with the results table above.

## Ethics

RAG systems can still be wrong. Answers are limited to the retrieved context and must cite it, unsupported
questions are refused, and every answer is shown with its source chunks and a warning. This tool is not for
legal or medical advice without expert review. By default no document text leaves the machine.
