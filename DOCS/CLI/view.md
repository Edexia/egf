# egf view Command

Start an interactive web viewer for exploring EGF contents. For an overview of all commands, see [CLI.md](../CLI.md).

---

## Usage

```bash
egf view <file> [-p <port>] [--no-browser]
```

**Arguments:**
- `<file>` - Path to the .egf file

**Options:**
- `-p, --port <port>` - Port to serve on (default: 8080). If the port is in use, the next available port will be used automatically.
- `--no-browser` - Don't open browser automatically

---

## Features

**Overview dashboard:**
- Grading summary statistics
- Source EDF information
- Token usage totals

**Grades browser:**
- Filter and search grades
- Sort by grade, confidence, or submission ID
- View grade distributions as charts

**Grade detail view:**
- Grade value and confidence
- Full probability distribution visualization
- Justification text
- Links to contributing LLM calls

**LLM calls browser:**
- Browse all recorded LLM calls
- Filter by model or call ID

**LLM call detail view:**
- Model and parameters
- Complete input (system prompt and messages)
- Full output text
- Token usage and latency

**Noise analysis:**
- Aggregate distribution of probability mass relative to mode
- Per-grade breakdowns showing how concentrated or spread the LLM's confidence is
- Total aggregate across all graded samples

---

## Examples

Default usage (port 8080, opens browser):

```bash
$ egf view grading.egf
Starting EGF viewer for: /path/to/grading.egf
Open http://localhost:8080 in your browser
Press Ctrl+C to stop
```

Custom port, no browser:

```bash
$ egf view grading.egf -p 3000 --no-browser
Starting EGF viewer for: /path/to/grading.egf
Open http://localhost:3000 in your browser
Press Ctrl+C to stop
```

---

## Exit Codes

- `0` - Server stopped normally (Ctrl+C)
- `1` - Error starting server
