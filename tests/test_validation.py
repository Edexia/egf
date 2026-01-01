"""Tests for validation logic."""

from pathlib import Path
from typing import Any
from zipfile import ZipFile

from egf.models import (
    FailedGradeResult,
    GradeError,
    GradeIndex,
    GradeResult,
    GradingConfig,
    LLMCallIndex,
    Manifest,
    Source,
    Statistics,
)
from egf.validation import (
    DISTRIBUTION_SUM_TOLERANCE,
    validate_all_distributions,
    validate_consistency,
    validate_grade_distribution,
    validate_structure,
)


class TestValidateStructure:
    """Tests for structural validation."""

    def test_valid_structure(self, minimal_egf_path: Path) -> None:
        with ZipFile(minimal_egf_path, "r") as zf:
            errors = validate_structure(zf)
        assert errors == []

    def test_missing_manifest(self, tmp_path: Path) -> None:
        path = tmp_path / "test.egf"
        with ZipFile(path, "w") as zf:
            zf.writestr("llm_calls/_index.json", '{"call_ids": []}')
            zf.writestr(
                "grades/_index.json", '{"submission_ids": [], "failed_ids": []}'
            )

        with ZipFile(path, "r") as zf:
            errors = validate_structure(zf)
        assert any("manifest.json" in e for e in errors)

    def test_missing_llm_index(self, tmp_path: Path) -> None:
        path = tmp_path / "test.egf"
        with ZipFile(path, "w") as zf:
            zf.writestr("manifest.json", "{}")
            zf.writestr(
                "grades/_index.json", '{"submission_ids": [], "failed_ids": []}'
            )

        with ZipFile(path, "r") as zf:
            errors = validate_structure(zf)
        assert any("llm_calls/_index.json" in e for e in errors)

    def test_missing_grades_index(self, tmp_path: Path) -> None:
        path = tmp_path / "test.egf"
        with ZipFile(path, "w") as zf:
            zf.writestr("manifest.json", "{}")
            zf.writestr("llm_calls/_index.json", '{"call_ids": []}')

        with ZipFile(path, "r") as zf:
            errors = validate_structure(zf)
        assert any("grades/_index.json" in e for e in errors)

    def test_invalid_json(self, invalid_json_egf_path: Path) -> None:
        with ZipFile(invalid_json_egf_path, "r") as zf:
            errors = validate_structure(zf)
        assert any("Invalid JSON" in e for e in errors)

    def test_missing_llm_call_file(self, tmp_path: Path) -> None:
        path = tmp_path / "test.egf"
        with ZipFile(path, "w") as zf:
            zf.writestr("manifest.json", "{}")
            zf.writestr("llm_calls/_index.json", '{"call_ids": ["call_001"]}')
            zf.writestr(
                "grades/_index.json", '{"submission_ids": [], "failed_ids": []}'
            )
            # Missing llm_calls/call_001.json

        with ZipFile(path, "r") as zf:
            errors = validate_structure(zf)
        assert any("llm_calls/call_001.json" in e for e in errors)

    def test_missing_grade_file(self, tmp_path: Path) -> None:
        path = tmp_path / "test.egf"
        with ZipFile(path, "w") as zf:
            zf.writestr("manifest.json", "{}")
            zf.writestr("llm_calls/_index.json", '{"call_ids": []}')
            zf.writestr(
                "grades/_index.json", '{"submission_ids": ["sub_001"], "failed_ids": []}'
            )
            # Missing grades/sub_001.json

        with ZipFile(path, "r") as zf:
            errors = validate_structure(zf)
        assert any("grades/sub_001.json" in e for e in errors)

    def test_invalid_llm_call_json(self, tmp_path: Path) -> None:
        path = tmp_path / "test.egf"
        with ZipFile(path, "w") as zf:
            zf.writestr("manifest.json", "{}")
            zf.writestr("llm_calls/_index.json", '{"call_ids": ["call_001"]}')
            zf.writestr("llm_calls/call_001.json", "not json")
            zf.writestr(
                "grades/_index.json", '{"submission_ids": [], "failed_ids": []}'
            )

        with ZipFile(path, "r") as zf:
            errors = validate_structure(zf)
        assert any("Invalid JSON" in e and "call_001" in e for e in errors)

    def test_invalid_grade_json(self, tmp_path: Path) -> None:
        path = tmp_path / "test.egf"
        with ZipFile(path, "w") as zf:
            zf.writestr("manifest.json", "{}")
            zf.writestr("llm_calls/_index.json", '{"call_ids": []}')
            zf.writestr(
                "grades/_index.json", '{"submission_ids": ["sub_001"], "failed_ids": []}'
            )
            zf.writestr("grades/sub_001.json", "not json")  # Invalid JSON

        with ZipFile(path, "r") as zf:
            errors = validate_structure(zf)
        assert any("Invalid JSON" in e and "sub_001" in e for e in errors)

    def test_invalid_llm_call_index_json(self, tmp_path: Path) -> None:
        """Test when llm_calls/_index.json is invalid JSON."""
        path = tmp_path / "test.egf"
        with ZipFile(path, "w") as zf:
            zf.writestr("manifest.json", "{}")
            zf.writestr("llm_calls/_index.json", "not valid json")  # Invalid
            zf.writestr(
                "grades/_index.json", '{"submission_ids": [], "failed_ids": []}'
            )

        with ZipFile(path, "r") as zf:
            errors = validate_structure(zf)
        # Should have an error about invalid JSON in llm_calls/_index.json
        assert any("Invalid JSON" in e and "llm_calls/_index.json" in e for e in errors)

    def test_invalid_grades_index_json(self, tmp_path: Path) -> None:
        """Test when grades/_index.json is invalid JSON."""
        path = tmp_path / "test.egf"
        with ZipFile(path, "w") as zf:
            zf.writestr("manifest.json", "{}")
            zf.writestr("llm_calls/_index.json", '{"call_ids": []}')
            zf.writestr("grades/_index.json", "not valid json")  # Invalid

        with ZipFile(path, "r") as zf:
            errors = validate_structure(zf)
        # Should have an error about invalid JSON in grades/_index.json
        assert any("Invalid JSON" in e and "grades/_index.json" in e for e in errors)


class TestValidateConsistency:
    """Tests for consistency validation."""

    def _make_manifest(self, **kwargs: Any) -> Manifest:
        defaults = {
            "egf_version": "1.0.0",
            "grading_id": "test-id",
            "created_at": 1736942400000,
            "source": Source(
                task_id="task-1",
                content_hash="sha256:abc",
                created_at=1736856000000,
                max_grade=20,
            ),
            "grading_config": GradingConfig(description="Test"),
            "statistics": Statistics(
                submission_count=1,
                graded_count=1,
                total_llm_calls=1,
                total_input_tokens=100,
                total_output_tokens=50,
            ),
            "content_hash": "sha256:def",
        }
        defaults.update(kwargs)
        return Manifest(**defaults)

    def test_valid_consistency(self) -> None:
        manifest = self._make_manifest()
        call_index = LLMCallIndex(call_ids=["call_001"])
        grade_index = GradeIndex(submission_ids=["sub_001"], failed_ids=[])
        grades = [
            GradeResult(
                submission_id="sub_001",
                grade=15,
                grade_distribution=[0.0] * 21,
                call_ids=["call_001"],
                graded_at=1736942400000,
            )
        ]
        grades[0].grade_distribution[15] = 1.0

        errors = validate_consistency(manifest, call_index, grade_index, grades)
        assert errors == []

    def test_llm_call_count_mismatch(self) -> None:
        manifest = self._make_manifest(
            statistics=Statistics(
                submission_count=1,
                graded_count=1,
                total_llm_calls=5,  # Says 5 calls
                total_input_tokens=100,
                total_output_tokens=50,
            )
        )
        call_index = LLMCallIndex(call_ids=["call_001"])  # Only 1 call

        errors = validate_consistency(
            manifest,
            call_index,
            GradeIndex(submission_ids=["sub_001"], failed_ids=[]),
            [],
        )
        assert any("LLM call count mismatch" in e for e in errors)

    def test_submission_count_mismatch(self) -> None:
        manifest = self._make_manifest(
            statistics=Statistics(
                submission_count=10,  # Says 10 submissions
                graded_count=10,
                total_llm_calls=1,
                total_input_tokens=100,
                total_output_tokens=50,
            )
        )
        grade_index = GradeIndex(submission_ids=["sub_001"], failed_ids=[])  # Only 1

        errors = validate_consistency(
            manifest,
            LLMCallIndex(call_ids=["call_001"]),
            grade_index,
            [],
        )
        assert any("Submission count mismatch" in e for e in errors)

    def test_graded_count_mismatch(self) -> None:
        manifest = self._make_manifest(
            statistics=Statistics(
                submission_count=2,
                graded_count=2,  # Says 2 graded
                total_llm_calls=1,
                total_input_tokens=100,
                total_output_tokens=50,
            )
        )
        grade_index = GradeIndex(
            submission_ids=["sub_001"],  # Only 1 successful
            failed_ids=["sub_002"],
        )

        errors = validate_consistency(
            manifest,
            LLMCallIndex(call_ids=["call_001"]),
            grade_index,
            [],
        )
        assert any("Graded count mismatch" in e for e in errors)

    def test_unknown_call_id_reference(self) -> None:
        manifest = self._make_manifest()
        call_index = LLMCallIndex(call_ids=["call_001"])
        grade_index = GradeIndex(submission_ids=["sub_001"], failed_ids=[])
        grades = [
            GradeResult(
                submission_id="sub_001",
                grade=15,
                grade_distribution=[0.0] * 21,
                call_ids=["call_999"],  # Unknown call ID
                graded_at=1736942400000,
            )
        ]

        errors = validate_consistency(manifest, call_index, grade_index, grades)
        assert any("unknown call_id" in e for e in errors)

    def test_grade_out_of_range(self) -> None:
        manifest = self._make_manifest()
        call_index = LLMCallIndex(call_ids=["call_001"])
        grade_index = GradeIndex(submission_ids=["sub_001"], failed_ids=[])
        grades = [
            GradeResult(
                submission_id="sub_001",
                grade=25,  # Above max_grade of 20
                grade_distribution=[0.0] * 21,
                call_ids=["call_001"],
                graded_at=1736942400000,
            )
        ]

        errors = validate_consistency(manifest, call_index, grade_index, grades)
        assert any("invalid grade 25" in e for e in errors)

    def test_consistency_with_failed_grades(self) -> None:
        """Test that FailedGradeResult is handled correctly in grade range validation."""
        manifest = self._make_manifest(
            statistics=Statistics(
                submission_count=2,
                graded_count=1,
                total_llm_calls=1,
                total_input_tokens=100,
                total_output_tokens=50,
            )
        )
        call_index = LLMCallIndex(call_ids=["call_001"])
        grade_index = GradeIndex(submission_ids=["sub_001"], failed_ids=["sub_002"])
        grades: list[GradeResult | FailedGradeResult] = [
            GradeResult(
                submission_id="sub_001",
                grade=15,
                grade_distribution=[0.0] * 15 + [1.0] + [0.0] * 5,
                call_ids=["call_001"],
                graded_at=1736942400000,
            ),
            FailedGradeResult(
                submission_id="sub_002",
                call_ids=["call_001"],
                error=GradeError(code="error", message="Error", fatal=True),
            ),
        ]

        errors = validate_consistency(manifest, call_index, grade_index, grades)
        assert errors == []


class TestValidateGradeDistribution:
    """Tests for grade distribution validation."""

    def test_valid_distribution(self) -> None:
        dist = [0.0] * 20 + [1.0]  # All probability on grade 20
        errors = validate_grade_distribution(dist, 20, "sub_001")
        assert errors == []

    def test_wrong_length(self) -> None:
        dist = [0.5, 0.5]  # Length 2 for max_grade 20
        errors = validate_grade_distribution(dist, 20, "sub_001")
        assert any("2 values" in e and "expected 21" in e for e in errors)

    def test_negative_probability(self) -> None:
        dist = [0.0] * 10 + [-0.1] + [0.0] * 10  # Negative value
        dist[20] = 1.1  # Adjust so sum is 1.0
        errors = validate_grade_distribution(dist, 20, "sub_001")
        assert any("negative probability" in e for e in errors)

    def test_sum_not_one(self) -> None:
        dist = [0.5] + [0.0] * 20  # Sum is 0.5
        errors = validate_grade_distribution(dist, 20, "sub_001")
        assert any("sums to 0.5" in e for e in errors)

    def test_sum_within_tolerance(self) -> None:
        # Sum is 1.0 + small epsilon
        dist = [0.0] * 20 + [1.0 + DISTRIBUTION_SUM_TOLERANCE / 2]
        errors = validate_grade_distribution(dist, 20, "sub_001")
        assert errors == []

    def test_sum_outside_tolerance(self) -> None:
        dist = [0.0] * 20 + [1.0 + DISTRIBUTION_SUM_TOLERANCE * 2]
        errors = validate_grade_distribution(dist, 20, "sub_001")
        assert any("sums to" in e for e in errors)


class TestValidateAllDistributions:
    """Tests for validating all grade distributions."""

    def test_all_valid(self) -> None:
        grades = [
            GradeResult(
                submission_id="sub_001",
                grade=5,
                grade_distribution=[0.0] * 5 + [1.0],
                call_ids=["call_001"],
                graded_at=1736942400000,
            ),
            GradeResult(
                submission_id="sub_002",
                grade=3,
                grade_distribution=[0.0] * 3 + [1.0] + [0.0] * 2,
                call_ids=["call_002"],
                graded_at=1736942400000,
            ),
        ]
        errors = validate_all_distributions(grades, 5)
        assert errors == []

    def test_some_invalid(self) -> None:
        grades = [
            GradeResult(
                submission_id="sub_001",
                grade=5,
                grade_distribution=[0.0] * 5 + [1.0],  # Valid
                call_ids=["call_001"],
                graded_at=1736942400000,
            ),
            GradeResult(
                submission_id="sub_002",
                grade=3,
                grade_distribution=[0.5, 0.5],  # Wrong length
                call_ids=["call_002"],
                graded_at=1736942400000,
            ),
        ]
        errors = validate_all_distributions(grades, 5)
        assert len(errors) == 1
        assert "sub_002" in errors[0]
