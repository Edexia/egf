"""Tests for the validate CLI command."""

from pathlib import Path

from egf.cli.validate import run_validate


class TestRunValidate:
    """Tests for run_validate command."""

    def test_validate_valid_file(self, minimal_egf_path: Path, capsys) -> None:
        exit_code = run_validate(str(minimal_egf_path))
        captured = capsys.readouterr()

        assert exit_code == 0
        assert "Valid:" in captured.out
        assert "Grading ID:" in captured.out

    def test_validate_file_not_found(self, tmp_path: Path, capsys) -> None:
        exit_code = run_validate(str(tmp_path / "nonexistent.egf"))
        captured = capsys.readouterr()

        assert exit_code == 1
        assert "Error: File not found" in captured.out

    def test_validate_invalid_structure(
        self, invalid_structure_egf_path: Path, capsys
    ) -> None:
        exit_code = run_validate(str(invalid_structure_egf_path))
        captured = capsys.readouterr()

        assert exit_code == 1
        assert "Error:" in captured.out

    def test_validate_with_edf_crosscheck(
        self, minimal_egf_path: Path, sample_edf_path: Path, capsys
    ) -> None:
        # The EGF has different source info than the EDF, so this should fail
        exit_code = run_validate(str(minimal_egf_path), str(sample_edf_path))
        captured = capsys.readouterr()

        # Should fail because source hashes don't match
        assert exit_code == 1
        assert "Invalid:" in captured.out

    def test_validate_with_nonexistent_edf(
        self, minimal_egf_path: Path, tmp_path: Path, capsys
    ) -> None:
        exit_code = run_validate(str(minimal_egf_path), str(tmp_path / "missing.edf"))
        captured = capsys.readouterr()

        assert exit_code == 1
        assert "Invalid:" in captured.out

    def test_validate_consistency_errors(
        self, egf_with_consistency_errors_path: Path, capsys
    ) -> None:
        # This EGF passes structure but fails validation (wrong distribution length)
        exit_code = run_validate(str(egf_with_consistency_errors_path))
        captured = capsys.readouterr()

        assert exit_code == 1
        assert "Invalid:" in captured.out

    def test_validate_generic_exception(self, tmp_path: Path, capsys) -> None:
        # Create a corrupted file
        bad_file = tmp_path / "corrupt.egf"
        bad_file.write_text("not a zip file")

        exit_code = run_validate(str(bad_file))
        captured = capsys.readouterr()

        assert exit_code == 1
        assert "Error:" in captured.out
