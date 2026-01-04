# EGF SDK Reference

This document covers the Python SDK for creating, reading, and validating EGF files. For file format details, see [SPEC.md](SPEC.md). For CLI tools, see [CLI.md](CLI.md).

---

## Installation

```bash
uv add git+https://github.com/Edexia/egf
```

---

## Do's and Don'ts

**Do:**
- Use `EGF.reference_edf()` when the source EDF is available - it extracts metadata automatically
- Use context managers for file handling (`with EGF.open(...) as egf:`)
- Validate before distribution using `validate_against_edf()` or `egf validate --edf`
- Use method chaining: `egf.add_llm_call(...).add_grade_result(...)`

**Don't:**
- Store ground truth in the metadata field. EGF files store LLM-predicted outputs only.
- Modify an EGF after `save()`. Re-grading should produce a new file.
- Skip validation for files you'll distribute to others.

---

## Core Concepts

**EGF Lifecycle:** Create an EGF instance, add LLM calls and grade results, then save. Once saved, `created_at` and `content_hash` are set.

**Reading vs Writing:** Use `EGF(...)` or `EGF.reference_edf()` for writing new files. Use `EGF.open()` for reading existing files.

**Ephemeral EGFs:** Use `EGF.from_directory()` to load from an unzipped directory. These have a sentinel grading_id and are useful for development.

---

## Cookbook: Common Call Paths

### 1. Grade submissions from an EDF

```python
from egf import EGF

egf = EGF.reference_edf("task.edf", "Grading with Claude Sonnet")

# For each submission, call the LLM and record results
egf.add_llm_call(
    call_id="call_001",
    timestamp=1736942400000,
    model="claude-sonnet-4-20250514",
    temperature=0.0,
    max_tokens=4096,
    messages=[{"role": "user", "content": "Grade this submission..."}],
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
    confidence=0.85,
    justification="Strong understanding with minor gaps.",
)

egf.save("grading.egf")
```

### 2. Read and iterate over grades

```python
from egf import EGF

with EGF.open("grading.egf") as egf:
    print(f"Grading ID: {egf.grading_id}")
    print(f"Total: {egf.statistics.submission_count}")

    for grade in egf.successful_grades:
        print(f"{grade.submission_id}: {grade.grade}/{egf.max_grade}")

    for failed in egf.failed_grades:
        print(f"{failed.submission_id}: FAILED - {failed.error.code}")
```

### 3. Validate against source EDF

```python
from egf import EGF
from egf.validation import validate_against_edf

with EGF.open("grading.egf") as egf:
    errors = validate_against_edf(egf, "source.edf")
    if errors:
        for error in errors:
            print(f"Error: {error}")
    else:
        print("Valid!")
```

### 4. Record a grading failure

```python
egf.add_failed_grade(
    submission_id="student_b",
    call_ids=["call_002"],
    error_code="content_policy_violation",
    error_message="Submission triggered safety filters",
    fatal=True,
)
```

### 5. Access LLM call details

```python
with EGF.open("grading.egf") as egf:
    grade = egf.get_grade("student_a")
    for call_id in grade.call_ids:
        call = egf.get_llm_call(call_id)
        print(f"Model: {call.model}")
        print(f"Tokens: {call.usage.input_tokens} in, {call.usage.output_tokens} out")
```

### 6. Comparison-based grading

```python
from egf import EGF

egf = EGF.reference_edf("task.edf", "Anchor-based grading")

# Add comparison against an anchor (anchor not required to be in EDF)
egf.add_comparison(
    comparison_id="comp_001",
    submission_a="student_a",
    submission_b="anchor_grade_15",
    winner="b",
    call_ids=["call_010"],
    compared_at=1736942400000,
    confidence=0.85,
    justification="Anchor demonstrates stronger argument structure",
)

# Reference comparisons in grade result
egf.add_grade_result(
    submission_id="student_a",
    grade=12,
    grade_distribution=[0.0] * 11 + [0.2, 0.6, 0.2] + [0.0] * 7,
    call_ids=["call_010"],
    graded_at=1736942500000,
    comparison_ids=["comp_001"],  # Link to comparisons
)

egf.save("grading.egf")
```

### 7. Read comparisons

```python
with EGF.open("grading.egf") as egf:
    for comp in egf.comparisons:
        print(f"{comp.submission_a} vs {comp.submission_b}: winner={comp.winner}")

    # Access via grade
    grade = egf.get_grade("student_a")
    for comp_id in grade.comparison_ids:
        comp = egf.get_comparison(comp_id)
        print(f"Compared against: {comp.submission_b}")
```

---

## Class Overview

| Class | Purpose |
|-------|---------|
| `EGF` | Main class for creating, reading, validating |
| `Source` | Source EDF metadata |
| `GradingConfig` | Grading configuration |
| `Statistics` | Computed statistics |
| `LLMCall` | LLM call record |
| `GradeResult` | Successful grade |
| `FailedGradeResult` | Failed grade |
| `GradeError` | Error details |
| `Comparison` | Pairwise comparison record |
| `ComparisonIndex` | Comparison index |

---

## Granular Documentation

For complete reference:

- [SDK/egf-class.md](SDK/egf-class.md) - Full EGF class reference
- [SDK/data-classes.md](SDK/data-classes.md) - All data classes
- [SDK/exceptions.md](SDK/exceptions.md) - Exception hierarchy
- [SDK/validation.md](SDK/validation.md) - Validation functions

---

## Constants

```python
from egf import __version__, EGF_VERSION, EPHEMERAL_GRADING_ID

print(__version__)           # Package version, e.g., "0.2.0"
print(EGF_VERSION)           # Format version: "1.0.0"
print(EPHEMERAL_GRADING_ID)  # "00000000-0000-0000-0000-000000000000"
```

---

## Related Documentation

- [SPEC.md](SPEC.md) - File format specification
- [CLI.md](CLI.md) - Command line interface
