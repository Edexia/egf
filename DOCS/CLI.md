# EGF CLI Reference

Command-line interface for working with Edexia Grading File (.egf) archives.

## Installation

```bash
uv add git+https://github.com/10decikelvin/egf
```

## Commands

### `egf info`

Display summary information about an EGF file.

```bash
egf info <file>
```

**Arguments:**
- `<file>` - Path to the .egf file

**Output includes:**
- EGF version and Grading ID
- Creation timestamp and content hash
- Source EDF reference (task_id, content_hash, created, max_grade)
- Grading configuration description
- Statistics (submission count, graded count, failed count, LLM calls, token usage)

**Example:**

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

**Exit codes:**
- `0` - Success
- `1` - File not found or invalid

---

### `egf validate`

Validate an EGF file for structural integrity, consistency, and optionally against a source EDF.

```bash
egf validate <file> [--edf <edf_path>]
```

**Arguments:**
- `<file>` - Path to the .egf file

**Options:**
- `--edf <path>` - Path to source .edf file for cross-validation

**Validation checks:**

1. **Structural validation:**
   - Required files exist (manifest.json, llm_calls/_index.json, grades/_index.json)
   - All JSON files are valid
   - All referenced LLM call and grade files exist

2. **Consistency validation:**
   - LLM call count matches index
   - Submission count matches statistics
   - All call_ids referenced in grades exist
   - Grades are within valid range [0, max_grade]

3. **Distribution validation:**
   - Grade distributions have correct length (max_grade + 1)
   - All probabilities are non-negative
   - Distributions sum to 1.0 (within tolerance)

4. **EDF cross-validation (when --edf provided):**
   - task_id matches source EDF
   - content_hash matches source EDF
   - created_at matches source EDF
   - max_grade matches source EDF
   - All submission_ids exist in source EDF

**Example:**

```bash
$ egf validate grading.egf
Valid: grading.egf
  Grading ID: 7c9e6679-7425-40de-944b-e07fc1f90ae7
  Submissions: 150 graded, 0 failed

$ egf validate grading.egf --edf task.edf
Valid: grading.egf
  Grading ID: 7c9e6679-7425-40de-944b-e07fc1f90ae7
  Submissions: 150 graded, 0 failed
```

**Exit codes:**
- `0` - Validation passed
- `1` - Validation failed (errors printed to stderr)

---

### `egf view`

Start an interactive web viewer for exploring EGF contents.

```bash
egf view <file> [-p <port>] [--no-browser]
```

**Arguments:**
- `<file>` - Path to the .egf file

**Options:**
- `-p, --port <port>` - Port to serve on (default: 8080). If the port is in use, the next available port will be used automatically.
- `--no-browser` - Don't open browser automatically

**Features:**
- Overview dashboard with statistics
- Browse all grades with filtering
- View detailed grade information including:
  - Grade value and confidence
  - Full probability distribution
  - Justification text
  - Links to contributing LLM calls
- Browse all LLM calls
- View full LLM call details including:
  - Model and parameters
  - Complete input (system prompt and messages)
  - Full output text
  - Token usage and latency
- Noise analysis tab showing LLM uncertainty:
  - Aggregate distribution of probability mass relative to mode
  - Per-grade breakdowns showing how concentrated or spread the LLM's confidence is
  - Total aggregate across all graded samples

**Example:**

```bash
$ egf view grading.egf
Starting EGF viewer for: /path/to/grading.egf
Open http://localhost:8080 in your browser
Press Ctrl+C to stop

$ egf view grading.egf -p 3000 --no-browser
Starting EGF viewer for: /path/to/grading.egf
Open http://localhost:3000 in your browser
Press Ctrl+C to stop
```

**Exit codes:**
- `0` - Server stopped normally (Ctrl+C)
- `1` - Error starting server

---

## Global Options

All commands support:
- `-h, --help` - Show help message

## See Also

- [SDK Reference](SDK.md) - Python SDK documentation
- [EGF Specification](SPEC.md) - File format specification
