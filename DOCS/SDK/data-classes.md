# EGF SDK Data Classes

This document covers all Pydantic data classes in the EGF SDK. For the main SDK reference, see [SDK.md](../SDK.md).

---

## Manifest Classes

### Manifest

Complete manifest.json structure.

| Field | Type | Description |
|-------|------|-------------|
| `egf_version` | `str` | EGF format version |
| `grading_id` | `str` | UUID for this grading run |
| `created_at` | `int` | Unix milliseconds timestamp |
| `source` | `Source` | Source EDF metadata |
| `grading_config` | `GradingConfig` | Grading configuration |
| `statistics` | `Statistics` | Computed statistics |
| `content_hash` | `str` | SHA-256 content hash |

### Source

Source EDF metadata.

| Field | Type | Description |
|-------|------|-------------|
| `task_id` | `str` | UUID of the source task |
| `content_hash` | `str` | SHA-256 hash of source EDF |
| `created_at` | `int` | Unix milliseconds timestamp |
| `max_grade` | `int` | Maximum grade value |

### GradingConfig

Grading configuration.

| Field | Type | Description |
|-------|------|-------------|
| `description` | `str` | Human-readable grading approach description |

### Statistics

Computed grading statistics.

| Field | Type | Description |
|-------|------|-------------|
| `submission_count` | `int` | Total number of submissions |
| `graded_count` | `int` | Successfully graded submissions |
| `total_llm_calls` | `int` | Total LLM API calls made |
| `total_input_tokens` | `int` | Sum of input tokens |
| `total_output_tokens` | `int` | Sum of output tokens |
| `total_comparisons` | `int` | Total pairwise comparisons (default: 0) |

---

## LLM Call Classes

### LLMCall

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

### LLMParameters

LLM call parameters.

| Field | Type | Description |
|-------|------|-------------|
| `temperature` | `float` | Sampling temperature |
| `max_tokens` | `int` | Maximum tokens in response |
| `top_p` | `float \| None` | Nucleus sampling parameter |
| `extra` | `dict` | Additional provider-specific parameters |

### LLMInput

LLM call input.

| Field | Type | Description |
|-------|------|-------------|
| `messages` | `list[Message]` | List of chat messages |
| `system` | `str \| None` | Optional system prompt |

### LLMOutput

LLM call output.

| Field | Type | Description |
|-------|------|-------------|
| `content` | `str` | Complete response text |
| `stop_reason` | `str` | Why generation stopped |

### LLMUsage

Token and latency usage.

| Field | Type | Description |
|-------|------|-------------|
| `input_tokens` | `int` | Tokens in the input |
| `output_tokens` | `int` | Tokens in the output |
| `latency_ms` | `int` | Round-trip time in milliseconds |
| `extra` | `dict` | Additional provider-specific usage metrics |

### Message

Chat message used in LLM input.

| Field | Type | Description |
|-------|------|-------------|
| `role` | `str` | Message role ("user" or "assistant") |
| `content` | `str` | Message content |

---

## Grade Classes

### GradeResult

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
| `comparison_ids` | `list[str]` | Contributing comparisons (default: []) |

### FailedGradeResult

Failed grading attempt.

| Field | Type | Description |
|-------|------|-------------|
| `submission_id` | `str` | Unique submission identifier |
| `call_ids` | `list[str]` | LLM calls attempted |
| `error` | `GradeError` | Error details |
| `metadata` | `dict` | Additional metadata |
| `comparison_ids` | `list[str]` | Comparisons attempted (default: []) |

### GradeError

Error information for failed grades.

| Field | Type | Description |
|-------|------|-------------|
| `code` | `str` | Machine-readable error code |
| `message` | `str` | Human-readable description |
| `fatal` | `bool` | Whether error is recoverable |

---

## Index Classes

### LLMCallIndex

Index of LLM calls (from `llm_calls/_index.json`).

| Field | Type | Description |
|-------|------|-------------|
| `call_ids` | `list[str]` | List of all LLM call IDs |

### GradeIndex

Index of grades (from `grades/_index.json`).

| Field | Type | Description |
|-------|------|-------------|
| `submission_ids` | `list[str]` | IDs of successfully graded submissions |
| `failed_ids` | `list[str]` | IDs of failed grading attempts |

### ComparisonIndex

Index of comparisons (from `comparisons/_index.json`).

| Field | Type | Description |
|-------|------|-------------|
| `comparison_ids` | `list[str]` | List of all comparison IDs |

---

## Comparison Classes

### Comparison

Pairwise comparison record.

| Field | Type | Description |
|-------|------|-------------|
| `comparison_id` | `str` | Unique identifier |
| `submission_a` | `str` | First submission identifier |
| `submission_b` | `str` | Second submission identifier |
| `winner` | `str \| None` | "a", "b", "tie", or None |
| `call_ids` | `list[str]` | LLM calls that produced this comparison |
| `compared_at` | `int` | Unix milliseconds timestamp |
| `confidence` | `float \| None` | Confidence score [0, 1] |
| `justification` | `str \| None` | Reasoning for the comparison result |
| `metadata` | `dict` | Algorithm-specific metadata |

**Note:** `submission_a` and `submission_b` are not validated against the EDF. This allows comparing against external anchors (reference essays, synthetic exemplars, or submissions from other datasets).
