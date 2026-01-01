"""Tests for EDF integration (reference_edf and validate_against_edf)."""

from pathlib import Path
from zipfile import ZipFile

import pytest
from edf import EDF as SourceEDF  # noqa: N811

from egf import EGF
from egf.validation import validate_against_edf


class TestReferenceEDF:
    """Tests for EGF.reference_edf()."""

    def test_reference_edf_basic(self, sample_edf_path: Path) -> None:
        # First open the EDF to get its actual values
        with SourceEDF.open(sample_edf_path) as edf:
            expected_hash = edf.content_hash
            expected_created_at = edf.created_at

        egf = EGF.reference_edf(sample_edf_path)

        assert egf.source.task_id == "550e8400-e29b-41d4-a716-446655440000"
        assert egf.source.content_hash == expected_hash
        assert egf.source.created_at == expected_created_at
        assert egf.source.max_grade == 20
        assert egf.grading_config.description == ""

    def test_reference_edf_with_description(self, sample_edf_path: Path) -> None:
        egf = EGF.reference_edf(sample_edf_path, "Grading with Claude Sonnet")

        assert egf.grading_config.description == "Grading with Claude Sonnet"

    def test_reference_edf_file_not_found(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            EGF.reference_edf(tmp_path / "nonexistent.edf")


class TestValidateAgainstEDF:
    """Tests for validate_against_edf()."""

    def test_validate_matching_source(self, sample_edf_path: Path, tmp_path: Path) -> None:
        # Create an EGF that matches the EDF
        egf = EGF.reference_edf(sample_edf_path, "Test grading")
        egf.add_llm_call(
            call_id="call_001",
            timestamp=1736942400000,
            model="claude",
            temperature=0.0,
            max_tokens=100,
            messages=[{"role": "user", "content": "Grade"}],
            output_content="Grade: 15",
            stop_reason="end_turn",
            input_tokens=100,
            output_tokens=50,
            latency_ms=500,
        )
        egf.add_grade_result(
            submission_id="alice",  # Exists in EDF
            grade=15,
            grade_distribution=[0.0] * 15 + [1.0] + [0.0] * 5,
            call_ids=["call_001"],
            graded_at=1736942400000,
        )
        egf.save(tmp_path / "grading.egf")

        with EGF.open(tmp_path / "grading.egf") as loaded:
            errors = validate_against_edf(loaded, sample_edf_path)

        assert errors == []

    def test_validate_task_id_mismatch(self, tmp_path: Path) -> None:
        # Create EDF with known task_id
        edf_path = tmp_path / "source.edf"
        edf = SourceEDF(
            max_grade=20,
            task_id="550e8400-e29b-41d4-a716-446655440000",
        )
        dist = [0.0] * 21
        dist[15] = 1.0
        edf.add_submission(
            submission_id="alice",
            grade=15,
            optimistic=dist.copy(),
            expected=dist.copy(),
            pessimistic=dist.copy(),
            content="Content",
        )
        edf.save(edf_path)

        # Create EGF with different task_id
        egf = EGF(
            source_task_id="different-task-id",
            source_content_hash="sha256:" + "e" * 64,
            source_created_at=1736856000000,
            max_grade=20,
            grading_description="Test",
        )
        egf.add_grade_result(
            submission_id="alice",
            grade=15,
            grade_distribution=[0.0] * 15 + [1.0] + [0.0] * 5,
            call_ids=[],
            graded_at=1736942400000,
        )
        egf.save(tmp_path / "grading.egf")

        with EGF.open(tmp_path / "grading.egf") as loaded:
            errors = validate_against_edf(loaded, edf_path)

        assert any("task_id mismatch" in e for e in errors)

    def test_validate_content_hash_mismatch(
        self, sample_edf_path: Path, tmp_path: Path
    ) -> None:
        # Create EGF with matching task_id but different content_hash
        egf = EGF(
            source_task_id="550e8400-e29b-41d4-a716-446655440000",
            source_content_hash="sha256:" + "f" * 64,  # Different hash
            source_created_at=1736856000000,
            max_grade=20,
            grading_description="Test",
        )
        egf.add_grade_result(
            submission_id="alice",
            grade=15,
            grade_distribution=[0.0] * 15 + [1.0] + [0.0] * 5,
            call_ids=[],
            graded_at=1736942400000,
        )
        egf.save(tmp_path / "grading.egf")

        with EGF.open(tmp_path / "grading.egf") as loaded:
            errors = validate_against_edf(loaded, sample_edf_path)

        assert any("content_hash mismatch" in e for e in errors)

    def test_validate_created_at_mismatch(
        self, sample_edf_path: Path, tmp_path: Path
    ) -> None:
        # Create EGF with matching task_id but different created_at
        egf = EGF(
            source_task_id="550e8400-e29b-41d4-a716-446655440000",
            source_content_hash="sha256:" + "e" * 64,  # Same hash
            source_created_at=9999999999999,  # Different timestamp
            max_grade=20,
            grading_description="Test",
        )
        egf.add_grade_result(
            submission_id="alice",
            grade=15,
            grade_distribution=[0.0] * 15 + [1.0] + [0.0] * 5,
            call_ids=[],
            graded_at=1736942400000,
        )
        egf.save(tmp_path / "grading.egf")

        with EGF.open(tmp_path / "grading.egf") as loaded:
            errors = validate_against_edf(loaded, sample_edf_path)

        assert any("created_at mismatch" in e for e in errors)

    def test_validate_submission_not_in_edf(
        self, sample_edf_path: Path, tmp_path: Path
    ) -> None:
        # Create EGF with submission that doesn't exist in EDF
        egf = EGF.reference_edf(sample_edf_path, "Test")
        egf.add_grade_result(
            submission_id="nonexistent_student",  # Not in EDF
            grade=15,
            grade_distribution=[0.0] * 15 + [1.0] + [0.0] * 5,
            call_ids=[],
            graded_at=1736942400000,
        )
        egf.save(tmp_path / "grading.egf")

        with EGF.open(tmp_path / "grading.egf") as loaded:
            errors = validate_against_edf(loaded, sample_edf_path)

        assert any("not found in source EDF" in e for e in errors)

    def test_validate_edf_not_found(self, minimal_egf_path: Path, tmp_path: Path) -> None:
        with EGF.open(minimal_egf_path) as egf:
            errors = validate_against_edf(egf, tmp_path / "nonexistent.edf")

        assert any("not found" in e for e in errors)

    def test_validate_invalid_edf(self, minimal_egf_path: Path, tmp_path: Path) -> None:
        # Create an invalid EDF
        bad_edf = tmp_path / "bad.edf"
        with ZipFile(bad_edf, "w") as zf:
            zf.writestr("manifest.json", "not valid json")

        with EGF.open(minimal_egf_path) as egf:
            errors = validate_against_edf(egf, bad_edf)

        assert any("Error reading source EDF" in e for e in errors)
