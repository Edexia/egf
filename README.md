# EGF SDK

SDK and CLI for the Edexia Grading File (.egf) format. For the Python SDK reference, see [DOCS/SDK.md](DOCS/SDK.md). For file format details, see [DOCS/SPEC.md](DOCS/SPEC.md). For CLI tools, see [DOCS/CLI.md](DOCS/CLI.md).

---

## What is an EGF File?

An EGF file is a ZIP archive containing the complete record of an LLM-based grading run against an Edexia Data Format (.edf) package. It captures all LLM calls that contributed to grading outcomes and per-submission grading results including grades, probability distributions, and justifications. The EDF contains ground truth; the EGF contains LLM predictions. Comparing them enables evaluation of LLM grading accuracy.

---

## Do's and Don'ts

**Do:**
- Create one EGF per grading run with a unique grading_id
- Include all LLM calls that contributed to grading outcomes
- Validate against the source EDF before distribution
- Use `EGF.reference_edf()` to automatically extract source metadata

**Don't:**
- Put ground truth in the metadata field. EGF files store LLM-predicted outputs only. Ground truth belongs exclusively in the source EDF.
- Log transient API errors (429s, retries). Only successful calls belong in the archive.
- Modify an EGF after creation. Re-grading should produce a new file.

---

## Installation

```bash
uv add git+https://github.com/Edexia/egf
```

---

## Quick Start

### Create an EGF from an EDF

```python
from egf import EGF

egf = EGF.reference_edf("task.edf", "Grading with Claude Sonnet")

egf.add_llm_call(
    call_id="call_001",
    timestamp=1736942400000,
    model="claude-sonnet-4-20250514",
    temperature=0.0,
    max_tokens=4096,
    messages=[{"role": "user", "content": "Grade this..."}],
    output_content="Grade: 15\n\nJustification: ...",
    stop_reason="end_turn",
    input_tokens=2500,
    output_tokens=750,
    latency_ms=3200,
)

egf.add_grade_result(
    submission_id="student_a",
    grade=15,
    grade_distribution=[0.0] * 14 + [0.1, 0.6, 0.2, 0.1, 0, 0, 0],
    call_ids=["call_001"],
    graded_at=1736942403200,
)

egf.save("grading.egf")
```

### Read an EGF

```python
from egf import EGF

with EGF.open("grading.egf") as egf:
    for grade in egf.successful_grades:
        print(f"{grade.submission_id}: {grade.grade}/{egf.max_grade}")
```

### Validate against source EDF

```python
from egf import EGF
from egf.validation import validate_against_edf

with EGF.open("grading.egf") as egf:
    errors = validate_against_edf(egf, "source.edf")
    if errors:
        for e in errors:
            print(e)
```

### CLI usage

```bash
egf info grading.egf           # Show summary
egf validate grading.egf       # Check integrity
egf validate grading.egf --edf task.edf  # Cross-validate
egf view grading.egf           # Web viewer
```

---

## Documentation

- [DOCS/SPEC.md](DOCS/SPEC.md) - File format specification
- [DOCS/SDK.md](DOCS/SDK.md) - Python SDK reference
- [DOCS/CLI.md](DOCS/CLI.md) - Command line interface

---

## Development

```bash
git clone https://github.com/Edexia/egf.git
cd egf
uv sync --dev
uv run pytest
```

---

## License

MIT
