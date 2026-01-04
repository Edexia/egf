# EGF Class Reference

This document provides the complete reference for the EGF class. For an overview, see [SDK.md](../SDK.md).

---

## Constructor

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

## Class Methods

### EGF.open()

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

### EGF.reference_edf()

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

```python
egf = EGF.reference_edf("task.edf", "Consensus grading with Claude Sonnet")
print(f"Task ID: {egf.source.task_id}")
print(f"Max Grade: {egf.max_grade}")
```

---

### EGF.from_directory()

```python
@classmethod
def from_directory(
    path: str | Path,
    dangerously_load_unzipped_egf: bool = False,
) -> EGF
```

Load an EGF from an unzipped directory (ephemeral mode).

Creates an ephemeral EGF with a sentinel `grading_id`. The EGF cannot be traced back to any versioned source. Useful for development, debugging, and API testing.

**Parameters:**
- `path` - Path to unzipped EGF directory (containing manifest.json)
- `dangerously_load_unzipped_egf` - Must be True to acknowledge risks

**Returns:** An ephemeral EGF instance

**Raises:**
- `ValueError` - If `dangerously_load_unzipped_egf` is not True
- `EGFStructureError` - If directory structure is invalid

```python
from egf import EGF, EPHEMERAL_GRADING_ID

# Load from unzipped directory
egf = EGF.from_directory("./my_egf_dir", dangerously_load_unzipped_egf=True)

# Check if ephemeral
print(egf.is_ephemeral)  # True
print(egf.grading_id == EPHEMERAL_GRADING_ID)  # True

# Ephemeral EGFs have no hash or timestamp
print(egf.content_hash)  # None
print(egf.created_at)  # None

# Saving generates a new UUID
egf.save("output.egf")  # Prints warning, generates new grading_id
```

---

## Properties

| Property | Type | Description |
|----------|------|-------------|
| `egf_version` | `str` | EGF format version |
| `is_ephemeral` | `bool` | True if loaded from unzipped directory |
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
| `comparisons` | `list[Comparison]` | All comparison records |
| `comparison_ids` | `list[str]` | All comparison IDs |

---

## Methods

### add_llm_call()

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

---

### add_grade_result()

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
    comparison_ids: list[str] | None = None,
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
- `comparison_ids` - Optional list of comparison IDs that contributed to this grade

**Raises:** `ValueError` if submission_id already exists

---

### add_failed_grade()

```python
def add_failed_grade(
    submission_id: str,
    call_ids: list[str],
    error_code: str,
    error_message: str,
    fatal: bool = True,
    *,
    metadata: dict[str, Any] | None = None,
    comparison_ids: list[str] | None = None,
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
- `comparison_ids` - Optional list of comparison IDs attempted before failure

**Raises:** `ValueError` if submission_id already exists

---

### add_comparison()

```python
def add_comparison(
    comparison_id: str,
    submission_a: str,
    submission_b: str,
    winner: str | None,
    call_ids: list[str],
    compared_at: int,
    *,
    confidence: float | None = None,
    justification: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> EGF
```

Add a pairwise comparison record. Returns self for method chaining.

**Parameters:**
- `comparison_id` - Unique identifier for this comparison
- `submission_a` - First submission identifier (not validated against EDF)
- `submission_b` - Second submission identifier (not validated against EDF)
- `winner` - "a", "b", "tie", or None (inconclusive)
- `call_ids` - LLM call IDs that produced this comparison
- `compared_at` - Unix millisecond timestamp when comparison completed
- `confidence` - Optional confidence score in [0, 1]
- `justification` - Optional reasoning for the comparison result
- `metadata` - Optional algorithm-specific metadata

**Raises:**
- `ValueError` if comparison_id already exists
- `ValueError` if winner is not "a", "b", "tie", or None

**Note:** `submission_a` and `submission_b` can reference external anchors not in the EDF.

---

### get_llm_call()

```python
def get_llm_call(call_id: str) -> LLMCall
```

Get LLM call by ID.

**Raises:** `KeyError` if call_id not found

---

### get_grade()

```python
def get_grade(submission_id: str) -> GradeResult | FailedGradeResult
```

Get grade result by submission ID.

**Raises:** `KeyError` if submission_id not found

---

### get_comparison()

```python
def get_comparison(comparison_id: str) -> Comparison
```

Get comparison by ID.

**Raises:** `KeyError` if comparison_id not found

---

### save()

```python
def save(path: str | Path) -> None
```

Save the EGF to a file.

Sets `created_at` to current time and computes `content_hash`.

**Raises:**
- `ValueError` - If no grades have been added
- `EGFValidationError` - If grade distributions are invalid

---

### validate()

```python
def validate() -> list[str]
```

Validate the EGF data.

**Returns:** List of error messages (empty if valid)

---

### close()

```python
def close() -> None
```

Close the underlying ZIP file (for files opened with `EGF.open()`).
