# EGF Grade Records

This document defines the structure of grade records. For type definitions, see [types.md](types.md). For an overview, see [SPEC.md](../SPEC.md).

---

## Index File

The file `grades/_index.json` lists all submission IDs.

```json
{
  "submission_ids": ["student_a_2024", "student_b_2024", "student_c_2024"],
  "failed_ids": ["student_d_2024"]
}
```

- **submission_ids**: List of successfully graded submission IDs.
- **failed_ids**: List of submission IDs that could not be graded due to errors.

The combined length of submission_ids and failed_ids must equal submission_count in the manifest.

---

## Successful Grade Record

Each file `grades/{submission_id}.json` contains the grading result for one submission.

```json
{
  "submission_id": "student_a_2024",
  "grade": 15,
  "confidence": 0.85,
  "grade_distribution": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.05, 0.15, 0.5, 0.2, 0.1, 0, 0, 0],
  "justification": "The submission demonstrates strong understanding of...",
  "call_ids": ["call_042", "call_043", "call_044"],
  "graded_at": 1736942450000,
  "metadata": {}
}
```

---

## Field Definitions

**submission_id** (SubmissionId): Must match the filename and the submission_id in the source EDF.

**grade** (Grade): The best/final grade as an integer in [0, max_grade].

**confidence** (Probability, optional): Confidence score in [0, 1] representing the grader's certainty.

**grade_distribution** (ProbabilityDistribution): Array of length max_grade + 1 representing the probability distribution over possible grades. Index i contains the probability of grade i. All values must be non-negative and sum to 1.0 (within floating-point tolerance of 0.0001).

**justification** (string | null, optional): Human-readable explanation for the grade.

**call_ids** (CallId[]): Array of call_id values from llm_calls/ that contributed to this grade. Enables full traceability.

**graded_at** (UnixMillis): Unix millisecond timestamp when grading completed for this submission.

**metadata** (Record<string, unknown>): Object for strategy-specific metadata (e.g., intermediate grades from ensemble methods).

---

## Grade Distribution Semantics

The grade_distribution represents the LLM grader's uncertainty about the correct grade. Unlike the EDF's three-tier distribution (optimistic/expected/pessimistic) which models human marker noise, this single distribution represents the LLM's epistemic uncertainty given the submission and rubric.

A high-confidence grade will have a sharp distribution (most probability mass on one or two adjacent grades). A low-confidence grade will have a flatter distribution spread across multiple grades.

---

## Failed Grade Record

For submissions that could not be graded, a partial record should still be created:

```json
{
  "submission_id": "student_d_2024",
  "grade": null,
  "confidence": null,
  "grade_distribution": null,
  "justification": null,
  "call_ids": ["call_100", "call_101"],
  "graded_at": null,
  "error": {
    "code": "content_policy_violation",
    "message": "Submission content triggered safety filters",
    "fatal": true
  },
  "metadata": {}
}
```

The **error** object contains:
- **code** (string): Machine-readable error code
- **message** (string): Human-readable description
- **fatal** (boolean): Whether the error is recoverable

---

## Metadata Warning

The metadata field MUST NOT contain:
- Ground truth grades from the source EDF
- Human-assigned grades or scores
- Any data derived from or correlated with ground truth
- Pre-computed accuracy metrics that embed ground truth

EGF files store LLM-predicted outputs only. Ground truth data belongs exclusively in the source EDF. Mixing ground truth into EGF metadata compromises evaluation integrity and can lead to data leakage.
