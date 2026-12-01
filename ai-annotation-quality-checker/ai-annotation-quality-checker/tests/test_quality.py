import pandas as pd
import pytest
from src.quality import analyze_annotations


def test_flags_empty_text_and_label():
    report = analyze_annotations(pd.DataFrame({"text": ["", "hello"], "label": ["ok", ""]}))
    assert set(report.findings["issue"]) == {"empty_text", "empty_label"}
    assert report.summary["flagged_records"] == 2


def test_detects_duplicate_ids_and_conflicting_labels():
    df = pd.DataFrame({"record_id": ["1", "1"], "text": ["same", "same"], "label": ["x", "y"]})
    report = analyze_annotations(df)
    assert "duplicate_record_id" in set(report.findings["issue"])
    assert "conflicting_labels_for_same_text" in set(report.findings["issue"])


def test_input_is_not_mutated():
    df = pd.DataFrame({"text": [" ok "], "label": ["yes"]})
    before = df.copy(deep=True)
    analyze_annotations(df)
    pd.testing.assert_frame_equal(df, before)


def test_missing_required_column_raises():
    with pytest.raises(ValueError):
        analyze_annotations(pd.DataFrame({"text": ["x"]}))
