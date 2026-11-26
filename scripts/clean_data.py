"""Clean and pre-process the provided dataset.csv.

Input : data/raw/dataset.csv          (as supplied in the project folder)
Output: data/processed/dataset_clean.csv
        data/processed/cleaning_report.json
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "dataset.csv"
OUT_DIR = ROOT / "data" / "processed"

VALID_DOC_TYPES = {"PDF", "Word", "TXT", "Markdown", "HTML"}
VALID_QUERY_TYPES = {"factual", "analytical", "comparative", "procedural", "summarization"}


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    report = {"rows_in": len(df), "columns_in": list(df.columns)}

    # 1. Normalise text columns: trim whitespace and fix casing.
    df.columns = [c.strip().lower() for c in df.columns]
    for col in ("doc_id", "doc_type", "chunk_id", "query_type"):
        df[col] = df[col].astype("string").str.strip()
    df["doc_id"] = df["doc_id"].str.upper()
    df["chunk_id"] = df["chunk_id"].str.upper()
    df["query_type"] = df["query_type"].str.lower()
    doc_type_map = {t.lower(): t for t in VALID_DOC_TYPES} | {"md": "Markdown", "docx": "Word", "htm": "HTML"}
    df["doc_type"] = df["doc_type"].str.lower().map(doc_type_map).fillna(df["doc_type"])

    # 2. Enforce numeric types; anything unparsable becomes NaN.
    df["word_count"] = pd.to_numeric(df["word_count"], errors="coerce").astype("Int64")
    for col in ("retrieval_score", "answer_quality_score"):
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # 3. Missing values and duplicates.
    report["missing_values"] = {k: int(v) for k, v in df.isna().sum().items()}
    report["duplicate_rows"] = int(df.duplicated().sum())
    report["duplicate_chunk_ids"] = int(df["chunk_id"].duplicated().sum())
    df = df.drop_duplicates().drop_duplicates(subset="chunk_id", keep="first")
    df = df.dropna(subset=["doc_id", "chunk_id"])

    # 4. Validity rules (domain constraints).
    invalid = (
        ~df["doc_type"].isin(VALID_DOC_TYPES)
        | ~df["query_type"].isin(VALID_QUERY_TYPES)
        | ~df["word_count"].between(1, 5000)
        | ~df["retrieval_score"].between(0, 1)
        | ~df["answer_quality_score"].between(0, 1)
    )
    report["invalid_rows_removed"] = int(invalid.sum())
    df = df[~invalid].copy()

    # 5. Consistency check: one doc_id should map to one file type. In this
    #    dataset every doc_id appears with several types, so doc_type is treated
    #    as a per-chunk attribute and the finding is recorded rather than "fixed".
    types_per_doc = df.groupby("doc_id")["doc_type"].nunique()
    report["doc_ids_with_multiple_doc_types"] = int((types_per_doc > 1).sum())
    report["doc_ids_total"] = int(types_per_doc.size)

    # 6. Outliers (IQR rule) are flagged, not removed: they are plausible values.
    for col in ("word_count", "retrieval_score", "answer_quality_score"):
        q1, q3 = df[col].quantile([0.25, 0.75])
        iqr = q3 - q1
        report[f"outliers_{col}"] = int((~df[col].between(q1 - 1.5 * iqr, q3 + 1.5 * iqr)).sum())

    # 7. Feature engineering for EDA.
    df["chunk_size_band"] = pd.cut(df["word_count"], bins=[0, 150, 300, 5000],
                                   labels=["short (<150)", "medium (150-300)", "long (>300)"])
    df["retrieval_band"] = pd.cut(df["retrieval_score"], bins=[0, 0.7, 0.85, 1.0],
                                  labels=["low (<0.70)", "medium (0.70-0.85)", "high (>0.85)"])
    df["high_quality_answer"] = df["answer_quality_score"] >= 0.8

    df = df.sort_values("chunk_id").reset_index(drop=True)
    report["rows_out"] = len(df)
    report["columns_out"] = list(df.columns)
    return df, report


def main():
    df, report = clean(pd.read_csv(RAW, encoding="utf-8-sig"))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_DIR / "dataset_clean.csv", index=False)
    (OUT_DIR / "cleaning_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
