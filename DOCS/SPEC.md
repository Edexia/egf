# EGF Specification

This document defines the Edexia Grading File (.egf) format for storing LLM grading results. For the Python SDK, see [SDK.md](SDK.md). For CLI tools, see [CLI.md](CLI.md).

---

## Purpose

An EGF file is a ZIP archive containing the complete record of an LLM-based grading run against an Edexia Data Format (.edf) package. One EGF represents one grading session for one task.

An EGF captures:
- A registry of LLM calls that contributed to grading outcomes
- Per-submission grading results including grade, probability distribution, justification, and traceability to specific LLM calls

The EDF contains ground truth grades and human-marker noise distributions. The EGF contains LLM-predicted grades and LLM uncertainty distributions. Comparing these enables evaluation of LLM grading accuracy.

---

## Do's and Don'ts

**Do:**
- Create one EGF per grading run with a unique grading_id
- Include all LLM calls that contributed to grading outcomes
- Validate against the source EDF before distribution
- Store LLM uncertainty in grade_distribution
- Use freeform grading_config.description for experiment notes

**Don't:**
- Put ground truth in the metadata field. EGF files store LLM-predicted outputs only. Ground truth belongs exclusively in the source EDF. Including ground truth can cause data leakage and invalidate evaluation results.
- Log transient API errors (429s, retries). Only successful calls that produced usable results belong in the archive.
- Modify an EGF after creation. Re-grading should produce a new EGF with a new grading_id.

---

## File Structure

```
grading.egf
├── manifest.json
├── llm_calls/
│   ├── _index.json
│   └── {call_id}.json
└── grades/
    ├── _index.json
    └── {submission_id}.json
```

The manifest.json file is required. The llm_calls/_index.json and grades/_index.json files are required (may list empty arrays). Each LLM call and graded submission must have a corresponding JSON file.

---

## Cookbook: Common Patterns

### Minimal Valid EGF

```
minimal.egf
├── manifest.json
├── llm_calls/
│   ├── _index.json      # {"call_ids": ["call_001"]}
│   └── call_001.json
└── grades/
    ├── _index.json      # {"submission_ids": ["student_a"], "failed_ids": []}
    └── student_a.json
```

### EGF with Failed Grades

When a submission cannot be graded (e.g., content policy violation), create a failed grade record with null values and an error object:

```json
{
  "submission_id": "student_x",
  "grade": null,
  "grade_distribution": null,
  "call_ids": ["call_100"],
  "graded_at": null,
  "error": {
    "code": "content_policy_violation",
    "message": "Submission content triggered safety filters",
    "fatal": true
  }
}
```

List the submission_id in `grades/_index.json` under `failed_ids`.

### Multi-Pass Grading

For consensus or ensemble grading, record all LLM calls and reference them in the grade result:

```json
{
  "submission_id": "student_a",
  "grade": 15,
  "grade_distribution": [0.0, 0.0, ..., 0.7, 0.2, 0.1],
  "call_ids": ["call_001", "call_002", "call_003"],
  "metadata": {
    "pass_grades": [15, 15, 14],
    "strategy": "majority_vote"
  }
}
```

---

## Validation Rules Summary

**Structural:** manifest.json, llm_calls/_index.json, and grades/_index.json must exist. All referenced files must exist.

**Consistency:** Call and submission counts must match. All call_ids referenced in grades must exist. Grades must be in [0, max_grade].

**Distribution:** Each grade_distribution must have length max_grade + 1, contain non-negative values, and sum to 1.0.

**Source:** When validating against an EDF, task_id, content_hash, created_at, and max_grade must match. All submission_ids must exist in the source.

---

## Granular Documentation

For detailed specifications:

- [SPEC/manifest.md](SPEC/manifest.md) - Manifest format and fields
- [SPEC/llm-calls.md](SPEC/llm-calls.md) - LLM call records
- [SPEC/grades.md](SPEC/grades.md) - Grade result format
- [SPEC/validation.md](SPEC/validation.md) - Full validation rules
- [SPEC/content-hash.md](SPEC/content-hash.md) - Content hash algorithm
- [SPEC/types.md](SPEC/types.md) - Type definitions and invariants

---

## Related Documentation

- [SDK.md](SDK.md) - Python SDK reference
- [CLI.md](CLI.md) - Command line interface
