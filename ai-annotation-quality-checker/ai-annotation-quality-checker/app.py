"""AI Annotation Quality Checker — Streamlit UI."""
from __future__ import annotations

import io
import pandas as pd
import streamlit as st

from src.quality import analyze_annotations, REQUIRED_COLUMNS, sample_annotations

st.set_page_config(page_title="Annotation Quality Checker", page_icon="✅", layout="wide")

st.title("✅ AI Data Annotation Quality Checker")
st.caption("Review labeled text data, detect common quality issues, and export an actionable report.")

with st.sidebar:
    st.header("How to use")
    st.write("Upload a CSV with **text** and **label** columns. Optionally include **annotator** and **record_id**.")
    st.write("Or load the built-in sample dataset to explore the checks.")
    st.divider()
    st.caption("This tool applies transparent rule-based checks. It does not claim to infer ground truth or replace human review.")

uploaded = st.file_uploader("Upload annotation CSV", type=["csv"])
use_sample = st.button("Load sample dataset", type="secondary")

if uploaded is not None:
    try:
        df = pd.read_csv(uploaded)
    except Exception as exc:
        st.error(f"Could not read this CSV: {exc}")
        st.stop()
elif use_sample or "data" not in st.session_state:
    df = sample_annotations()
    st.session_state["data"] = df
else:
    df = st.session_state["data"]

missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
if missing:
    st.error(f"Missing required column(s): {', '.join(missing)}. Required: text, label.")
    st.stop()

if df.empty:
    st.warning("The uploaded dataset has no rows.")
    st.stop()

st.subheader("Dataset preview")
st.dataframe(df.head(100), use_container_width=True, hide_index=True)

report = analyze_annotations(df)
summary = report.summary
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total records", summary["total_records"])
c2.metric("Flagged records", summary["flagged_records"])
c3.metric("Clean records", summary["clean_records"])
c4.metric("Flag rate", f"{summary['flag_rate']:.1%}")

st.subheader("Quality findings")
if report.findings.empty:
    st.success("No issues were detected by the configured checks.")
else:
    by_type = report.findings["issue"].value_counts().rename_axis("Issue").reset_index(name="Count")
    left, right = st.columns([1, 1])
    with left:
        st.dataframe(by_type, use_container_width=True, hide_index=True)
    with right:
        st.bar_chart(by_type.set_index("Issue"))
    st.dataframe(report.findings, use_container_width=True, hide_index=True)

st.subheader("Annotator overview")
if "annotator" in df.columns and df["annotator"].notna().any():
    st.dataframe(report.annotator_summary, use_container_width=True, hide_index=True)
else:
    st.info("Add an 'annotator' column to compare quality indicators by annotator.")

st.subheader("Export")
findings_csv = report.findings.to_csv(index=False).encode("utf-8")
summary_csv = report.annotator_summary.to_csv(index=False).encode("utf-8")
full_csv = report.enriched.to_csv(index=False).encode("utf-8")
col1, col2, col3 = st.columns(3)
col1.download_button("Download findings.csv", findings_csv, "findings.csv", "text/csv", use_container_width=True)
col2.download_button("Download annotator_summary.csv", summary_csv, "annotator_summary.csv", "text/csv", use_container_width=True)
col3.download_button("Download reviewed_data.csv", full_csv, "reviewed_data.csv", "text/csv", use_container_width=True)

st.caption("Checks: empty text/labels, whitespace, duplicate IDs, duplicate text with conflicting labels, and labels outside an optional allowed-label list.")
