# EGF SDK

SDK and CLI for the Edexia Grading File (.egf) format.

## Installation

```bash
pip install egf
```

## Quick Start

### Create an EGF file

```python
from egf import EGF

# Create from EDF reference
egf = EGF.reference_edf("task.edf", "Grading with Claude Sonnet")

# Add LLM call
egf.add_llm_call(
    call_id="call_001",
    timestamp=1736942400000,
    model="claude-sonnet-4-20250514",
    temperature=0.0,
    max_tokens=4096,
    messages=[{"role": "user", "content": "Grade this submission..."}],
    output_content="Grade: 15...",
    stop_reason="end_turn",
    input_tokens=2500,
    output_tokens=750,
    latency_ms=3200,
)

# Add grade result
egf.add_grade_result(
    submission_id="student_a",
    grade=15,
    grade_distribution=[0.0] * 14 + [0.1, 0.6, 0.2, 0.1, 0, 0, 0],
    call_ids=["call_001"],
    graded_at=1736942403200,
)

# Save
egf.save("grading.egf")
```

### Read an EGF file

```python
from egf import EGF

with EGF.open("grading.egf") as egf:
    print(f"Grading ID: {egf.grading_id}")
    for grade in egf.successful_grades:
        print(f"{grade.submission_id}: {grade.grade}/{egf.max_grade}")
```

## CLI Commands

```bash
# Show file info
egf info grading.egf

# Validate file
egf validate grading.egf

# Start web viewer
egf view grading.egf
```

## License

MIT
