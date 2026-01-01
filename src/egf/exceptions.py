"""Exception classes for the EGF SDK."""

from __future__ import annotations


class EGFError(Exception):
    """Base exception for all EGF errors."""

    pass


class EGFValidationError(EGFError):
    """Validation failure with detailed error list.

    Attributes:
        errors: List of specific validation error messages.
    """

    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        message = f"EGF validation failed with {len(errors)} error(s)"
        if errors:
            message += ":\n  - " + "\n  - ".join(errors)
        super().__init__(message)


class EGFStructureError(EGFError):
    """Missing required files in archive."""

    pass


class EGFConsistencyError(EGFError):
    """Cross-file data mismatches."""

    pass
