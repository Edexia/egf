# EGF SDK

SDK and CLI for the Edexia Grading File (.egf) format.

An EGF file is a ZIP archive containing the complete record of an LLM-based grading run against an Edexia Data Format (.edf) package. It captures all LLM calls that contributed to grading outcomes and per-submission grading results including grades, probability distributions, and justifications.

## Installation

```bash
uv add egf
```

For development:

```bash
git clone https://github.com/10decikelvin/egf.git
cd egf
uv sync --dev
```

## Quick Start

### Creating an EGF File

```python
from egf import EGF

# Create from EDF reference (recommended)
egf = EGF.reference_edf("task.edf", "Grading with Claude Sonnet")

# Add an LLM call
egf.add_llm_call(
    call_id="call_001",
    timestamp=1736942400000,
    model="claude-sonnet-4-20250514",
    temperature=0.0,
    max_tokens=4096,
    messages=[{"role": "user", "content": "Grade this submission..."}],
    output_content="Grade: 15\n\nJustification: Strong understanding...",
    stop_reason="end_turn",
    input_tokens=2500,
    output_tokens=750,
    latency_ms=3200,
)

# Add a grade result
egf.add_grade_result(
    submission_id="student_a",
    grade=15,
    grade_distribution=[0.0] * 14 + [0.1, 0.6, 0.2, 0.1, 0, 0, 0],
    call_ids=["call_001"],
    graded_at=1736942403200,
    confidence=0.85,
    justification="Strong understanding with minor gaps in application.",
)

# Save to file
egf.save("grading.egf")
```

### Reading an EGF File

```python
from egf import EGF

with EGF.open("grading.egf") as egf:
    print(f"Grading ID: {egf.grading_id}")
    print(f"Source Task: {egf.source.task_id}")
    print(f"Max Grade: {egf.max_grade}")
    print(f"Total Submissions: {egf.statistics.submission_count}")
    print(f"Successfully Graded: {egf.statistics.graded_count}")

    for grade in egf.successful_grades:
        print(f"  {grade.submission_id}: {grade.grade}/{egf.max_grade}")

    for failed in egf.failed_grades:
        print(f"  {failed.submission_id}: FAILED - {failed.error.code}")
```

### Handling Failed Grades

```python
from egf import EGF

egf = EGF.reference_edf("task.edf", "Grading run")

# Record a grading failure
egf.add_failed_grade(
    submission_id="student_b",
    call_ids=["call_002"],
    error_code="content_policy_violation",
    error_message="Submission content triggered safety filters",
    fatal=True,
)
```

### Validating Against Source EDF

```python
from egf import EGF
from egf.validation import validate_against_edf

with EGF.open("grading.egf") as egf:
    errors = validate_against_edf(egf, "source.edf")
    if errors:
        print("Validation failed:")
        for error in errors:
            print(f"  - {error}")
    else:
        print("Validation passed!")
```

## CLI Commands

### Show File Info

```bash
egf info grading.egf
```

Displays grading ID, source EDF reference, statistics, and configuration.

### Validate File

```bash
# Basic validation
egf validate grading.egf

# Validate against source EDF
egf validate grading.egf --edf task.edf
```

Performs structural, consistency, and distribution validation. With `--edf`, also verifies the EGF matches its source EDF.

### Start Web Viewer

```bash
# Default port 8080, opens browser
egf view grading.egf

# Custom port, no browser
egf view grading.egf -p 3000 --no-browser
```

Launches an interactive web interface to browse grades and LLM calls.

## File Structure

An EGF file is a ZIP archive with the following structure:

```
grading.egf
├── manifest.json           # Metadata and statistics
├── llm_calls/
│   ├── _index.json         # List of call IDs
│   └── {call_id}.json      # Individual LLM call records
└── grades/
    ├── _index.json         # List of submission IDs
    └── {submission_id}.json # Individual grade results
```

## API Reference

### Main Class

- `EGF(...)` - Create a new EGF for writing
- `EGF.open(path)` - Open an existing EGF file
- `EGF.reference_edf(path)` - Create EGF from EDF source

### Properties

- `egf_version` - Format version
- `grading_id` - UUID for this grading run
- `source` - Source EDF metadata
- `statistics` - Computed statistics
- `llm_calls` - All LLM call records
- `grades` - All grade results
- `successful_grades` - Successfully graded submissions
- `failed_grades` - Failed grading attempts

### Methods

- `add_llm_call(...)` - Add an LLM call record
- `add_grade_result(...)` - Add a successful grade
- `add_failed_grade(...)` - Add a failed grade
- `get_llm_call(call_id)` - Get call by ID
- `get_grade(submission_id)` - Get grade by submission ID
- `save(path)` - Save to file
- `validate()` - Validate data integrity

### Exceptions

- `EGFError` - Base exception
- `EGFValidationError` - Validation failure
- `EGFStructureError` - Missing/corrupted files
- `EGFConsistencyError` - Data consistency errors

## Documentation

- [CLI Reference](DOCS/CLI.md) - Complete CLI documentation
- [SDK Reference](DOCS/SDK.md) - Complete Python SDK documentation
- [EGF Specification](DOCS/SPEC.md) - File format specification

## Development

```bash
# Install dev dependencies
uv sync --dev

# Run tests
uv run pytest

# Run tests with coverage
uv run pytest --cov=egf --cov-report=term-missing

# Linting
uv run ruff check src tests
```

## License

MIT
