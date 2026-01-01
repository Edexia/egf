"""Tests for the main CLI entry point."""

import sys
from unittest.mock import patch

import pytest

from egf.cli.main import create_parser, main


class TestCreateParser:
    """Tests for argument parser creation."""

    def test_parser_creation(self) -> None:
        parser = create_parser()
        assert parser.prog == "egf"

    def test_info_subcommand(self) -> None:
        parser = create_parser()
        args = parser.parse_args(["info", "test.egf"])
        assert args.command == "info"
        assert args.file == "test.egf"

    def test_validate_subcommand(self) -> None:
        parser = create_parser()
        args = parser.parse_args(["validate", "test.egf"])
        assert args.command == "validate"
        assert args.file == "test.egf"
        assert args.edf is None

    def test_validate_with_edf(self) -> None:
        parser = create_parser()
        args = parser.parse_args(["validate", "test.egf", "--edf", "source.edf"])
        assert args.command == "validate"
        assert args.edf == "source.edf"

    def test_view_subcommand(self) -> None:
        parser = create_parser()
        args = parser.parse_args(["view", "test.egf"])
        assert args.command == "view"
        assert args.file == "test.egf"
        assert args.port == 8080
        assert args.no_browser is False

    def test_view_with_options(self) -> None:
        parser = create_parser()
        args = parser.parse_args(["view", "test.egf", "-p", "3000", "--no-browser"])
        assert args.port == 3000
        assert args.no_browser is True

    def test_missing_command(self) -> None:
        parser = create_parser()
        with pytest.raises(SystemExit):
            parser.parse_args([])


class TestMain:
    """Tests for main entry point."""

    @patch("egf.cli.info.run_info")
    def test_main_info(self, mock_run_info) -> None:
        mock_run_info.return_value = 0
        with patch.object(sys, "argv", ["egf", "info", "test.egf"]):
            result = main()
        assert result == 0
        mock_run_info.assert_called_once_with("test.egf")

    @patch("egf.cli.validate.run_validate")
    def test_main_validate(self, mock_run_validate) -> None:
        mock_run_validate.return_value = 0
        with patch.object(sys, "argv", ["egf", "validate", "test.egf"]):
            result = main()
        assert result == 0
        mock_run_validate.assert_called_once_with("test.egf", None)

    @patch("egf.cli.validate.run_validate")
    def test_main_validate_with_edf(self, mock_run_validate) -> None:
        mock_run_validate.return_value = 0
        with patch.object(
            sys, "argv", ["egf", "validate", "test.egf", "--edf", "source.edf"]
        ):
            result = main()
        assert result == 0
        mock_run_validate.assert_called_once_with("test.egf", "source.edf")

    @patch("egf.cli.view.run_view")
    def test_main_view(self, mock_run_view) -> None:
        mock_run_view.return_value = 0
        with patch.object(sys, "argv", ["egf", "view", "test.egf"]):
            result = main()
        assert result == 0
        mock_run_view.assert_called_once_with("test.egf", 8080, True)

    @patch("egf.cli.view.run_view")
    def test_main_view_no_browser(self, mock_run_view) -> None:
        mock_run_view.return_value = 0
        with patch.object(sys, "argv", ["egf", "view", "test.egf", "--no-browser"]):
            result = main()
        assert result == 0
        mock_run_view.assert_called_once_with("test.egf", 8080, False)
