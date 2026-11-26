"""Build notebooks/EDA.ipynb from the cells below and execute it so outputs and figures are saved."""
from pathlib import Path

import nbformat
from nbconvert.preprocessors import ExecutePreprocessor

ROOT = Path(__file__).resolve().parent.parent
NB = ROOT / "notebooks" / "EDA.ipynb"

md, code = nbformat.v4.new_markdown_cell, nbformat.v4.new_code_cell
cells = [
    md("# Exploratory Data Analysis: RAG Document Corpus (`dataset.csv`)\n"
       "**HCLTech Career Shaper · Project 72 · RAG-Based Document Q&A System**\n\n"
       "This notebook profiles the provided dataset of 500 document chunks. Each row records the source document, "
       "its format, the chunk's length, the similarity score it achieved at retrieval time, the type of query asked "
       "and a quality score for the generated answer.\n\n"
       "**Questions:**\n"
       "1. How are chunk lengths, retrieval scores and answer-quality scores distributed?\n"
       "2. Does document format (PDF, Word, ...) or query type affect retrieval or answer quality?\n"
       "3. Do better-retrieved chunks lead to better answers? Does chunk size matter?"),
    code("import json\nimport pandas as pd\nimport numpy as np\nimport matplotlib.pyplot as plt\n"
         "import seaborn as sns\nfrom scipy import stats\nfrom pathlib import Path\n\n"
         "sns.set_theme(style='whitegrid', palette='deep')\n"
         "FIG = Path('../figures'); FIG.mkdir(exist_ok=True)\n"
         "raw = pd.read_csv('../data/raw/dataset.csv')\n"
         "df = pd.read_csv('../data/processed/dataset_clean.csv')\n"
         "print('raw shape:', raw.shape, '| clean shape:', df.shape)\nraw.head()"),
    md("## 1. Data quality\n`scripts/clean_data.py` trims and normalises text fields, enforces numeric types, removes "
       "duplicates and rows that break domain rules (scores must be in [0, 1], known document and query types), "
       "flags IQR outliers and adds banded features. Its report is shown below."),
    code("report = json.load(open('../data/processed/cleaning_report.json'))\n"
         "{k: v for k, v in report.items() if not k.startswith('columns')}"),
    code("raw.info()\nraw.describe().round(3)"),
    md("**Findings.** The file is technically clean: no missing values, no duplicate rows or chunk IDs, and every "
       "value is within its valid range. One consistency problem stands out: **all 50 `doc_id`s appear with more than "
       "one `doc_type`**. For example, DOC015 is labelled both TXT and Word. In a real corpus one document has one "
       "format, so `doc_type` has to be treated as a per-row attribute. This suggests the rows were generated "
       "independently."),
    code("df.groupby('doc_id')['doc_type'].unique().head(8)"),
    md("## 2. Distributions"),
    code("fig, axes = plt.subplots(1, 3, figsize=(15, 4))\n"
         "for ax, col, color in zip(axes, ['word_count', 'retrieval_score', 'answer_quality_score'],\n"
         "                          ['#4C72B0', '#55A868', '#C44E52']):\n"
         "    sns.histplot(df[col], bins=25, kde=True, ax=ax, color=color)\n"
         "    ax.axvline(df[col].mean(), ls='--', c='k', lw=1, label=f'mean = {df[col].mean():.2f}')\n"
         "    ax.set_title(col.replace('_', ' ').title()); ax.legend()\n"
         "plt.suptitle('Figure 1 - Distribution of numeric features', y=1.03, fontweight='bold')\n"
         "plt.tight_layout(); plt.savefig(FIG / 'fig1_distributions.png', dpi=150, bbox_inches='tight'); plt.show()"),
    md("Chunk lengths span 50-499 words, retrieval scores 0.50-1.00 and answer quality 0.60-1.00. All three are "
       "close to **uniform** (flat histograms) rather than bell-shaped, which is typical of synthetic data. "
       "Mean answer quality is 0.80, and 51% of answers score 0.80 or above."),
    code("fig, axes = plt.subplots(1, 2, figsize=(13, 4))\n"
         "sns.countplot(data=df, y='doc_type', order=df.doc_type.value_counts().index, ax=axes[0])\n"
         "sns.countplot(data=df, y='query_type', order=df.query_type.value_counts().index, ax=axes[1])\n"
         "axes[0].set_title('Chunks per document type'); axes[1].set_title('Chunks per query type')\n"
         "for ax in axes:\n    ax.bar_label(ax.containers[0], padding=3)\n"
         "plt.suptitle('Figure 2 - Category balance', y=1.03, fontweight='bold')\n"
         "plt.tight_layout(); plt.savefig(FIG / 'fig2_category_counts.png', dpi=150, bbox_inches='tight'); plt.show()"),
    md("The classes are well balanced (91-118 rows per document type and 90-118 per query type), so group "
       "comparisons are not biased by group size."),
    md("## 3. Does format or query type matter?"),
    code("fig, axes = plt.subplots(1, 2, figsize=(14, 4.5))\n"
         "sns.boxplot(data=df, x='query_type', y='answer_quality_score', ax=axes[0])\n"
         "sns.boxplot(data=df, x='doc_type', y='retrieval_score', ax=axes[1])\n"
         "axes[0].set_title('Answer quality by query type'); axes[1].set_title('Retrieval score by document type')\n"
         "plt.suptitle('Figure 3 - Group comparisons', y=1.03, fontweight='bold')\n"
         "plt.tight_layout(); plt.savefig(FIG / 'fig3_boxplots.png', dpi=150, bbox_inches='tight'); plt.show()\n\n"
         "for target in ['answer_quality_score', 'retrieval_score']:\n"
         "    for group in ['doc_type', 'query_type']:\n"
         "        p = stats.f_oneway(*[g[target] for _, g in df.groupby(group)]).pvalue\n"
         "        print(f'ANOVA {target:>22} ~ {group:<10} p = {p:.3f}')"),
    code("pivot = df.pivot_table(index='doc_type', columns='query_type', values='answer_quality_score', aggfunc='mean')\n"
         "plt.figure(figsize=(9, 4.5))\n"
         "sns.heatmap(pivot, annot=True, fmt='.3f', cmap='RdYlGn', vmin=0.7, vmax=0.9)\n"
         "plt.title('Figure 4 - Mean answer quality by document type x query type', fontweight='bold')\n"
         "plt.tight_layout(); plt.savefig(FIG / 'fig4_quality_heatmap.png', dpi=150, bbox_inches='tight'); plt.show()"),
    md("Group means differ by at most a few hundredths, and none of the one-way ANOVAs is significant (all p > 0.05). "
       "In this dataset **neither document format nor query type explains retrieval or answer quality**."),
    md("## 4. Does better retrieval lead to better answers?"),
    code("fig, axes = plt.subplots(1, 2, figsize=(14, 4.5))\n"
         "sns.regplot(data=df, x='retrieval_score', y='answer_quality_score', ax=axes[0],\n"
         "            scatter_kws={'alpha': .4, 's': 18}, line_kws={'color': 'red'})\n"
         "r, p = stats.pearsonr(df.retrieval_score, df.answer_quality_score)\n"
         "axes[0].set_title(f'Retrieval vs answer quality (r = {r:.3f}, p = {p:.2f})')\n"
         "sns.heatmap(df[['word_count', 'retrieval_score', 'answer_quality_score']].corr(), annot=True,\n"
         "            fmt='.3f', cmap='coolwarm', vmin=-1, vmax=1, ax=axes[1])\n"
         "axes[1].set_title('Pearson correlation matrix')\n"
         "plt.suptitle('Figure 5 - Relationships between numeric features', y=1.03, fontweight='bold')\n"
         "plt.tight_layout(); plt.savefig(FIG / 'fig5_correlation.png', dpi=150, bbox_inches='tight'); plt.show()"),
    code("order = ['short (<150)', 'medium (150-300)', 'long (>300)']\n"
         "plt.figure(figsize=(8, 4))\n"
         "sns.pointplot(data=df, x='chunk_size_band', y='answer_quality_score', order=order, errorbar=('ci', 95), label='answer quality')\n"
         "sns.pointplot(data=df, x='chunk_size_band', y='retrieval_score', order=order, errorbar=('ci', 95), color='green', label='retrieval score')\n"
         "plt.ylabel('mean score (95% CI)'); plt.legend(loc='center right')\n"
         "plt.title('Figure 6 - Effect of chunk size', fontweight='bold')\n"
         "plt.tight_layout(); plt.savefig(FIG / 'fig6_chunk_size.png', dpi=150, bbox_inches='tight'); plt.show()\n"
         "df.groupby('retrieval_band', observed=True)['answer_quality_score'].agg(['mean', 'count']).round(3)"),
    md("The correlation between retrieval score and answer quality is essentially zero (r = -0.005, p = 0.92), and "
       "chunk size has no measurable effect: the confidence intervals overlap completely.\n\n"
       "## 5. Conclusions and impact on the system design\n"
       "1. **Data quality:** no missing values, duplicates or out-of-range values. The doc_id / doc_type "
       "inconsistency was recorded in the cleaning report rather than \"fixed\" by guessing.\n"
       "2. **No real signal:** the three scores are uniform and unrelated, and categories have no effect. This is "
       "what independently generated synthetic data looks like. A real RAG system should show a positive link "
       "between retrieval relevance and answer quality.\n"
       "3. **Design choices drawn from the data:** chunk lengths of 50-500 words informed the chunk size "
       "(800 characters, about 130-160 words, with 120-character overlap). The five formats in the dataset "
       "(PDF, Word, TXT, Markdown, HTML) are exactly the formats the system's loaders support.\n"
       "4. **Why we built our own evaluation:** because this dataset cannot validate a RAG pipeline, the project "
       "measures the real system on a labelled question set (`evaluation/eval_set.json`). That evaluation reports "
       "Hit@k, MRR, answer accuracy, refusal accuracy and latency; see `evaluation/results/` and the project report."),
]

nb = nbformat.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3",
                                                                   "language": "python"}})
NB.parent.mkdir(exist_ok=True)
ExecutePreprocessor(timeout=300, kernel_name="python3").preprocess(nb, {"metadata": {"path": str(NB.parent)}})
nbformat.write(nb, NB)
print("Wrote and executed", NB)
