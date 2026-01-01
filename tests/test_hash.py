"""Tests for content hash algorithm."""

import json
from pathlib import Path
from zipfile import ZipFile

from egf.hash import compute_content_hash, verify_content_hash


def test_compute_content_hash_single_grade(tmp_path: Path) -> None:
    """Test hash computation with a single grade file."""
    egf_path = tmp_path / "test.egf"
    grade_data = {"submission_id": "sub_001", "grade": 5}

    with ZipFile(egf_path, "w") as zf:
        zf.writestr(
            "grades/_index.json",
            json.dumps({"submission_ids": ["sub_001"], "failed_ids": []}),
        )
        zf.writestr("grades/sub_001.json", json.dumps(grade_data))

    with ZipFile(egf_path, "r") as zf:
        hash_result = compute_content_hash(zf)

    assert hash_result.startswith("sha256:")
    assert len(hash_result) == 7 + 64  # "sha256:" + 64 hex chars


def test_compute_content_hash_multiple_grades(tmp_path: Path) -> None:
    """Test hash computation with multiple grade files."""
    egf_path = tmp_path / "test.egf"

    with ZipFile(egf_path, "w") as zf:
        zf.writestr(
            "grades/_index.json",
            json.dumps({"submission_ids": ["a", "b", "c"], "failed_ids": []}),
        )
        for sub_id in ["a", "b", "c"]:
            zf.writestr(
                f"grades/{sub_id}.json",
                json.dumps({"submission_id": sub_id, "grade": 5}),
            )

    with ZipFile(egf_path, "r") as zf:
        hash_result = compute_content_hash(zf)

    assert hash_result.startswith("sha256:")


def test_compute_content_hash_with_failed_grades(tmp_path: Path) -> None:
    """Test hash computation includes failed grades."""
    egf_path = tmp_path / "test.egf"

    with ZipFile(egf_path, "w") as zf:
        zf.writestr(
            "grades/_index.json",
            json.dumps({"submission_ids": ["a"], "failed_ids": ["b"]}),
        )
        zf.writestr("grades/a.json", json.dumps({"submission_id": "a", "grade": 5}))
        zf.writestr(
            "grades/b.json",
            json.dumps({"submission_id": "b", "grade": None, "error": {}}),
        )

    with ZipFile(egf_path, "r") as zf:
        hash_result = compute_content_hash(zf)

    assert hash_result.startswith("sha256:")


def test_hash_deterministic(tmp_path: Path) -> None:
    """Test that hash computation is deterministic."""
    egf_path = tmp_path / "test.egf"

    with ZipFile(egf_path, "w") as zf:
        zf.writestr(
            "grades/_index.json",
            json.dumps({"submission_ids": ["sub_001"], "failed_ids": []}),
        )
        zf.writestr("grades/sub_001.json", json.dumps({"grade": 5}))

    with ZipFile(egf_path, "r") as zf:
        hash1 = compute_content_hash(zf)

    with ZipFile(egf_path, "r") as zf:
        hash2 = compute_content_hash(zf)

    assert hash1 == hash2


def test_hash_changes_with_content(tmp_path: Path) -> None:
    """Test that hash changes when content changes."""
    egf_path1 = tmp_path / "test1.egf"
    egf_path2 = tmp_path / "test2.egf"

    with ZipFile(egf_path1, "w") as zf:
        zf.writestr(
            "grades/_index.json",
            json.dumps({"submission_ids": ["sub_001"], "failed_ids": []}),
        )
        zf.writestr("grades/sub_001.json", json.dumps({"grade": 5}))

    with ZipFile(egf_path2, "w") as zf:
        zf.writestr(
            "grades/_index.json",
            json.dumps({"submission_ids": ["sub_001"], "failed_ids": []}),
        )
        zf.writestr("grades/sub_001.json", json.dumps({"grade": 6}))  # Different grade

    with ZipFile(egf_path1, "r") as zf:
        hash1 = compute_content_hash(zf)

    with ZipFile(egf_path2, "r") as zf:
        hash2 = compute_content_hash(zf)

    assert hash1 != hash2


def test_verify_content_hash(tmp_path: Path) -> None:
    """Test hash verification."""
    egf_path = tmp_path / "test.egf"

    with ZipFile(egf_path, "w") as zf:
        zf.writestr(
            "grades/_index.json",
            json.dumps({"submission_ids": ["sub_001"], "failed_ids": []}),
        )
        zf.writestr("grades/sub_001.json", json.dumps({"grade": 5}))

    with ZipFile(egf_path, "r") as zf:
        correct_hash = compute_content_hash(zf)

    with ZipFile(egf_path, "r") as zf:
        assert verify_content_hash(zf, correct_hash) is True
        assert verify_content_hash(zf, "sha256:wrong") is False


def test_hash_sorted_order(tmp_path: Path) -> None:
    """Test that files are hashed in sorted order."""
    # Create two EGFs with same files but added in different order
    egf_path1 = tmp_path / "test1.egf"
    egf_path2 = tmp_path / "test2.egf"

    # Add in order: a, b, c
    with ZipFile(egf_path1, "w") as zf:
        zf.writestr(
            "grades/_index.json",
            json.dumps({"submission_ids": ["a", "b", "c"], "failed_ids": []}),
        )
        for sub_id in ["a", "b", "c"]:
            zf.writestr(f"grades/{sub_id}.json", json.dumps({"id": sub_id}))

    # Add in order: c, a, b (but same index order)
    with ZipFile(egf_path2, "w") as zf:
        zf.writestr(
            "grades/_index.json",
            json.dumps({"submission_ids": ["a", "b", "c"], "failed_ids": []}),
        )
        for sub_id in ["c", "a", "b"]:
            zf.writestr(f"grades/{sub_id}.json", json.dumps({"id": sub_id}))

    with ZipFile(egf_path1, "r") as zf:
        hash1 = compute_content_hash(zf)

    with ZipFile(egf_path2, "r") as zf:
        hash2 = compute_content_hash(zf)

    # Hashes should be identical because sorting happens during hash computation
    assert hash1 == hash2
