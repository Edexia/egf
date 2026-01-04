# egf validate Command

Validate an EGF file for structural integrity, consistency, and optionally against a source EDF. For an overview of all commands, see [CLI.md](../CLI.md).

---

## Usage

```bash
egf validate <file> [--edf <edf_path>]
```

**Arguments:**
- `<file>` - Path to the .egf file

**Options:**
- `--edf <path>` - Path to source .edf file for cross-validation

---

## Validation Checks

The command performs four levels of validation:

**1. Structural validation:**
- Required files exist (manifest.json, llm_calls/_index.json, grades/_index.json)
- All JSON files are valid
- All referenced LLM call and grade files exist

**2. Consistency validation:**
- LLM call count matches index
- Submission count matches statistics
- All call_ids referenced in grades exist
- Grades are within valid range [0, max_grade]

**3. Distribution validation:**
- Grade distributions have correct length (max_grade + 1)
- All probabilities are non-negative
- Distributions sum to 1.0 (within tolerance)

**4. EDF cross-validation (when --edf provided):**
- task_id matches source EDF
- content_hash matches source EDF
- created_at matches source EDF
- max_grade matches source EDF
- All submission_ids exist in source EDF

---

## Examples

Basic validation:

```bash
$ egf validate grading.egf
Valid: grading.egf
  Grading ID: 7c9e6679-7425-40de-944b-e07fc1f90ae7
  Submissions: 150 graded, 0 failed
```

With source EDF cross-validation:

```bash
$ egf validate grading.egf --edf task.edf
Valid: grading.egf
  Grading ID: 7c9e6679-7425-40de-944b-e07fc1f90ae7
  Submissions: 150 graded, 0 failed
```

Validation failure:

```bash
$ egf validate bad.egf
Invalid: bad.egf
  - Grade distribution for student_a does not sum to 1.0 (got 0.95)
  - Submission student_x references non-existent call_id: call_999
```

---

## Exit Codes

- `0` - Validation passed
- `1` - Validation failed (errors printed to stderr)
