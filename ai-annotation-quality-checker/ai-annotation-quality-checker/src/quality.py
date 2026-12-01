"""Transparent quality checks for text annotation datasets."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional
import pandas as pd

REQUIRED_COLUMNS = ["text", "label"]

@dataclass
class QualityReport:
    enriched: pd.DataFrame
    findings: pd.DataFrame
    annotator_summary: pd.DataFrame
    summary: dict


def sample_annotations() -> pd.DataFrame:
    """Small, intentionally imperfect dataset for demonstrating checks."""
    return pd.DataFrame([
        {"record_id": "A001", "text": "My order arrived late", "label": "complaint", "annotator": "Reviewer A"},
        {"record_id": "A002", "text": "Thank you for the quick help", "label": "positive", "annotator": "Reviewer B"},
        {"record_id": "A003", "text": "", "label": "neutral", "annotator": "Reviewer A"},
        {"record_id": "A004", "text": "The app crashes on login", "label": "technical", "annotator": "Reviewer B"},
        {"record_id": "A004", "text": "The app crashes on login", "label": "billing", "annotator": "Reviewer A"},
        {"record_id": "A006", "text": "   Please call me back   ", "label": "neutral", "annotator": "Reviewer C"},
        {"record_id": "A007", "text": "I was charged twice", "label": "billing", "annotator": "Reviewer A"},
        {"record_id": "A008", "text": "I was charged twice", "label": "complaint", "annotator": "Reviewer B"},
        {"record_id": "A009", "text": "Great experience", "label": "positive ", "annotator": "Reviewer C"},
        {"record_id": "A010", "text": "Where is my package?", "label": "shipping", "annotator": "Reviewer B"},
    ])


def analyze_annotations(data: pd.DataFrame, allowed_labels: Optional[Iterable[str]] = None) -> QualityReport:
    """Analyze annotation rows and return per-record flags plus summaries.

    Required fields are text and label. Optional fields: record_id, annotator.
    The function copies its input and never mutates the caller's DataFrame.
    """
    if not isinstance(data, pd.DataFrame):
        raise TypeError("data must be a pandas DataFrame")
    missing = [c for c in REQUIRED_COLUMNS if c not in data.columns]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")

    df = data.copy().reset_index(drop=True)
    if "record_id" not in df.columns:
        df.insert(0, "record_id", [f"ROW-{i+1:05d}" for i in range(len(df))])

    # Normalize for checks while retaining original values in the dataset.
    text_raw = df["text"].fillna("").astype(str)
    label_raw = df["label"].fillna("").astype(str)
    text_norm = text_raw.str.strip()
    label_norm = label_raw.str.strip()

    issue_map: list[list[str]] = [[] for _ in range(len(df))]
    def add(mask: pd.Series, code: str) -> None:
        for idx in df.index[mask.fillna(False)]:
            issue_map[idx].append(code)

    add(text_norm.eq(""), "empty_text")
    add(label_norm.eq(""), "empty_label")
    add(text_raw.ne(text_norm) & text_norm.ne(""), "leading_or_trailing_whitespace")
    add(label_raw.ne(label_norm) & label_norm.ne(""), "label_whitespace")

    ids = df["record_id"].fillna("").astype(str).str.strip()
    duplicate_ids = ids.ne("") & ids.duplicated(keep=False)
    add(duplicate_ids, "duplicate_record_id")

    # Same normalized text paired with more than one distinct non-empty label.
    pairs = pd.DataFrame({"text": text_norm.str.casefold(), "label": label_norm.str.casefold()})
    label_counts = pairs[pairs["text"].ne("") & pairs["label"].ne("")].groupby("text")["label"].nunique()
    conflict_texts = set(label_counts[label_counts > 1].index)
    add(text_norm.str.casefold().isin(conflict_texts), "conflicting_labels_for_same_text")

    if allowed_labels is not None:
        allowed = {str(x).strip().casefold() for x in allowed_labels}
        add(label_norm.ne("") & ~label_norm.str.casefold().isin(allowed), "label_not_in_allowed_set")

    df["quality_issues"] = [";".join(items) for items in issue_map]
    df["is_flagged"] = df["quality_issues"].ne("")
    findings_rows = []
    for idx, items in enumerate(issue_map):
        for item in items:
            findings_rows.append({
                "record_id": df.loc[idx, "record_id"],
                "row_number": idx + 1,
                "issue": item,
                "text": text_raw.iloc[idx],
                "label": label_raw.iloc[idx],
                "annotator": df.loc[idx, "annotator"] if "annotator" in df.columns else "",
            })
    findings = pd.DataFrame(findings_rows, columns=["record_id", "row_number", "issue", "text", "label", "annotator"])

    if "annotator" in df.columns:
        temp = df.assign(_annotator=df["annotator"].fillna("Unknown").astype(str))
        annotator_summary = (temp.groupby("_annotator", dropna=False)
            .agg(total_records=("is_flagged", "size"), flagged_records=("is_flagged", "sum"))
            .reset_index().rename(columns={"_annotator": "annotator"}))
        annotator_summary["flag_rate"] = annotator_summary["flagged_records"] / annotator_summary["total_records"].clip(lower=1)
    else:
        annotator_summary = pd.DataFrame(columns=["annotator", "total_records", "flagged_records", "flag_rate"])

    total = len(df)
    flagged = int(df["is_flagged"].sum())
    summary = {"total_records": total, "flagged_records": flagged,
               "clean_records": total - flagged, "flag_rate": flagged / total if total else 0.0}
    return QualityReport(df, findings, annotator_summary, summary)
