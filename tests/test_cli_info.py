"""Tests for the info CLI command."""

from pathlib import Path

from egf.cli.info import format_timestamp, run_info


class TestFormatTimestamp:
    """Tests for timestamp formatting."""

    def test_format_timestamp(self) -> None:
        result = format_timestamp(1736942400000)
        assert "2025-01-15" in result
        assert "12:00:00" in result

    def test_format_timestamp_zero(self) -> None:
        result = format_timestamp(0)
        assert "1970-01-01" in result


class TestRunInfo:
    """Tests for run_info command."""

    def test_info_valid_file(self, minimal_egf_path: Path, capsys) -> None:
        exit_code = run_info(str(minimal_egf_path))
        captured = capsys.readouterr()

        assert exit_code == 0
        assert "EGF Version:" in captured.out
        assert "1.0.0" in captured.out
        assert "Grading ID:" in captured.out
        assert "Source EDF:" in captured.out
        assert "Statistics:" in captured.out

    def test_info_file_not_found(self, tmp_path: Path, capsys) -> None:
        exit_code = run_info(str(tmp_path / "nonexistent.egf"))
        captured = capsys.readouterr()

        assert exit_code == 1
        assert "Error: File not found" in captured.out

    def test_info_invalid_structure(self, invalid_structure_egf_path: Path, capsys) -> None:
        exit_code = run_info(str(invalid_structure_egf_path))
        captured = capsys.readouterr()

        assert exit_code == 1
        assert "Error:" in captured.out

    def test_info_long_description(self, minimal_egf_path: Path, capsys) -> None:
        # The description in minimal_egf_data is short, so it should display fully
        exit_code = run_info(str(minimal_egf_path))
        captured = capsys.readouterr()

        assert exit_code == 0
        assert "Grading Config:" in captured.out

    def test_info_truncates_long_description(
        self, egf_with_long_description_path: Path, capsys
    ) -> None:
        exit_code = run_info(str(egf_with_long_description_path))
        captured = capsys.readouterr()

        assert exit_code == 0
        # Description should be truncated with "..."
        assert "..." in captured.out

    def test_info_generic_exception(self, tmp_path: Path, capsys) -> None:
        # Create a corrupted file that will cause an unexpected exception
        bad_file = tmp_path / "corrupt.egf"
        bad_file.write_text("not a zip file")

        exit_code = run_info(str(bad_file))
        captured = capsys.readouterr()

        assert exit_code == 1
        assert "Error:" in captured.out
