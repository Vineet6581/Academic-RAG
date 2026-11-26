"""Write data/processed/data_dictionary.csv describing every column of dataset_clean.csv,
with real types and sample values read from the data."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "processed" / "dataset_clean.csv"

DESCRIPTIONS = {
    "doc_id": ("Identifier of the source document the chunk was taken from (DOC001-DOC050). Several chunks share one "
               "doc_id.", "Original"),
    "doc_type": ("File format of the source document: PDF, Word, TXT, Markdown or HTML. Decides which loader parses "
                 "the file. Note: in this dataset one doc_id can appear with different doc_types.", "Original"),
    "chunk_id": ("Unique identifier of the text chunk (CHK00001-CHK00500). Primary key of the dataset; each chunk is "
                 "stored as one vector in the vector database.", "Original"),
    "word_count": ("Number of words in the chunk (50-499). Measures chunk size, which controls how much context each "
                   "retrieved passage gives the LLM.", "Original"),
    "retrieval_score": ("Similarity score (0.50-1.00) between the user's query embedding and the chunk embedding "
                        "when the chunk was retrieved. Higher means more relevant.", "Original"),
    "query_type": ("Category of the user question that retrieved the chunk: factual, analytical, comparative, "
                   "procedural or summarization.", "Original"),
    "answer_quality_score": ("Quality rating (0.60-1.00) of the answer the LLM generated from the retrieved "
                             "context. Higher means more correct and complete.", "Original"),
    "chunk_size_band": ("Derived: word_count grouped into short (<150), medium (150-300) and long (>300) for EDA.",
                        "Derived"),
    "retrieval_band": ("Derived: retrieval_score grouped into low (<0.70), medium (0.70-0.85) and high (>0.85).",
                       "Derived"),
    "high_quality_answer": ("Derived: True when answer_quality_score >= 0.80, used as a binary success flag.",
                            "Derived"),
}


def main():
    df = pd.read_csv(DATA)
    rows = []
    for col in df.columns:
        s = df[col]
        desc, origin = DESCRIPTIONS[col]
        numeric = pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s)
        rows.append({
            "column_name": col,
            "data_type": "boolean" if pd.api.types.is_bool_dtype(s) else ("integer" if pd.api.types.is_integer_dtype(s)
                         else "float" if numeric else "categorical (string)"),
            "sample_value_1": s.iloc[0], "sample_value_2": s.iloc[1], "sample_value_3": s.iloc[2],
            "nullable": "Yes" if s.isna().any() else "No",
            "unique_values": s.nunique(),
            "range_or_categories": f"{s.min()} - {s.max()}" if numeric or s.nunique() > 20
            else " / ".join(map(str, sorted(s.unique()))),
            "origin": origin,
            "description": desc,
        })
    out = ROOT / "data" / "processed" / "data_dictionary.csv"
    pd.DataFrame(rows).to_csv(out, index=False)
    print(pd.DataFrame(rows)[["column_name", "data_type", "nullable", "unique_values", "range_or_categories"]])


if __name__ == "__main__":
    main()
