"""Validate command for checking EGF file validity."""

from __future__ import annotations

from pathlib import Path

from egf.core import EGF
from egf.exceptions import EGFError, EGFValidationError
from egf.validation import validate_against_edf


def run_validate(file_path: str, edf_path: str | None = None) -> int:
    """Validate EGF file and optionally cross-validate against source EDF.

    Args:
        file_path: Path to the .egf file.
        edf_path: Optional path to source .edf file for cross-validation.

    Returns:
        Exit code (0 for valid, 1 for invalid/error).
    """
    path = Path(file_path)

    if not path.exists():
        print(f"Error: File not found: {file_path}")
        return 1

    try:
        with EGF.open(path, validate=True) as egf:
            errors = egf.validate()

            # Cross-validate with EDF if provided
            if edf_path:
                edf_errors = validate_against_edf(egf, edf_path)
                errors.extend(edf_errors)

            if errors:
                print(f"Invalid: {file_path}")
                for error in errors:
                    print(f"  - {error}")
                return 1
            else:
                stats = egf.statistics
                failed_count = stats.submission_count - stats.graded_count
                print(f"Valid: {file_path}")
                print(f"  Grading ID: {egf.grading_id}")
                print(f"  Submissions: {stats.graded_count} graded, {failed_count} failed")
                return 0

    except EGFValidationError as e:
        print(f"Invalid: {file_path}")
        for error in e.errors:
            print(f"  - {error}")
        return 1
    except EGFError as e:
        print(f"Error: {e}")
        return 1
    except Exception as e:
        print(f"Error: {e}")
        return 1
