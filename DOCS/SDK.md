# EGF SDK Reference

Python SDK for creating, reading, and validating Edexia Grading File (.egf) archives.

## Installation

```bash
uv add git+https://github.com/10decikelvin/egf
```

## Quick Start

### Creating an EGF File

```python
from egf import EGF

# Create from EDF reference (recommended)
egf = EGF.reference_edf("task.edf", "Grading with Claude Sonnet")

# Or create manually
egf = EGF(
    source_task_id="550e8400-e29b-41d4-a716-446655440000",
    source_content_hash="sha256:a1b2c3d4...",
    source_created_at=1736856000000,
    max_grade=20,
    grading_description="Consensus grading with Claude Sonnet",
)

# Add LLM calls and grades
egf.add_llm_call(...)
egf.add_grade_result(...)

# Save to file
egf.save("grading.egf")
```

### Reading an EGF File

```python
from egf import EGF

with EGF.open("grading.egf") as egf:
    print(f"Grading ID: {egf.grading_id}")
    print(f"Submissions: {egf.statistics.submission_count}")

    for grade in egf.successful_grades:
        print(f"{grade.submission_id}: {grade.grade}/{egf.max_grade}")
```

---

## Class Reference

### `EGF`

Main class for creating, reading, and validating EGF files.

#### Constructor

```python
EGF(
    source_task_id: str,
    source_content_hash: str,
    source_created_at: int,
    max_grade: int,
    grading_description: str,
    grading_id: str | None = None,
    egf_version: str = "1.0.0",
)
```

Creates a new EGF instance for writing.

**Parameters:**
- `source_task_id` - task_id from source EDF
- `source_content_hash` - content_hash from source EDF
- `source_created_at` - created_at timestamp from source EDF (Unix milliseconds)
- `max_grade` - Maximum grade value from source EDF
- `grading_description` - Human-readable description of grading approach
- `grading_id` - UUID for this grading run (auto-generated if None)
- `egf_version` - EGF format version (default: "1.0.0")

---

#### Class Methods

##### `EGF.open()`

```python
@classmethod
def open(path: str | Path, validate: bool = True) -> EGF
```

Open an existing EGF file.

**Parameters:**
- `path` - Path to .egf file
- `validate` - Whether to validate on open (default: True)

**Returns:** EGF instance with loaded data

**Raises:**
- `FileNotFoundError` - If file doesn't exist
- `EGFStructureError` - If required files are missing or corrupted
- `EGFValidationError` - If validation fails (when validate=True)

**Example:**

```python
# With validation (default)
with EGF.open("grading.egf") as egf:
    print(egf.grading_id)

# Without validation (faster, use when you trust the file)
with EGF.open("grading.egf", validate=False) as egf:
    print(egf.grading_id)

# Without context manager
egf = EGF.open("grading.egf")
try:
    print(egf.grading_id)
finally:
    egf.close()
```

---

##### `EGF.reference_edf()`

```python
@classmethod
def reference_edf(edf_path: str | Path, grading_description: str = "") -> EGF
```

Create a new EGF with source metadata extracted from an EDF file.

Reads the EDF's manifest.json and task/core.json to extract task_id, content_hash, created_at, and max_grade.

**Parameters:**
- `edf_path` - Path to source .edf file or unzipped EDF directory
- `grading_description` - Description of the grading approach

**Returns:** New EGF instance with source pre-populated

**Raises:**
- `FileNotFoundError` - If EDF file doesn't exist
- `ValueError` - If EDF is invalid

**Example:**

```python
egf = EGF.reference_edf("task.edf", "Consensus grading with Claude Sonnet")
print(f"Task ID: {egf.source.task_id}")
print(f"Max Grade: {egf.max_grade}")
```

---

#### Properties

| Property | Type | Description |
|----------|------|-------------|
| `egf_version` | `str` | EGF format version |
| `grading_id` | `str` | UUID for this grading run |
| `created_at` | `int \| None` | Unix millisecond timestamp (None until saved) |
| `content_hash` | `str \| None` | SHA-256 content hash (None until saved) |
| `source` | `Source` | Source EDF metadata |
| `grading_config` | `GradingConfig` | Grading configuration |
| `max_grade` | `int` | Maximum grade value |
| `statistics` | `Statistics` | Computed grading statistics |
| `llm_calls` | `list[LLMCall]` | All LLM calls |
| `call_ids` | `list[str]` | All LLM call IDs |
| `grades` | `list[GradeResult \| FailedGradeResult]` | All grade results |
| `successful_grades` | `list[GradeResult]` | Successfully graded submissions |
| `failed_grades` | `list[FailedGradeResult]` | Failed grading attempts |
| `submission_ids` | `list[str]` | All submission IDs |

---

#### Methods

##### `add_llm_call()`

```python
def add_llm_call(
    call_id: str,
    timestamp: int,
    model: str,
    temperature: float,
    max_tokens: int,
    messages: list[dict[str, str]],
    output_content: str,
    stop_reason: str,
    input_tokens: int,
    output_tokens: int,
    latency_ms: int,
    *,
    system: str | None = None,
    top_p: float | None = None,
    extra_params: dict[str, Any] | None = None,
    extra_usage: dict[str, Any] | None = None,
) -> EGF
```

Add an LLM call record. Returns self for method chaining.

**Parameters:**
- `call_id` - Unique identifier for this call
- `timestamp` - Unix millisecond timestamp when call was initiated
- `model` - Full model identifier string
- `temperature` - Sampling temperature
- `max_tokens` - Maximum tokens in response
- `messages` - List of message dicts with 'role' and 'content'
- `output_content` - Complete response text
- `stop_reason` - Why generation stopped (e.g., "end_turn", "max_tokens")
- `input_tokens` - Tokens in the input
- `output_tokens` - Tokens in the output
- `latency_ms` - Round-trip time in milliseconds
- `system` - Optional system prompt
- `top_p` - Optional nucleus sampling parameter
- `extra_params` - Additional provider-specific parameters
- `extra_usage` - Additional provider-specific usage metrics

**Raises:** `ValueError` if call_id already exists

**Example:**

```python
egf.add_llm_call(
    call_id="call_001",
    timestamp=1736942400000,
    model="claude-sonnet-4-20250514",
    temperature=0.0,
    max_tokens=4096,
    messages=[
        {"role": "user", "content": "Grade this submission..."}
    ],
    output_content="Grade: 15\n\nJustification: ...",
    stop_reason="end_turn",
    input_tokens=2500,
    output_tokens=750,
    latency_ms=3200,
    system="You are an expert grader...",
)
```

---

##### `add_grade_result()`

```python
def add_grade_result(
    submission_id: str,
    grade: int,
    grade_distribution: list[float],
    call_ids: list[str],
    graded_at: int,
    *,
    confidence: float | None = None,
    justification: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> EGF
```

Add a successful grade result. Returns self for method chaining.

**Parameters:**
- `submission_id` - Unique submission identifier
- `grade` - The final grade (integer in [0, max_grade])
- `grade_distribution` - Probability distribution of length max_grade + 1
- `call_ids` - LLM call IDs that contributed to this grade
- `graded_at` - Unix millisecond timestamp when grading completed
- `confidence` - Optional confidence score in [0, 1]
- `justification` - Optional human-readable explanation
- `metadata` - Optional strategy-specific metadata

**Raises:** `ValueError` if submission_id already exists

**Example:**

```python
egf.add_grade_result(
    submission_id="student_a",
    grade=15,
    grade_distribution=[0.0] * 14 + [0.1, 0.6, 0.2, 0.1, 0, 0, 0],
    call_ids=["call_001", "call_002"],
    graded_at=1736942403200,
    confidence=0.85,
    justification="Strong understanding with minor gaps...",
)
```

---

##### `add_failed_grade()`

```python
def add_failed_grade(
    submission_id: str,
    call_ids: list[str],
    error_code: str,
    error_message: str,
    fatal: bool = True,
    *,
    metadata: dict[str, Any] | None = None,
) -> EGF
```

Add a failed grade result. Returns self for method chaining.

**Parameters:**
- `submission_id` - Unique submission identifier
- `call_ids` - LLM call IDs attempted before failure
- `error_code` - Machine-readable error code
- `error_message` - Human-readable error description
- `fatal` - Whether the error is recoverable (default: True)
- `metadata` - Optional metadata

**Raises:** `ValueError` if submission_id already exists

**Example:**

```python
egf.add_failed_grade(
    submission_id="student_b",
    call_ids=["call_003"],
    error_code="content_policy_violation",
    error_message="Submission content triggered safety filters",
    fatal=True,
)
```

---

##### `get_llm_call()`

```python
def get_llm_call(call_id: str) -> LLMCall
```

Get LLM call by ID.

**Raises:** `KeyError` if call_id not found

---

##### `get_grade()`

```python
def get_grade(submission_id: str) -> GradeResult | FailedGradeResult
```

Get grade result by submission ID.

**Raises:** `KeyError` if submission_id not found

---

##### `save()`

```python
def save(path: str | Path) -> None
```

Save the EGF to a file.

Sets `created_at` to current time and computes `content_hash`.

**Raises:**
- `ValueError` - If no grades have been added
- `EGFValidationError` - If grade distributions are invalid

---

##### `validate()`

```python
def validate() -> list[str]
```

Validate the EGF data.

**Returns:** List of error messages (empty if valid)

---

##### `close()`

```python
def close() -> None
```

Close the underlying ZIP file (for files opened with `EGF.open()`).

---

## Data Classes

### `Source`

Source EDF metadata.

| Field | Type | Description |
|-------|------|-------------|
| `task_id` | `str` | UUID of the source task |
| `content_hash` | `str` | SHA-256 hash of source EDF |
| `created_at` | `int` | Unix milliseconds timestamp |
| `max_grade` | `int` | Maximum grade value |

### `GradingConfig`

Grading configuration.

| Field | Type | Description |
|-------|------|-------------|
| `description` | `str` | Human-readable grading approach description |

### `Statistics`

Computed grading statistics.

| Field | Type | Description |
|-------|------|-------------|
| `submission_count` | `int` | Total number of submissions |
| `graded_count` | `int` | Successfully graded submissions |
| `total_llm_calls` | `int` | Total LLM API calls made |
| `total_input_tokens` | `int` | Sum of input tokens |
| `total_output_tokens` | `int` | Sum of output tokens |

### `LLMCall`

Complete record of an LLM API call.

| Field | Type | Description |
|-------|------|-------------|
| `call_id` | `str` | Unique identifier |
| `timestamp` | `int` | Unix milliseconds when initiated |
| `model` | `str` | Model identifier |
| `parameters` | `LLMParameters` | Call parameters |
| `input` | `LLMInput` | Input (system + messages) |
| `output` | `LLMOutput` | Output (content + stop_reason) |
| `usage` | `LLMUsage` | Token usage and latency |

### `GradeResult`

Successful grade result.

| Field | Type | Description |
|-------|------|-------------|
| `submission_id` | `str` | Unique submission identifier |
| `grade` | `int` | Final grade [0, max_grade] |
| `grade_distribution` | `list[float]` | Probability distribution |
| `call_ids` | `list[str]` | Contributing LLM calls |
| `graded_at` | `int` | Unix milliseconds timestamp |
| `confidence` | `float \| None` | Confidence score [0, 1] |
| `justification` | `str \| None` | Human-readable explanation |
| `metadata` | `dict` | Strategy-specific metadata |

### `FailedGradeResult`

Failed grading attempt.

| Field | Type | Description |
|-------|------|-------------|
| `submission_id` | `str` | Unique submission identifier |
| `call_ids` | `list[str]` | LLM calls attempted |
| `error` | `GradeError` | Error details |
| `metadata` | `dict` | Additional metadata |

### `GradeError`

Error information for failed grades.

| Field | Type | Description |
|-------|------|-------------|
| `code` | `str` | Machine-readable error code |
| `message` | `str` | Human-readable description |
| `fatal` | `bool` | Whether error is recoverable |

---

## Exceptions

### `EGFError`

Base exception for all EGF errors.

### `EGFValidationError`

Raised when validation fails. Contains list of error messages.

```python
try:
    with EGF.open("bad.egf") as egf:
        pass
except EGFValidationError as e:
    for error in e.errors:
        print(f"Validation error: {error}")
```

### `EGFStructureError`

Raised when required files are missing or corrupted.

### `EGFConsistencyError`

Raised when data consistency checks fail.

---

## Validation Functions

### `validate_against_edf()`

```python
from egf.validation import validate_against_edf

errors = validate_against_edf(egf, "source.edf")
if errors:
    print("EDF validation failed:")
    for error in errors:
        print(f"  - {error}")
```

Cross-validate an EGF against its source EDF file or directory.

**Checks:**
- task_id matches
- content_hash matches
- created_at matches
- All submission_ids exist in EDF

---

## Type Aliases

The SDK exports type aliases matching the EGF specification:

```python
from egf import (
    UUID,              # str - UUID v4 format
    UnixMillis,        # int - Milliseconds since epoch
    SHA256Hash,        # str - "sha256:" + 64 hex chars
    SemVer,            # str - Semantic version
    CallId,            # str - LLM call identifier
    SubmissionId,      # str - Submission identifier
    Probability,       # float - Value in [0, 1]
    Grade,             # int - Value in [0, max_grade]
    ProbabilityDistribution,  # list[float]
)
```

---

## See Also

- [CLI Reference](CLI.md) - Command-line interface documentation
- [EGF Specification](SPEC.md) - File format specification
