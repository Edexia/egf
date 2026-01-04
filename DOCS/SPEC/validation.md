# EGF Validation Rules

This document defines all validation checks for EGF files. For an overview, see [SPEC.md](../SPEC.md).

---

## Structural Validation

These checks verify the file structure is correct:

- manifest.json must exist and be valid JSON.
- llm_calls/_index.json must exist and be valid JSON.
- grades/_index.json must exist and be valid JSON.
- For each ID in llm_calls/_index.json, llm_calls/{id}.json must exist.
- For each ID in grades/_index.json (both submission_ids and failed_ids), grades/{id}.json must exist.

---

## Consistency Validation

These checks verify internal data consistency:

- All call_ids referenced in grade files must exist in llm_calls/_index.json.
- len(call_ids) in llm_calls/_index.json must equal total_llm_calls in the manifest.
- The sum of len(submission_ids) + len(failed_ids) must equal submission_count in the manifest.
- len(submission_ids) must equal graded_count in the manifest.
- Each grade must be in [0, max_grade] or null (for failed submissions).

---

## Grade Distribution Validation

These checks verify probability distributions are valid:

- Each grade_distribution must be an array of length max_grade + 1.
- All values must be non-negative.
- Values must sum to 1.0 (tolerance: 0.0001).

---

## Source Validation

When an EGF is validated alongside its source EDF, these checks apply:

- source.task_id must match the EDF's task_id.
- source.content_hash must match the EDF's content_hash.
- source.created_at must match the EDF's created_at.
- source.max_grade must match the EDF's max_grade.
- All submission_ids in the EGF must exist in the EDF.

---

## Type Invariants

For a complete list of type invariants that must hold, see [types.md](types.md).
