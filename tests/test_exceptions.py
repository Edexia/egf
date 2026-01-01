"""Tests for exception classes."""

from egf.exceptions import (
    EGFConsistencyError,
    EGFError,
    EGFStructureError,
    EGFValidationError,
)


def test_egf_error_base() -> None:
    """Test base EGFError."""
    error = EGFError("Something went wrong")
    assert str(error) == "Something went wrong"
    assert isinstance(error, Exception)


def test_egf_validation_error_single() -> None:
    """Test EGFValidationError with single error."""
    error = EGFValidationError(["Missing file: manifest.json"])
    assert "1 error(s)" in str(error)
    assert "Missing file: manifest.json" in str(error)
    assert len(error.errors) == 1


def test_egf_validation_error_multiple() -> None:
    """Test EGFValidationError with multiple errors."""
    errors = [
        "Missing file: manifest.json",
        "Invalid grade: 25",
        "Distribution sum: 0.95",
    ]
    error = EGFValidationError(errors)
    assert "3 error(s)" in str(error)
    assert len(error.errors) == 3
    for e in errors:
        assert e in str(error)


def test_egf_validation_error_empty() -> None:
    """Test EGFValidationError with no errors."""
    error = EGFValidationError([])
    assert "0 error(s)" in str(error)
    assert len(error.errors) == 0


def test_egf_structure_error() -> None:
    """Test EGFStructureError."""
    error = EGFStructureError("Missing required file")
    assert str(error) == "Missing required file"
    assert isinstance(error, EGFError)


def test_egf_consistency_error() -> None:
    """Test EGFConsistencyError."""
    error = EGFConsistencyError("Task ID mismatch")
    assert str(error) == "Task ID mismatch"
    assert isinstance(error, EGFError)
