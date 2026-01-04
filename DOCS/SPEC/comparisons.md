# Comparisons Specification

Pairwise comparison records for comparison-based grading algorithms.

---

## Overview

The `comparisons/` folder stores pairwise comparison results. This supports grading algorithms that determine grades by comparing submissions against each other or against anchor submissions.

**Key design:** `submission_a` and `submission_b` are not validated against the EDF. This allows:
- Comparing against external anchor essays
- Using synthetic/LLM-generated exemplar responses
- Cross-dataset comparisons

---

## Folder Structure

```
comparisons/
├── _index.json
├── comp_001.json
├── comp_002.json
└── ...
```

The folder is **optional**. Missing folder = no comparisons (backwards compatible).

---

## Index Schema

`comparisons/_index.json`:

```json
{
  "comparison_ids": ["comp_001", "comp_002"]
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| comparison_ids | string[] | Yes | List of all comparison IDs |

---

## Comparison Schema

`comparisons/{comparison_id}.json`:

```json
{
  "comparison_id": "comp_001",
  "submission_a": "student_alice",
  "submission_b": "anchor_grade_15",
  "winner": "b",
  "call_ids": ["call_010"],
  "compared_at": 1736942400000,
  "confidence": 0.85,
  "justification": "Anchor demonstrates stronger argument structure",
  "metadata": {}
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| comparison_id | string | Yes | Unique identifier |
| submission_a | string | Yes | First submission identifier |
| submission_b | string | Yes | Second submission identifier |
| winner | "a" \| "b" \| "tie" \| null | Yes | Comparison result |
| call_ids | string[] | Yes | LLM calls that produced this comparison |
| compared_at | integer | Yes | Unix timestamp (milliseconds) |
| confidence | number \| null | No | Confidence score [0, 1] |
| justification | string \| null | No | Reasoning for the comparison result |
| metadata | object | No | Additional algorithm-specific data |

---

## Winner Values

| Value | Meaning |
|-------|---------|
| "a" | submission_a is better |
| "b" | submission_b is better |
| "tie" | Submissions are equivalent |
| null | Comparison inconclusive |

---

## Linking Comparisons to Grades

Grade results can reference comparisons via `comparison_ids`:

```json
{
  "submission_id": "student_alice",
  "grade": 12,
  "grade_distribution": [0.0, ..., 0.6, 0.3, 0.1],
  "call_ids": ["call_010", "call_011"],
  "comparison_ids": ["comp_001", "comp_002"],
  "graded_at": 1736942500000
}
```

---

## Validation Rules

1. **Structural:** If `comparisons/_index.json` exists, each listed comparison_id must have a corresponding JSON file
2. **Consistency:**
   - `total_comparisons` in manifest must equal length of comparison_ids
   - All `call_ids` in comparisons must exist in `llm_calls/_index.json`
   - All `comparison_ids` in grades must exist in `comparisons/_index.json`
3. **No EDF validation:** `submission_a` and `submission_b` are NOT validated against EDF submissions

---

## Use Cases

### Anchor-Based Grading

Compare each submission against known anchor essays at different grade levels:

```
comp_001: student_a vs anchor_grade_20 → winner: b
comp_002: student_a vs anchor_grade_15 → winner: a
comp_003: student_a vs anchor_grade_10 → winner: a
→ student_a grade: ~12-14
```

### Tournament/Ranking

Compare submissions pairwise to establish a ranking:

```
comp_001: student_a vs student_b → winner: a
comp_002: student_a vs student_c → winner: a
comp_003: student_b vs student_c → winner: b
→ Ranking: student_a > student_b > student_c
```

### Calibration

Use comparisons to calibrate LLM scoring:

```
comp_001: known_15 vs known_18 → winner: b (validates LLM understanding)
```
