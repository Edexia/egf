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
    path = tmp_path / "sample.edf"
    with ZipFile(path, "w") as zf:
        manifest = {
            "edf_version": "1.0.0",
            "task_id": "550e8400-e29b-41d4-a716-446655440000",
            "content_hash": "sha256:" + "e" * 64,
            "created_at": 1736856000000,
            "content_format": "markdown",
            "submission_count": 2,
            "has_rubric": True,
            "has_prompt": False,
            "additional_data": {"task": [], "submission": []},
        }
        task_core = {
            "task_id": "550e8400-e29b-41d4-a716-446655440000",
            "version": 1,
            "max_grade": 20,
        }
        submissions_index = {"submission_ids": ["alice", "bob"]}
        zf.writestr("manifest.json", json.dumps(manifest))
        zf.writestr("task/core.json", json.dumps(task_core))
        zf.writestr("task/rubric.md", "# Rubric\n")
        zf.writestr("submissions/_index.json", json.dumps(submissions_index))
        for sub_id in ["alice", "bob"]:
            sub_core = {
                "submission_id": sub_id,
                "grade": 15,
                "grade_distributions": {
                    "optimistic": [0.0] * 21,
                    "expected": [0.0] * 21,
                    "pessimistic": [0.0] * 21,
                },
            }
            sub_core["grade_distributions"]["optimistic"][15] = 1.0
            sub_core["grade_distributions"]["expected"][15] = 1.0
            sub_core["grade_distributions"]["pessimistic"][15] = 1.0
            zf.writestr(f"submissions/{sub_id}/core.json", json.dumps(sub_core))
            zf.writestr(f"submissions/{sub_id}/content.md", f"Content from {sub_id}")
    return path
