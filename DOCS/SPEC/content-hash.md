# EGF Content Hash Algorithm

This document defines the content hash algorithm used in EGF files. For an overview, see [SPEC.md](../SPEC.md).

---

## Purpose

The content_hash in the manifest covers grading outputs to detect tampering or corruption. It answers the question "did the grading outputs change?" rather than "was the grading process identical?"

Two runs with identical grades but different latencies should produce the same content hash.

---

## Algorithm

1. Collect all grade files: `grades/{submission_id}.json` for each submission_id in _index.json (including failed_ids).

2. Sort the file paths alphabetically.

3. For each file in sorted order, append to a byte buffer:
   - The file path encoded as UTF-8
   - A null byte (0x00)
   - The raw file contents
   - A null byte (0x00)

4. Compute the SHA-256 hash of the concatenated buffer.

5. Format as "sha256:" followed by the 64-character lowercase hexadecimal digest.

---

## Scope

The content hash includes only grade files. LLM call files (llm_calls/*.json) are excluded because they contain operational details (latency, timestamps) that may vary without affecting grading outcomes.

This design allows comparing grading results across runs even when operational characteristics differ.
