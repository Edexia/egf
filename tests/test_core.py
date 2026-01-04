"""Tests for the main EGF class."""

from pathlib import Path

import pytest

from egf import EGF, EGFStructureError, EGFValidationError, EPHEMERAL_GRADING_ID


class TestEGFConstruction:
    """Tests for EGF construction."""

    def test_basic_construction(self) -> None:
        egf = EGF(
            source_task_id="550e8400-e29b-41d4-a716-446655440000",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=20,
            grading_description="Test grading",
        )
        assert egf.egf_version == "1.0.0"
        assert egf.source.task_id == "550e8400-e29b-41d4-a716-446655440000"
        assert egf.source.max_grade == 20
        assert egf.max_grade == 20
        assert egf.grading_config.description == "Test grading"
        # grading_id should be auto-generated
        assert len(egf.grading_id) == 36  # UUID length

    def test_custom_grading_id(self) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=20,
            grading_description="Test",
            grading_id="custom-id-123",
        )
        assert egf.grading_id == "custom-id-123"

    def test_created_at_none_before_save(self) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=20,
            grading_description="Test",
        )
        assert egf.created_at is None
        assert egf.content_hash is None


class TestEGFOpen:
    """Tests for EGF.open()."""

    def test_open_valid_file(self, minimal_egf_path: Path) -> None:
        with EGF.open(minimal_egf_path) as egf:
            assert egf.egf_version == "1.0.0"
            assert egf.grading_id == "7c9e6679-7425-40de-944b-e07fc1f90ae7"
            assert len(egf.llm_calls) == 1
            assert len(egf.grades) == 1

    def test_open_with_failed_grades(self, egf_with_failed_grade_path: Path) -> None:
        with EGF.open(egf_with_failed_grade_path, validate=False) as egf:
            assert len(egf.successful_grades) == 1
            assert len(egf.failed_grades) == 1
            assert egf.failed_grades[0].error.code == "content_policy_violation"

    def test_open_nonexistent_file(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            EGF.open(tmp_path / "nonexistent.egf")

    def test_open_invalid_structure(self, invalid_structure_egf_path: Path) -> None:
        with pytest.raises(EGFStructureError):
            EGF.open(invalid_structure_egf_path)

    def test_open_without_validation(self, invalid_structure_egf_path: Path) -> None:
        # Even with validate=False, structure is checked
        with pytest.raises(EGFStructureError):
            EGF.open(invalid_structure_egf_path, validate=False)

    def test_open_validation_error(self, egf_with_consistency_errors_path: Path) -> None:
        # File with valid structure but fails consistency validation
        with pytest.raises(EGFValidationError):
            EGF.open(egf_with_consistency_errors_path, validate=True)


class TestEGFReferenceEDF:
    """Tests for EGF.reference_edf()."""

    def test_reference_edf(self, sample_edf_path: Path) -> None:
        egf = EGF.reference_edf(sample_edf_path, "Grading with Claude")
        assert egf.source.task_id == "550e8400-e29b-41d4-a716-446655440000"
        assert egf.source.max_grade == 20
        assert egf.grading_config.description == "Grading with Claude"

    def test_reference_edf_nonexistent(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            EGF.reference_edf(tmp_path / "nonexistent.edf")


class TestEGFAddMethods:
    """Tests for add_llm_call and add_grade methods."""

    def test_add_llm_call(self) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=20,
            grading_description="Test",
        )
        result = egf.add_llm_call(
            call_id="call_001",
            timestamp=1736942400000,
            model="claude-sonnet",
            temperature=0.0,
            max_tokens=1000,
            messages=[{"role": "user", "content": "Grade this"}],
            output_content="Grade: 15",
            stop_reason="end_turn",
            input_tokens=100,
            output_tokens=50,
            latency_ms=500,
        )
        assert result is egf  # Chaining
        assert len(egf.llm_calls) == 1
        assert egf.llm_calls[0].call_id == "call_001"
        assert "call_001" in egf.call_ids

    def test_add_llm_call_with_optional_params(self) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=20,
            grading_description="Test",
        )
        egf.add_llm_call(
            call_id="call_001",
            timestamp=1736942400000,
            model="claude-sonnet",
            temperature=0.0,
            max_tokens=1000,
            messages=[{"role": "user", "content": "Grade this"}],
            output_content="Grade: 15",
            stop_reason="end_turn",
            input_tokens=100,
            output_tokens=50,
            latency_ms=500,
            system="You are a grader",
            top_p=0.9,
            extra_params={"custom": "param"},
            extra_usage={"thinking_tokens": 200},
        )
        call = egf.get_llm_call("call_001")
        assert call.input.system == "You are a grader"
        assert call.parameters.top_p == 0.9
        assert call.parameters.extra["custom"] == "param"
        assert call.usage.extra["thinking_tokens"] == 200

    def test_add_llm_call_duplicate_id(self) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=20,
            grading_description="Test",
        )
        egf.add_llm_call(
            call_id="call_001",
            timestamp=1736942400000,
            model="claude-sonnet",
            temperature=0.0,
            max_tokens=1000,
            messages=[{"role": "user", "content": "Test"}],
            output_content="Response",
            stop_reason="end_turn",
            input_tokens=100,
            output_tokens=50,
            latency_ms=500,
        )
        with pytest.raises(ValueError, match="already exists"):
            egf.add_llm_call(
                call_id="call_001",  # Duplicate
                timestamp=1736942401000,
                model="claude-sonnet",
                temperature=0.0,
                max_tokens=1000,
                messages=[{"role": "user", "content": "Test"}],
                output_content="Response",
                stop_reason="end_turn",
                input_tokens=100,
                output_tokens=50,
                latency_ms=500,
            )

    def test_add_grade_result(self) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=5,
            grading_description="Test",
        )
        result = egf.add_grade_result(
            submission_id="sub_001",
            grade=4,
            grade_distribution=[0.0, 0.0, 0.0, 0.1, 0.8, 0.1],
            call_ids=["call_001"],
            graded_at=1736942400000,
        )
        assert result is egf  # Chaining
        assert len(egf.grades) == 1
        assert len(egf.successful_grades) == 1
        assert "sub_001" in egf.submission_ids

    def test_add_grade_result_with_optional_params(self) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=5,
            grading_description="Test",
        )
        egf.add_grade_result(
            submission_id="sub_001",
            grade=4,
            grade_distribution=[0.0, 0.0, 0.0, 0.1, 0.8, 0.1],
            call_ids=["call_001"],
            graded_at=1736942400000,
            confidence=0.9,
            justification="Good work",
            metadata={"extra": "data"},
        )
        grade = egf.get_grade("sub_001")
        assert grade.confidence == 0.9
        assert grade.justification == "Good work"

    def test_add_failed_grade(self) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=5,
            grading_description="Test",
        )
        result = egf.add_failed_grade(
            submission_id="sub_002",
            call_ids=["call_002"],
            error_code="content_policy",
            error_message="Content violation",
            fatal=True,
        )
        assert result is egf
        assert len(egf.failed_grades) == 1
        assert egf.failed_grades[0].error.code == "content_policy"

    def test_add_failed_grade_duplicate_id(self) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=5,
            grading_description="Test",
        )
        egf.add_failed_grade(
            submission_id="sub_001",
            call_ids=["call_001"],
            error_code="error",
            error_message="Error",
        )
        with pytest.raises(ValueError, match="already exists"):
            egf.add_failed_grade(
                submission_id="sub_001",  # Duplicate
                call_ids=["call_002"],
                error_code="error2",
                error_message="Error2",
            )

    def test_add_grade_duplicate_id(self) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=5,
            grading_description="Test",
        )
        egf.add_grade_result(
            submission_id="sub_001",
            grade=4,
            grade_distribution=[0.0] * 5 + [1.0],
            call_ids=["call_001"],
            graded_at=1736942400000,
        )
        with pytest.raises(ValueError, match="already exists"):
            egf.add_grade_result(
                submission_id="sub_001",  # Duplicate
                grade=3,
                grade_distribution=[0.0] * 5 + [1.0],
                call_ids=["call_002"],
                graded_at=1736942401000,
            )


class TestEGFAccessors:
    """Tests for get_llm_call and get_grade."""

    def test_get_llm_call(self, minimal_egf_path: Path) -> None:
        with EGF.open(minimal_egf_path) as egf:
            call = egf.get_llm_call("call_001")
            assert call.call_id == "call_001"
            assert call.model == "test-model"

    def test_get_llm_call_not_found(self, minimal_egf_path: Path) -> None:
        with EGF.open(minimal_egf_path) as egf, pytest.raises(KeyError):
            egf.get_llm_call("nonexistent")

    def test_get_grade(self, minimal_egf_path: Path) -> None:
        with EGF.open(minimal_egf_path) as egf:
            grade = egf.get_grade("sub_001")
            assert grade.submission_id == "sub_001"
            assert grade.grade == 4

    def test_get_grade_not_found(self, minimal_egf_path: Path) -> None:
        with EGF.open(minimal_egf_path) as egf, pytest.raises(KeyError):
            egf.get_grade("nonexistent")


class TestEGFStatistics:
    """Tests for statistics property."""

    def test_statistics_computation(self) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=5,
            grading_description="Test",
        )
        egf.add_llm_call(
            call_id="call_001",
            timestamp=1736942400000,
            model="claude",
            temperature=0.0,
            max_tokens=100,
            messages=[{"role": "user", "content": "Test"}],
            output_content="Response",
            stop_reason="end_turn",
            input_tokens=100,
            output_tokens=50,
            latency_ms=500,
        )
        egf.add_llm_call(
            call_id="call_002",
            timestamp=1736942401000,
            model="claude",
            temperature=0.0,
            max_tokens=100,
            messages=[{"role": "user", "content": "Test"}],
            output_content="Response",
            stop_reason="end_turn",
            input_tokens=200,
            output_tokens=100,
            latency_ms=500,
        )
        egf.add_grade_result(
            submission_id="sub_001",
            grade=4,
            grade_distribution=[0.0] * 5 + [1.0],
            call_ids=["call_001"],
            graded_at=1736942400000,
        )
        egf.add_failed_grade(
            submission_id="sub_002",
            call_ids=["call_002"],
            error_code="error",
            error_message="Error",
        )

        stats = egf.statistics
        assert stats.submission_count == 2
        assert stats.graded_count == 1
        assert stats.total_llm_calls == 2
        assert stats.total_input_tokens == 300
        assert stats.total_output_tokens == 150


class TestEGFSave:
    """Tests for save method."""

    def test_save_and_reopen(self, tmp_path: Path) -> None:
        # Create EGF
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=5,
            grading_description="Test grading",
        )
        egf.add_llm_call(
            call_id="call_001",
            timestamp=1736942400000,
            model="claude",
            temperature=0.0,
            max_tokens=100,
            messages=[{"role": "user", "content": "Test"}],
            output_content="Response",
            stop_reason="end_turn",
            input_tokens=100,
            output_tokens=50,
            latency_ms=500,
        )
        egf.add_grade_result(
            submission_id="sub_001",
            grade=4,
            grade_distribution=[0.0, 0.0, 0.0, 0.1, 0.8, 0.1],
            call_ids=["call_001"],
            graded_at=1736942400000,
        )

        # Save
        path = tmp_path / "output.egf"
        egf.save(path)

        # Reopen and verify
        with EGF.open(path) as loaded:
            assert loaded.egf_version == "1.0.0"
            assert loaded.source.task_id == "task-1"
            assert len(loaded.llm_calls) == 1
            assert len(loaded.grades) == 1
            assert loaded.content_hash is not None
            assert loaded.created_at is not None

    def test_save_no_grades(self, tmp_path: Path) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=5,
            grading_description="Test",
        )
        with pytest.raises(ValueError, match="no grades"):
            egf.save(tmp_path / "empty.egf")

    def test_save_invalid_distribution(self, tmp_path: Path) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=5,
            grading_description="Test",
        )
        egf.add_grade_result(
            submission_id="sub_001",
            grade=4,
            grade_distribution=[0.5, 0.5],  # Wrong length
            call_ids=[],
            graded_at=1736942400000,
        )
        with pytest.raises(EGFValidationError):
            egf.save(tmp_path / "invalid.egf")


class TestEGFContextManager:
    """Tests for context manager support."""

    def test_context_manager(self, minimal_egf_path: Path) -> None:
        with EGF.open(minimal_egf_path) as egf:
            assert egf.grading_id is not None
        # After exiting, close() should have been called
        # We can't easily verify this without mocking

    def test_explicit_close(self, minimal_egf_path: Path) -> None:
        egf = EGF.open(minimal_egf_path)
        assert egf.grading_id is not None
        egf.close()
        # Calling close again should be safe
        egf.close()


class TestEGFFromDirectory:
    """Tests for EGF.from_directory() ephemeral mode."""

    def test_from_directory_requires_flag(self, ephemeral_egf_dir: Path) -> None:
        """from_directory requires dangerously_load_unzipped_egf=True."""
        with pytest.raises(ValueError, match="dangerously_load_unzipped_egf"):
            EGF.from_directory(ephemeral_egf_dir)

    def test_from_directory_loads_data(self, ephemeral_egf_dir: Path) -> None:
        """from_directory successfully loads unzipped EGF."""
        egf = EGF.from_directory(ephemeral_egf_dir, dangerously_load_unzipped_egf=True)
        try:
            assert egf.egf_version == "1.0.0"
            assert len(egf.llm_calls) == 1
            assert len(egf.grades) == 1
            assert egf.grades[0].grade == 4
        finally:
            egf.close()

    def test_from_directory_sets_ephemeral_id(self, ephemeral_egf_dir: Path) -> None:
        """from_directory sets grading_id to sentinel value."""
        egf = EGF.from_directory(ephemeral_egf_dir, dangerously_load_unzipped_egf=True)
        try:
            assert egf.grading_id == EPHEMERAL_GRADING_ID
            assert egf.grading_id == "00000000-0000-0000-0000-000000000000"
        finally:
            egf.close()

    def test_from_directory_clears_hash_and_timestamp(
        self, ephemeral_egf_dir: Path
    ) -> None:
        """Ephemeral EGFs have no content_hash or created_at."""
        egf = EGF.from_directory(ephemeral_egf_dir, dangerously_load_unzipped_egf=True)
        try:
            assert egf.content_hash is None
            assert egf.created_at is None
        finally:
            egf.close()

    def test_from_directory_with_failed_grades(
        self, ephemeral_egf_dir_with_failed: Path
    ) -> None:
        """from_directory loads failed grades correctly."""
        egf = EGF.from_directory(
            ephemeral_egf_dir_with_failed, dangerously_load_unzipped_egf=True
        )
        try:
            assert len(egf.successful_grades) == 1
            assert len(egf.failed_grades) == 1
            assert egf.failed_grades[0].error.code == "content_policy_violation"
        finally:
            egf.close()

    def test_from_directory_not_a_directory(self, minimal_egf_path: Path) -> None:
        """from_directory raises error for files."""
        with pytest.raises(EGFStructureError, match="Not a directory"):
            EGF.from_directory(minimal_egf_path, dangerously_load_unzipped_egf=True)

    def test_from_directory_missing_manifest(self, tmp_path: Path) -> None:
        """from_directory raises error for missing manifest."""
        egf_dir = tmp_path / "empty_dir"
        egf_dir.mkdir()
        with pytest.raises(EGFStructureError, match="Missing manifest.json"):
            EGF.from_directory(egf_dir, dangerously_load_unzipped_egf=True)

    def test_from_directory_missing_llm_index(self, tmp_path: Path) -> None:
        """from_directory raises error for missing llm_calls index."""
        egf_dir = tmp_path / "partial_dir"
        egf_dir.mkdir()
        (egf_dir / "manifest.json").write_text('{"egf_version": "1.0.0"}')
        with pytest.raises(EGFStructureError, match="Missing llm_calls/_index.json"):
            EGF.from_directory(egf_dir, dangerously_load_unzipped_egf=True)

    def test_from_directory_missing_grades_index(self, tmp_path: Path) -> None:
        """from_directory raises error for missing grades index."""
        egf_dir = tmp_path / "partial_dir"
        egf_dir.mkdir()
        (egf_dir / "manifest.json").write_text('{"egf_version": "1.0.0"}')
        llm_dir = egf_dir / "llm_calls"
        llm_dir.mkdir()
        (llm_dir / "_index.json").write_text('{"call_ids": []}')
        with pytest.raises(EGFStructureError, match="Missing grades/_index.json"):
            EGF.from_directory(egf_dir, dangerously_load_unzipped_egf=True)

    def test_from_directory_missing_llm_call_file(
        self, ephemeral_egf_dir: Path
    ) -> None:
        """from_directory raises error for missing LLM call file."""
        # Add a call_id that doesn't have a corresponding file
        import json

        llm_index_path = ephemeral_egf_dir / "llm_calls" / "_index.json"
        llm_index_path.write_text(json.dumps({"call_ids": ["nonexistent_call"]}))
        with pytest.raises(EGFStructureError, match="Missing llm_calls/nonexistent"):
            EGF.from_directory(ephemeral_egf_dir, dangerously_load_unzipped_egf=True)

    def test_from_directory_missing_grade_file(self, ephemeral_egf_dir: Path) -> None:
        """from_directory raises error for missing grade file."""
        import json

        grade_index_path = ephemeral_egf_dir / "grades" / "_index.json"
        grade_index_path.write_text(
            json.dumps({"submission_ids": ["nonexistent_sub"], "failed_ids": []})
        )
        with pytest.raises(EGFStructureError, match="Missing grades/nonexistent"):
            EGF.from_directory(ephemeral_egf_dir, dangerously_load_unzipped_egf=True)


class TestEGFIsEphemeral:
    """Tests for is_ephemeral property."""

    def test_is_ephemeral_for_directory(self, ephemeral_egf_dir: Path) -> None:
        """is_ephemeral returns True for directory-loaded EGFs."""
        egf = EGF.from_directory(ephemeral_egf_dir, dangerously_load_unzipped_egf=True)
        try:
            assert egf.is_ephemeral is True
        finally:
            egf.close()

    def test_is_ephemeral_for_file(self, minimal_egf_path: Path) -> None:
        """is_ephemeral returns False for file-loaded EGFs."""
        with EGF.open(minimal_egf_path) as egf:
            assert egf.is_ephemeral is False

    def test_is_ephemeral_for_new_egf(self) -> None:
        """is_ephemeral returns False for newly created EGFs."""
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=5,
            grading_description="Test",
        )
        assert egf.is_ephemeral is False


class TestEGFSaveEphemeral:
    """Tests for saving ephemeral EGFs."""

    def test_save_ephemeral_generates_new_id(
        self, ephemeral_egf_dir: Path, tmp_path: Path, capsys
    ) -> None:
        """Saving an ephemeral EGF generates a new grading_id."""
        egf = EGF.from_directory(ephemeral_egf_dir, dangerously_load_unzipped_egf=True)
        assert egf.is_ephemeral is True
        old_id = egf.grading_id

        output_path = tmp_path / "saved.egf"
        egf.save(output_path)

        # Check warning was printed
        captured = capsys.readouterr()
        assert "Warning: Saving ephemeral EGF" in captured.err
        assert "Generated new grading_id" in captured.err

        # ID should have changed
        assert egf.grading_id != old_id
        assert egf.grading_id != EPHEMERAL_GRADING_ID
        assert len(egf.grading_id) == 36  # UUID length

        # No longer ephemeral after save
        assert egf.is_ephemeral is False

        # Reopen and verify
        with EGF.open(output_path) as loaded:
            assert loaded.grading_id == egf.grading_id
            assert loaded.is_ephemeral is False


class TestEGFComparisons:
    """Tests for comparison support."""

    def test_add_comparison(self) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=5,
            grading_description="Test",
        )
        result = egf.add_comparison(
            comparison_id="comp_001",
            submission_a="sub_001",
            submission_b="sub_002",
            winner="a",
            call_ids=["call_001"],
            compared_at=1736942400000,
        )
        assert result is egf  # Chaining
        assert len(egf.comparisons) == 1
        assert "comp_001" in egf.comparison_ids
        assert egf.comparisons[0].comparison_id == "comp_001"
        assert egf.comparisons[0].winner == "a"

    def test_add_comparison_with_optional_params(self) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=5,
            grading_description="Test",
        )
        egf.add_comparison(
            comparison_id="comp_001",
            submission_a="sub_001",
            submission_b="sub_002",
            winner="b",
            call_ids=["call_001"],
            compared_at=1736942400000,
            confidence=0.95,
            justification="B is clearly better",
            metadata={"reason": "quality"},
        )
        comp = egf.get_comparison("comp_001")
        assert comp.winner == "b"
        assert comp.confidence == 0.95
        assert comp.justification == "B is clearly better"
        assert comp.metadata["reason"] == "quality"

    def test_add_comparison_tie(self) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=5,
            grading_description="Test",
        )
        egf.add_comparison(
            comparison_id="comp_001",
            submission_a="sub_001",
            submission_b="sub_002",
            winner="tie",
            call_ids=["call_001"],
            compared_at=1736942400000,
        )
        assert egf.comparisons[0].winner == "tie"

    def test_add_comparison_none_winner(self) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=5,
            grading_description="Test",
        )
        egf.add_comparison(
            comparison_id="comp_001",
            submission_a="sub_001",
            submission_b="sub_002",
            winner=None,
            call_ids=["call_001"],
            compared_at=1736942400000,
        )
        assert egf.comparisons[0].winner is None

    def test_add_comparison_invalid_winner(self) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=5,
            grading_description="Test",
        )
        with pytest.raises(ValueError, match="Invalid winner value"):
            egf.add_comparison(
                comparison_id="comp_001",
                submission_a="sub_001",
                submission_b="sub_002",
                winner="invalid",
                call_ids=["call_001"],
                compared_at=1736942400000,
            )

    def test_add_comparison_duplicate_id(self) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=5,
            grading_description="Test",
        )
        egf.add_comparison(
            comparison_id="comp_001",
            submission_a="sub_001",
            submission_b="sub_002",
            winner="a",
            call_ids=["call_001"],
            compared_at=1736942400000,
        )
        with pytest.raises(ValueError, match="already exists"):
            egf.add_comparison(
                comparison_id="comp_001",  # Duplicate
                submission_a="sub_003",
                submission_b="sub_004",
                winner="b",
                call_ids=["call_002"],
                compared_at=1736942401000,
            )

    def test_get_comparison(self) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=5,
            grading_description="Test",
        )
        egf.add_comparison(
            comparison_id="comp_001",
            submission_a="sub_001",
            submission_b="sub_002",
            winner="a",
            call_ids=["call_001"],
            compared_at=1736942400000,
        )
        comp = egf.get_comparison("comp_001")
        assert comp.comparison_id == "comp_001"
        assert comp.submission_a == "sub_001"
        assert comp.submission_b == "sub_002"

    def test_get_comparison_not_found(self) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=5,
            grading_description="Test",
        )
        with pytest.raises(KeyError):
            egf.get_comparison("nonexistent")

    def test_statistics_includes_comparisons(self) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=5,
            grading_description="Test",
        )
        egf.add_comparison(
            comparison_id="comp_001",
            submission_a="sub_001",
            submission_b="sub_002",
            winner="a",
            call_ids=[],
            compared_at=1736942400000,
        )
        egf.add_comparison(
            comparison_id="comp_002",
            submission_a="sub_003",
            submission_b="sub_004",
            winner="b",
            call_ids=[],
            compared_at=1736942401000,
        )
        assert egf.statistics.total_comparisons == 2

    def test_grade_with_comparison_ids(self) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=5,
            grading_description="Test",
        )
        egf.add_comparison(
            comparison_id="comp_001",
            submission_a="sub_001",
            submission_b="sub_002",
            winner="a",
            call_ids=[],
            compared_at=1736942400000,
        )
        egf.add_grade_result(
            submission_id="sub_001",
            grade=4,
            grade_distribution=[0.0] * 5 + [1.0],
            call_ids=[],
            graded_at=1736942400000,
            comparison_ids=["comp_001"],
        )
        grade = egf.get_grade("sub_001")
        assert grade.comparison_ids == ["comp_001"]

    def test_failed_grade_with_comparison_ids(self) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=5,
            grading_description="Test",
        )
        egf.add_comparison(
            comparison_id="comp_001",
            submission_a="sub_001",
            submission_b="sub_002",
            winner="a",
            call_ids=[],
            compared_at=1736942400000,
        )
        egf.add_failed_grade(
            submission_id="sub_001",
            call_ids=[],
            error_code="error",
            error_message="Failed",
            comparison_ids=["comp_001"],
        )
        grade = egf.get_grade("sub_001")
        assert grade.comparison_ids == ["comp_001"]


class TestEGFComparisonsRoundTrip:
    """Tests for save/load round-trip with comparisons."""

    def test_save_and_load_with_comparisons(self, tmp_path: Path) -> None:
        egf = EGF(
            source_task_id="task-1",
            source_content_hash="sha256:" + "a" * 64,
            source_created_at=1736856000000,
            max_grade=5,
            grading_description="Test with comparisons",
        )
        egf.add_llm_call(
            call_id="call_001",
            timestamp=1736942400000,
            model="claude",
            temperature=0.0,
            max_tokens=100,
            messages=[{"role": "user", "content": "Compare"}],
            output_content="A is better",
            stop_reason="end_turn",
            input_tokens=100,
            output_tokens=50,
            latency_ms=500,
        )
        egf.add_comparison(
            comparison_id="comp_001",
            submission_a="sub_001",
            submission_b="sub_002",
            winner="a",
            call_ids=["call_001"],
            compared_at=1736942400000,
            confidence=0.9,
            justification="A is better",
        )
        egf.add_grade_result(
            submission_id="sub_001",
            grade=4,
            grade_distribution=[0.0, 0.0, 0.0, 0.1, 0.8, 0.1],
            call_ids=["call_001"],
            graded_at=1736942400000,
            comparison_ids=["comp_001"],
        )

        path = tmp_path / "with_comparisons.egf"
        egf.save(path)

        with EGF.open(path) as loaded:
            assert len(loaded.comparisons) == 1
            assert loaded.comparison_ids == ["comp_001"]
            comp = loaded.get_comparison("comp_001")
            assert comp.submission_a == "sub_001"
            assert comp.submission_b == "sub_002"
            assert comp.winner == "a"
            assert comp.confidence == 0.9
            assert comp.justification == "A is better"
            assert loaded.statistics.total_comparisons == 1
            grade = loaded.get_grade("sub_001")
            assert grade.comparison_ids == ["comp_001"]


class TestEGFComparisonsBackwardsCompat:
    """Tests for backwards compatibility with files without comparisons."""

    def test_open_egf_without_comparisons(self, minimal_egf_path: Path) -> None:
        """Opening an EGF without comparisons folder works."""
        with EGF.open(minimal_egf_path) as egf:
            assert egf.comparisons == []
            assert egf.comparison_ids == []
            assert egf.statistics.total_comparisons == 0

    def test_from_directory_without_comparisons(self, ephemeral_egf_dir: Path) -> None:
        """Loading from directory without comparisons folder works."""
        egf = EGF.from_directory(ephemeral_egf_dir, dangerously_load_unzipped_egf=True)
        try:
            assert egf.comparisons == []
            assert egf.comparison_ids == []
        finally:
            egf.close()
