# EGF CLI Reference

This document covers command-line tools for working with EGF files. For Python SDK usage, see [SDK.md](SDK.md). For file format details, see [SPEC.md](SPEC.md).

---

## Installation

```bash
uv add git+https://github.com/Edexia/egf
```

---

## Do's and Don'ts

**Do:**
- Use `egf validate --edf` for production workflows to ensure EGF matches its source
- Use `egf view` to debug LLM outputs and inspect grade distributions
- Check exit codes in scripts (0 = success, 1 = failure)

**Don't:**
- Skip validation before distributing EGF files
- Assume validation passed without the `--edf` flag - that only checks internal consistency

---

## Commands Overview

| Command | Purpose |
|---------|---------|
| `egf info` | Display file summary |
| `egf validate` | Check file integrity |
| `egf view` | Interactive web viewer |

---

## Cookbook: Common Workflows

### Quick file inspection

```bash
egf info grading.egf
```

Shows grading ID, source EDF reference, statistics, and configuration.

### Validate before upload

```bash
egf validate grading.egf --edf task.edf
```

Performs full validation including cross-checking against the source EDF.

### Debug a specific grade

```bash
egf view grading.egf
```

Opens the web viewer where you can browse grades, view distributions, and inspect the LLM calls that produced each grade.

### Batch validation in CI

```bash
for f in *.egf; do
    egf validate "$f" --edf source.edf || exit 1
done
```

---

## Command Summaries

### egf info

Display summary information about an EGF file.

```bash
egf info <file>
```

### egf validate

Validate structural integrity, consistency, and optionally against source EDF.

```bash
egf validate <file> [--edf <path>]
```

### egf view

Start interactive web viewer.

```bash
egf view <file> [-p <port>] [--no-browser]
```

---

## Granular Documentation

For detailed command reference:

- [CLI/info.md](CLI/info.md) - egf info details
- [CLI/validate.md](CLI/validate.md) - egf validate details
- [CLI/view.md](CLI/view.md) - egf view details

---

## Global Options

All commands support:
- `-h, --help` - Show help message

---

## Related Documentation

- [SDK.md](SDK.md) - Python SDK reference
- [SPEC.md](SPEC.md) - File format specification
