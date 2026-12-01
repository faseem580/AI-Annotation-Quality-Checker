# AI Data Annotation Quality Checker

A small, practical quality-review app for text annotation datasets. Upload a CSV to detect common consistency and formatting problems, review flagged rows, compare annotator-level indicators, and download CSV reports.

> **Important:** This is a transparent rule-based quality checker, not an AI judge of ground truth. A flagged row needs human review; an unflagged row is not guaranteed to be correct.

## Features

- Upload CSV files containing required `text` and `label` columns.
- Optional `record_id` and `annotator` columns for traceability and reviewer summaries.
- Detect empty text, empty labels, leading/trailing whitespace, label whitespace, duplicate record IDs, and identical text assigned conflicting labels.
- Optional allowed-label validation through the Python API.
- Interactive summary, issue counts, row-level findings, and annotator indicators.
- Export findings, enriched reviewed data, and annotator summary as CSV.
- Tested core analysis functions.

## Project structure

```text
ai-annotation-quality-checker/
├── app.py
├── requirements.txt
├── README.md
├── src/
│   ├── __init__.py
│   └── quality.py
├── tests/
│   └── test_quality.py
└── sample_data/
```

## Run locally

Python 3.10+ is recommended.

```bash
git clone https://github.com/<YOUR_GITHUB_USERNAME>/ai-annotation-quality-checker.git
cd ai-annotation-quality-checker
python -m venv .venv
```

Activate the environment:

- Windows PowerShell: `.venv\\Scripts\\Activate.ps1`
- macOS/Linux: `source .venv/bin/activate`

Install and launch:

```bash
pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit (usually `http://localhost:8501`).

## Input format

Minimum CSV:

```csv
text,label
"My order arrived late",complaint
"Thank you for the quick help",positive
```

Recommended CSV:

```csv
record_id,text,label,annotator
A001,"My order arrived late",complaint,Reviewer A
A002,"Thank you for the quick help",positive,Reviewer B
```

## Run tests

```bash
pytest -q
```

## Use the quality checker from Python

```python
import pandas as pd
from src.quality import analyze_annotations

data = pd.read_csv("annotations.csv")
report = analyze_annotations(data, allowed_labels={"positive", "negative", "neutral"})
print(report.summary)
print(report.findings)
```

## Checks and interpretation

| Check | What it flags |
|---|---|
| `empty_text` | Text is blank or missing |
| `empty_label` | Label is blank or missing |
| `leading_or_trailing_whitespace` | Text has surrounding whitespace |
| `label_whitespace` | Label has surrounding whitespace |
| `duplicate_record_id` | Non-empty record ID appears more than once |
| `conflicting_labels_for_same_text` | Same normalized text has multiple non-empty labels |
| `label_not_in_allowed_set` | Label is outside an explicitly supplied allowed-label list |

These are review signals, not proof of an annotation error. For example, duplicate text can legitimately occur in a dataset and should be resolved according to the project's labeling policy.

## Future improvements

- Add a configurable project-specific annotation rubric.
- Add multi-annotator agreement metrics when multiple independent labels per item are available.
- Add reviewer adjudication and audit history.
- Add dataset versioning and role-based access control.

## Tech stack

Python · Pandas · Streamlit · Pytest

## Author

Irfan Shaik

## License

MIT — see `LICENSE`.
