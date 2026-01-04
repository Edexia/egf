# egf info Command

Display summary information about an EGF file. For an overview of all commands, see [CLI.md](../CLI.md).

---

## Usage

```bash
egf info <file>
```

**Arguments:**
- `<file>` - Path to the .egf file

---

## Output

The command displays:

- EGF version and Grading ID
- Creation timestamp and content hash
- Source EDF reference (task_id, content_hash, created, max_grade)
- Grading configuration description
- Statistics (submission count, graded count, failed count, LLM calls, token usage)

---

## Example

```bash
$ egf info grading.egf
EGF Version:     1.0.0
Grading ID:      7c9e6679-7425-40de-944b-e07fc1f90ae7
Created:         2024-01-15T10:00:00+00:00
Content Hash:    sha256:a1b2c3d4...

Source EDF:
  Task ID:       550e8400-e29b-41d4-a716-446655440000
  Content Hash:  sha256:e5f6g7h8...
  Created:       2024-01-14T09:00:00+00:00
  Max Grade:     20

Grading Config:
  Consensus grading with Claude Sonnet. 3 passes per submission.

Statistics:
  Submissions:   150
  Graded:        150
  Failed:        0
  LLM Calls:     450
  Input Tokens:  1,250,000
  Output Tokens: 375,000
```

---

## Exit Codes

- `0` - Success
- `1` - File not found or invalid
