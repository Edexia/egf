"""Content hash algorithm for EGF files.

Implements the algorithm defined in EGF Spec Section 5.
"""

from __future__ import annotations

import hashlib
import json
from zipfile import ZipFile


def compute_content_hash(zipfile: ZipFile) -> str:
    """Compute SHA-256 content hash per EGF Spec Section 5.

    Algorithm:
    1. Collect all grade files: grades/{submission_id}.json
    2. Sort file paths alphabetically (lexicographic byte order)
    3. For each file: append path + 0x00 + contents + 0x00
    4. Compute SHA-256 of concatenated buffer
    5. Return "sha256:" + 64-char lowercase hex digest

    Note: llm_calls/ are excluded from the hash because they contain
    operational details (latency, timestamps) that may vary without
    affecting grading outcomes.

    Args:
        zipfile: Open ZipFile object containing the EGF archive.

    Returns:
        Content hash string in format "sha256:<64 hex chars>".
    """
    # Get grade index
    index_data = zipfile.read("grades/_index.json")
    index = json.loads(index_data)

    # Collect all grade file paths (successful + failed)
    all_ids: list[str] = index.get("submission_ids", []) + index.get("failed_ids", [])
    paths = [f"grades/{sub_id}.json" for sub_id in all_ids]

    # Sort alphabetically (lexicographic byte order)
    paths.sort()

    # Build hash buffer
    buffer = bytearray()
    for path in paths:
        # Append path encoded as UTF-8
        buffer.extend(path.encode("utf-8"))
        # Append null byte separator
        buffer.append(0x00)
        # Append file contents
        buffer.extend(zipfile.read(path))
        # Append null byte separator
        buffer.append(0x00)

    # Compute SHA-256 hash
    digest = hashlib.sha256(buffer).hexdigest().lower()
    return f"sha256:{digest}"


def verify_content_hash(zipfile: ZipFile, expected_hash: str) -> bool:
    """Verify that content hash matches expected value.

    Args:
        zipfile: Open ZipFile object containing the EGF archive.
        expected_hash: Expected hash string to compare against.

    Returns:
        True if hashes match, False otherwise.
    """
    actual = compute_content_hash(zipfile)
    return actual == expected_hash
