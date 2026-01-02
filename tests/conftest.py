"""Shared pytest fixtures for EGF tests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from zipfile import ZipFile

import pytest


@pytest.fixture
def minimal_egf_data() -> dict[str, Any]:
    """Return minimal valid EGF data structures."""
    return {
        "manifest": {
            "egf_version": "1.0.0",
            "grading_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
            "created_at": 1736942400000,
            "source": {
                "task_id": "550e8400-e29b-41d4-a716-446655440000",
                "content_hash": "sha256:" + "a" * 64,
                "created_at": 1736856000000,
                "max_grade": 5,
            },
            "grading_config": {"description": "Test grading config"},
            "statistics": {
                "submission_count": 1,
                "graded_count": 1,
                "total_llm_calls": 1,
                "total_input_tokens": 100,
                "total_output_tokens": 50,
            },
            "content_hash": "sha256:" + "b" * 64,
        },
        "llm_index": {"call_ids": ["call_001"]},
        "llm_call": {
            "call_id": "call_001",
            "timestamp": 1736942400000,
            "model": "test-model",
            "parameters": {"temperature": 0.0, "max_tokens": 100},
            "input": {"messages": [{"role": "user", "content": "test prompt"}]},
            "output": {"content": "test response", "stop_reason": "end_turn"},
            "usage": {"input_tokens": 100, "output_tokens": 50, "latency_ms": 500},
        },
        "grade_index": {"submission_ids": ["sub_001"], "failed_ids": []},
        "grade": {
            "submission_id": "sub_001",
            "grade": 4,
            "confidence": 0.9,
            "grade_distribution": [0.0, 0.0, 0.0, 0.05, 0.85, 0.1],
            "justification": "Good work",
            "call_ids": ["call_001"],
            "graded_at": 1736942450000,
            "metadata": {},
        },
    }


@pytest.fixture
def minimal_egf_path(minimal_egf_data: dict[str, Any], tmp_path: Path) -> Path:
    """Create a minimal valid EGF file."""
    path = tmp_path / "test.egf"
    with ZipFile(path, "w") as zf:
        zf.writestr("manifest.json", json.dumps(minimal_egf_data["manifest"]))
        zf.writestr("llm_calls/_index.json", json.dumps(minimal_egf_data["llm_index"]))
        zf.writestr("llm_calls/call_001.json", json.dumps(minimal_egf_data["llm_call"]))
        zf.writestr("grades/_index.json", json.dumps(minimal_egf_data["grade_index"]))
        zf.writestr("grades/sub_001.json", json.dumps(minimal_egf_data["grade"]))
    return path


@pytest.fixture
def egf_with_failed_grade_data() -> dict[str, Any]:
    """Return EGF data with a failed grade."""
    return {
        "manifest": {
            "egf_version": "1.0.0",
            "grading_id": "7c9e6679-7425-40de-944b-e07fc1f90ae8",
            "created_at": 1736942400000,
            "source": {
                "task_id": "550e8400-e29b-41d4-a716-446655440000",
                "content_hash": "sha256:" + "a" * 64,
                "created_at": 1736856000000,
                "max_grade": 5,
            },
            "grading_config": {"description": "Test grading"},
            "statistics": {
                "submission_count": 2,
                "graded_count": 1,
                "total_llm_calls": 2,
                "total_input_tokens": 200,
                "total_output_tokens": 100,
            },
            "content_hash": "sha256:" + "c" * 64,
        },
        "llm_index": {"call_ids": ["call_001", "call_002"]},
        "llm_calls": [
            {
                "call_id": "call_001",
                "timestamp": 1736942400000,
                "model": "test-model",
                "parameters": {"temperature": 0.0, "max_tokens": 100},
                "input": {"messages": [{"role": "user", "content": "test"}]},
                "output": {"content": "response", "stop_reason": "end_turn"},
                "usage": {"input_tokens": 100, "output_tokens": 50, "latency_ms": 500},
            },
            {
                "call_id": "call_002",
                "timestamp": 1736942401000,
                "model": "test-model",
                "parameters": {"temperature": 0.0, "max_tokens": 100},
                "input": {"messages": [{"role": "user", "content": "test2"}]},
                "output": {"content": "error", "stop_reason": "end_turn"},
                "usage": {"input_tokens": 100, "output_tokens": 50, "latency_ms": 500},
            },
        ],
        "grade_index": {"submission_ids": ["sub_001"], "failed_ids": ["sub_002"]},
        "grades": [
            {
                "submission_id": "sub_001",
                "grade": 4,
                "confidence": 0.9,
                "grade_distribution": [0.0, 0.0, 0.0, 0.05, 0.85, 0.1],
                "justification": "Good work",
                "call_ids": ["call_001"],
                "graded_at": 1736942450000,
                "metadata": {},
            },
            {
                "submission_id": "sub_002",
                "grade": None,
                "confidence": None,
                "grade_distribution": None,
                "justification": None,
                "call_ids": ["call_002"],
                "graded_at": None,
                "error": {
                    "code": "content_policy_violation",
                    "message": "Content triggered safety filters",
                    "fatal": True,
                },
                "metadata": {},
            },
        ],
    }


@pytest.fixture
def egf_with_failed_grade_path(
    egf_with_failed_grade_data: dict[str, Any], tmp_path: Path
) -> Path:
    """Create an EGF file with a failed grade."""
    path = tmp_path / "with_failed.egf"
    data = egf_with_failed_grade_data
    with ZipFile(path, "w") as zf:
        zf.writestr("manifest.json", json.dumps(data["manifest"]))
        zf.writestr("llm_calls/_index.json", json.dumps(data["llm_index"]))
        for call in data["llm_calls"]:
            zf.writestr(f"llm_calls/{call['call_id']}.json", json.dumps(call))
        zf.writestr("grades/_index.json", json.dumps(data["grade_index"]))
        for grade in data["grades"]:
            zf.writestr(f"grades/{grade['submission_id']}.json", json.dumps(grade))
    return path


@pytest.fixture
def invalid_structure_egf_path(tmp_path: Path) -> Path:
    """Create EGF with missing required files."""
    path = tmp_path / "invalid_structure.egf"
    with ZipFile(path, "w") as zf:
        zf.writestr("manifest.json", "{}")  # Only manifest, missing others
    return path


@pytest.fixture
def invalid_json_egf_path(tmp_path: Path) -> Path:
    """Create EGF with invalid JSON."""
    path = tmp_path / "invalid_json.egf"
    with ZipFile(path, "w") as zf:
        zf.writestr("manifest.json", "not valid json")
        zf.writestr("llm_calls/_index.json", '{"call_ids": []}')
        zf.writestr("grades/_index.json", '{"submission_ids": [], "failed_ids": []}')
    return path


@pytest.fixture
def egf_with_long_description_path(tmp_path: Path) -> Path:
    """Create EGF with long description for truncation testing."""
    path = tmp_path / "long_desc.egf"
    manifest = {
        "egf_version": "1.0.0",
        "grading_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
        "created_at": 1736942400000,
        "source": {
            "task_id": "550e8400-e29b-41d4-a716-446655440000",
            "content_hash": "sha256:" + "a" * 64,
            "created_at": 1736856000000,
            "max_grade": 5,
        },
        "grading_config": {"description": "A" * 100},  # Very long description
        "statistics": {
            "submission_count": 1,
            "graded_count": 1,
            "total_llm_calls": 1,
            "total_input_tokens": 100,
            "total_output_tokens": 50,
        },
        "content_hash": "sha256:" + "b" * 64,
    }
    llm_call = {
        "call_id": "call_001",
        "timestamp": 1736942400000,
        "model": "test-model",
        "parameters": {"temperature": 0.0, "max_tokens": 100},
        "input": {"messages": [{"role": "user", "content": "test"}]},
        "output": {"content": "response", "stop_reason": "end_turn"},
        "usage": {"input_tokens": 100, "output_tokens": 50, "latency_ms": 500},
    }
    grade = {
        "submission_id": "sub_001",
        "grade": 4,
        "confidence": 0.9,
        "grade_distribution": [0.0, 0.0, 0.0, 0.05, 0.85, 0.1],
        "justification": "Good",
        "call_ids": ["call_001"],
        "graded_at": 1736942450000,
        "metadata": {},
    }
    grades_index = {"submission_ids": ["sub_001"], "failed_ids": []}
    with ZipFile(path, "w") as zf:
        zf.writestr("manifest.json", json.dumps(manifest))
        zf.writestr("llm_calls/_index.json", json.dumps({"call_ids": ["call_001"]}))
        zf.writestr("llm_calls/call_001.json", json.dumps(llm_call))
        zf.writestr("grades/_index.json", json.dumps(grades_index))
        zf.writestr("grades/sub_001.json", json.dumps(grade))
    return path


@pytest.fixture
def egf_with_top_p_path(tmp_path: Path) -> Path:
    """Create EGF with top_p parameter for viewer testing."""
    path = tmp_path / "with_top_p.egf"
    manifest = {
        "egf_version": "1.0.0",
        "grading_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
        "created_at": 1736942400000,
        "source": {
            "task_id": "550e8400-e29b-41d4-a716-446655440000",
            "content_hash": "sha256:" + "a" * 64,
            "created_at": 1736856000000,
            "max_grade": 5,
        },
        "grading_config": {"description": "Test"},
        "statistics": {
            "submission_count": 1,
            "graded_count": 1,
            "total_llm_calls": 1,
            "total_input_tokens": 100,
            "total_output_tokens": 50,
        },
        "content_hash": "sha256:" + "b" * 64,
    }
    llm_call = {
        "call_id": "call_001",
        "timestamp": 1736942400000,
        "model": "test-model",
        "parameters": {"temperature": 0.0, "max_tokens": 100, "top_p": 0.95},
        "input": {"messages": [{"role": "user", "content": "test"}]},
        "output": {"content": "response", "stop_reason": "end_turn"},
        "usage": {"input_tokens": 100, "output_tokens": 50, "latency_ms": 500},
    }
    grade = {
        "submission_id": "sub_001",
        "grade": 4,
        "confidence": 0.9,
        "grade_distribution": [0.0, 0.0, 0.0, 0.05, 0.85, 0.1],
        "justification": "Good",
        "call_ids": ["call_001"],
        "graded_at": 1736942450000,
        "metadata": {},
    }
    grades_index = {"submission_ids": ["sub_001"], "failed_ids": []}
    with ZipFile(path, "w") as zf:
        zf.writestr("manifest.json", json.dumps(manifest))
        zf.writestr("llm_calls/_index.json", json.dumps({"call_ids": ["call_001"]}))
        zf.writestr("llm_calls/call_001.json", json.dumps(llm_call))
        zf.writestr("grades/_index.json", json.dumps(grades_index))
        zf.writestr("grades/sub_001.json", json.dumps(grade))
    return path


@pytest.fixture
def egf_with_consistency_errors_path(tmp_path: Path) -> Path:
    """Create EGF that passes structure but fails consistency validation."""
    path = tmp_path / "bad_consistency.egf"
    manifest = {
        "egf_version": "1.0.0",
        "grading_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
        "created_at": 1736942400000,
        "source": {
            "task_id": "550e8400-e29b-41d4-a716-446655440000",
            "content_hash": "sha256:" + "a" * 64,
            "created_at": 1736856000000,
            "max_grade": 5,
        },
        "grading_config": {"description": "Test"},
        "statistics": {
            "submission_count": 1,
            "graded_count": 1,
            "total_llm_calls": 1,
            "total_input_tokens": 100,
            "total_output_tokens": 50,
        },
        "content_hash": "sha256:" + "b" * 64,
    }
    llm_call = {
        "call_id": "call_001",
        "timestamp": 1736942400000,
        "model": "test-model",
        "parameters": {"temperature": 0.0, "max_tokens": 100},
        "input": {"messages": [{"role": "user", "content": "test"}]},
        "output": {"content": "response", "stop_reason": "end_turn"},
        "usage": {"input_tokens": 100, "output_tokens": 50, "latency_ms": 500},
    }
    # Grade with wrong length distribution - will fail validation
    grade = {
        "submission_id": "sub_001",
        "grade": 4,
        "confidence": 0.9,
        "grade_distribution": [0.5, 0.5],  # Wrong length
        "justification": "Good",
        "call_ids": ["call_001"],
        "graded_at": 1736942450000,
        "metadata": {},
    }
    grades_index = {"submission_ids": ["sub_001"], "failed_ids": []}
    with ZipFile(path, "w") as zf:
        zf.writestr("manifest.json", json.dumps(manifest))
        zf.writestr("llm_calls/_index.json", json.dumps({"call_ids": ["call_001"]}))
        zf.writestr("llm_calls/call_001.json", json.dumps(llm_call))
        zf.writestr("grades/_index.json", json.dumps(grades_index))
        zf.writestr("grades/sub_001.json", json.dumps(grade))
    return path


@pytest.fixture
def sample_edf_path(tmp_path: Path) -> Path:
    """Create a sample EDF file for reference_edf testing."""
    from edf import EDF

    path = tmp_path / "sample.edf"
    edf = EDF(
        max_grade=20,
        task_id="550e8400-e29b-41d4-a716-446655440000",
    )
    edf.rubric = "# Rubric\n"

    # Create a simple distribution centered at grade 15
    dist = [0.0] * 21
    dist[15] = 1.0

    for sub_id in ["alice", "bob"]:
        edf.add_submission(
            submission_id=sub_id,
            grade=15,
            optimistic=dist.copy(),
            expected=dist.copy(),
            pessimistic=dist.copy(),
            content=f"Content from {sub_id}",
        )

    edf.save(path)
    return path


@pytest.fixture
def ephemeral_egf_dir(minimal_egf_data: dict[str, Any], tmp_path: Path) -> Path:
    """Create an unzipped EGF directory structure for ephemeral mode testing."""
    egf_dir = tmp_path / "ephemeral_egf"
    egf_dir.mkdir()

    # Write manifest.json
    (egf_dir / "manifest.json").write_text(
        json.dumps(minimal_egf_data["manifest"]), encoding="utf-8"
    )

    # Create llm_calls directory and files
    llm_dir = egf_dir / "llm_calls"
    llm_dir.mkdir()
    (llm_dir / "_index.json").write_text(
        json.dumps(minimal_egf_data["llm_index"]), encoding="utf-8"
    )
    (llm_dir / "call_001.json").write_text(
        json.dumps(minimal_egf_data["llm_call"]), encoding="utf-8"
    )

    # Create grades directory and files
    grades_dir = egf_dir / "grades"
    grades_dir.mkdir()
    (grades_dir / "_index.json").write_text(
        json.dumps(minimal_egf_data["grade_index"]), encoding="utf-8"
    )
    (grades_dir / "sub_001.json").write_text(
        json.dumps(minimal_egf_data["grade"]), encoding="utf-8"
    )

    return egf_dir


@pytest.fixture
def egf_with_all_failed_grades_path(tmp_path: Path) -> Path:
    """Create EGF with only failed grades (no successful grades)."""
    path = tmp_path / "all_failed.egf"
    manifest = {
        "egf_version": "1.0.0",
        "grading_id": "7c9e6679-7425-40de-944b-e07fc1f90ae9",
        "created_at": 1736942400000,
        "source": {
            "task_id": "550e8400-e29b-41d4-a716-446655440000",
            "content_hash": "sha256:" + "a" * 64,
            "created_at": 1736856000000,
            "max_grade": 5,
        },
        "grading_config": {"description": "All failed"},
        "statistics": {
            "submission_count": 1,
            "graded_count": 0,
            "total_llm_calls": 1,
            "total_input_tokens": 100,
            "total_output_tokens": 50,
        },
        "content_hash": "sha256:" + "d" * 64,
    }
    llm_call = {
        "call_id": "call_001",
        "timestamp": 1736942400000,
        "model": "test-model",
        "parameters": {"temperature": 0.0, "max_tokens": 100},
        "input": {"messages": [{"role": "user", "content": "test"}]},
        "output": {"content": "error", "stop_reason": "end_turn"},
        "usage": {"input_tokens": 100, "output_tokens": 50, "latency_ms": 500},
    }
    failed_grade = {
        "submission_id": "sub_001",
        "grade": None,
        "confidence": None,
        "grade_distribution": None,
        "justification": None,
        "call_ids": ["call_001"],
        "graded_at": None,
        "error": {
            "code": "content_policy_violation",
            "message": "Content triggered safety filters",
            "fatal": True,
        },
        "metadata": {},
    }
    grade_index = {"submission_ids": [], "failed_ids": ["sub_001"]}
    with ZipFile(path, "w") as zf:
        zf.writestr("manifest.json", json.dumps(manifest))
        zf.writestr("llm_calls/_index.json", json.dumps({"call_ids": ["call_001"]}))
        zf.writestr("llm_calls/call_001.json", json.dumps(llm_call))
        zf.writestr("grades/_index.json", json.dumps(grade_index))
        zf.writestr("grades/sub_001.json", json.dumps(failed_grade))
    return path


@pytest.fixture
def egf_with_empty_distribution_path(tmp_path: Path) -> Path:
    """Create EGF where a grade has an empty distribution (edge case)."""
    path = tmp_path / "empty_dist.egf"
    manifest = {
        "egf_version": "1.0.0",
        "grading_id": "7c9e6679-7425-40de-944b-e07fc1f90aea",
        "created_at": 1736942400000,
        "source": {
            "task_id": "550e8400-e29b-41d4-a716-446655440000",
            "content_hash": "sha256:" + "a" * 64,
            "created_at": 1736856000000,
            "max_grade": 5,
        },
        "grading_config": {"description": "Empty dist test"},
        "statistics": {
            "submission_count": 1,
            "graded_count": 1,
            "total_llm_calls": 1,
            "total_input_tokens": 100,
            "total_output_tokens": 50,
        },
        "content_hash": "sha256:" + "e" * 64,
    }
    llm_call = {
        "call_id": "call_001",
        "timestamp": 1736942400000,
        "model": "test-model",
        "parameters": {"temperature": 0.0, "max_tokens": 100},
        "input": {"messages": [{"role": "user", "content": "test"}]},
        "output": {"content": "response", "stop_reason": "end_turn"},
        "usage": {"input_tokens": 100, "output_tokens": 50, "latency_ms": 500},
    }
    # Grade with empty distribution list
    grade = {
        "submission_id": "sub_001",
        "grade": 4,
        "confidence": 0.9,
        "grade_distribution": [],  # Empty distribution
        "justification": "Good",
        "call_ids": ["call_001"],
        "graded_at": 1736942450000,
        "metadata": {},
    }
    grade_index = {"submission_ids": ["sub_001"], "failed_ids": []}
    with ZipFile(path, "w") as zf:
        zf.writestr("manifest.json", json.dumps(manifest))
        zf.writestr("llm_calls/_index.json", json.dumps({"call_ids": ["call_001"]}))
        zf.writestr("llm_calls/call_001.json", json.dumps(llm_call))
        zf.writestr("grades/_index.json", json.dumps(grade_index))
        zf.writestr("grades/sub_001.json", json.dumps(grade))
    return path


@pytest.fixture
def ephemeral_egf_dir_with_failed(
    egf_with_failed_grade_data: dict[str, Any], tmp_path: Path
) -> Path:
    """Create an unzipped EGF directory with a failed grade."""
    egf_dir = tmp_path / "ephemeral_egf_failed"
    egf_dir.mkdir()
    data = egf_with_failed_grade_data

    # Write manifest.json
    (egf_dir / "manifest.json").write_text(
        json.dumps(data["manifest"]), encoding="utf-8"
    )

    # Create llm_calls directory and files
    llm_dir = egf_dir / "llm_calls"
    llm_dir.mkdir()
    (llm_dir / "_index.json").write_text(
        json.dumps(data["llm_index"]), encoding="utf-8"
    )
    for call in data["llm_calls"]:
        (llm_dir / f"{call['call_id']}.json").write_text(
            json.dumps(call), encoding="utf-8"
        )

    # Create grades directory and files
    grades_dir = egf_dir / "grades"
    grades_dir.mkdir()
    (grades_dir / "_index.json").write_text(
        json.dumps(data["grade_index"]), encoding="utf-8"
    )
    for grade in data["grades"]:
        (grades_dir / f"{grade['submission_id']}.json").write_text(
            json.dumps(grade), encoding="utf-8"
        )

    return egf_dir
