# EGF Manifest Format

This document defines the manifest.json file structure. For type definitions, see [types.md](types.md). For an overview, see [SPEC.md](../SPEC.md).

---

## Structure

The manifest declares the structure, contents, and provenance of the grading run.

```json
{
  "egf_version": "1.0.0",
  "grading_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "created_at": 1736942400000,
  "source": {
    "task_id": "550e8400-e29b-41d4-a716-446655440000",
    "content_hash": "sha256:a1b2c3d4...",
    "created_at": 1736856000000,
    "max_grade": 20
  },
  "grading_config": {
    "description": "Consensus grading with Claude Sonnet. 3 independent passes per submission, majority vote for final grade. Temperature 0 for reproducibility."
  },
  "statistics": {
    "submission_count": 150,
    "graded_count": 150,
    "total_llm_calls": 450,
    "total_input_tokens": 1250000,
    "total_output_tokens": 375000
  },
  "content_hash": "sha256:..."
}
```

---

## Field Definitions

**egf_version** (SemVer): Semantic version of the EGF specification.

**grading_id** (UUID): UUID v4 uniquely identifying this grading run.

**created_at** (UnixMillis): Unix millisecond timestamp when grading completed.

**source.task_id** (UUID): The task_id from the source EDF file.

**source.content_hash** (SHA256Hash): The content_hash from the source EDF file. This enables verification that the correct EDF was used.

**source.created_at** (UnixMillis): The created_at timestamp from the source EDF file. Together with content_hash, this uniquely identifies the source.

**source.max_grade** (Grade): Copied from the source EDF for validation convenience.

**grading_config.description** (string): Freeform description of the grading approach, models used, parameters, and any experimental notes. This field is intended for human readers and experiment tracking.

**statistics.submission_count** (number): Number of submissions in the source EDF.

**statistics.graded_count** (number): Number of submissions successfully graded. May be less than submission_count if errors occurred.

**statistics.total_llm_calls** (number): Total number of LLM API calls made.

**statistics.total_input_tokens** (number): Sum of input tokens across all calls.

**statistics.total_output_tokens** (number): Sum of output tokens across all calls.

**content_hash** (SHA256Hash): SHA-256 hash of grading outputs. See [content-hash.md](content-hash.md).

---

## Extensibility

For custom manifest-level data, use the `x-` prefix convention:

```json
{
  "egf_version": "1.0.0",
  "grading_id": "...",
  "x-myorg-experiment-id": "exp_2024_001",
  "x-myorg-gpu-hours": 12.5
}
```

The following top-level keys are reserved for future use:
- `extensions`: Object for official specification extensions
- `experimental`: Object for experimental features under development

Implementations must not use these keys for custom purposes.

---

## Version Handling

The egf_version field uses semantic versioning (MAJOR.MINOR.PATCH):

- **MAJOR**: Breaking changes. Readers should reject files with a higher major version than they support.
- **MINOR**: Backward-compatible additions. New optional fields may be added. Readers should ignore unrecognized fields.
- **PATCH**: Clarifications and bug fixes to the specification. No structural changes.

Implementations should parse the version string and validate compatibility before processing.
