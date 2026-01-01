"""Tests for the view CLI command."""

import socket
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from egf.cli.view import find_available_port, run_view


class TestFindAvailablePort:
    """Tests for find_available_port."""

    def test_first_port_available(self) -> None:
        # Find a port that's likely available
        port = find_available_port(49000)
        assert 49000 <= port < 49100

    def test_port_in_use_finds_next(self) -> None:
        # Bind to a port, then try to find one starting there
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.bind(("localhost", 49100))
            # Now find_available_port should skip 49100
            port = find_available_port(49100)
            assert port != 49100
            assert port > 49100
        finally:
            sock.close()

    def test_no_available_ports(self) -> None:
        # Mock socket to always fail
        with patch("socket.socket") as mock_socket:
            mock_instance = MagicMock()
            mock_instance.bind.side_effect = OSError("Port in use")
            mock_socket.return_value.__enter__.return_value = mock_instance

            with pytest.raises(RuntimeError, match="No available ports"):
                find_available_port(49000, max_tries=5)


class TestRunView:
    """Tests for run_view command."""

    def test_view_file_not_found(self, tmp_path: Path, capsys) -> None:
        exit_code = run_view(str(tmp_path / "nonexistent.egf"), 8080, False)
        captured = capsys.readouterr()

        assert exit_code == 1
        assert "Error: File not found" in captured.out

    def test_view_starts_server(
        self, minimal_egf_path: Path, capsys
    ) -> None:
        with patch("egf.cli.view.uvicorn") as mock_uvicorn, \
             patch("egf.cli.view.webbrowser") as mock_browser:
            mock_uvicorn.run.return_value = None

            exit_code = run_view(str(minimal_egf_path), 8080, True)
            captured = capsys.readouterr()

            assert exit_code == 0
            assert "Starting EGF viewer" in captured.out
            mock_uvicorn.run.assert_called_once()
            mock_browser.open.assert_called_once()

    def test_view_no_browser(self, minimal_egf_path: Path, capsys) -> None:
        with patch("egf.cli.view.uvicorn") as mock_uvicorn:
            mock_uvicorn.run.return_value = None

            exit_code = run_view(str(minimal_egf_path), 8080, False)

            assert exit_code == 0
            mock_uvicorn.run.assert_called_once()

    def test_view_keyboard_interrupt(
        self, minimal_egf_path: Path, capsys
    ) -> None:
        with patch("egf.cli.view.uvicorn") as mock_uvicorn:
            mock_uvicorn.run.side_effect = KeyboardInterrupt()

            exit_code = run_view(str(minimal_egf_path), 8080, False)
            captured = capsys.readouterr()

            assert exit_code == 0
            assert "Stopped" in captured.out

    def test_view_port_fallback(
        self, minimal_egf_path: Path, capsys
    ) -> None:
        with patch("egf.cli.view.find_available_port") as mock_find_port, \
             patch("egf.cli.view.uvicorn") as mock_uvicorn:
            mock_find_port.return_value = 8081  # Different from requested 8080
            mock_uvicorn.run.return_value = None

            exit_code = run_view(str(minimal_egf_path), 8080, False)
            captured = capsys.readouterr()

            assert exit_code == 0
            assert "Port 8080 in use" in captured.out
            assert "8081" in captured.out

    def test_view_no_available_ports(
        self, minimal_egf_path: Path, capsys
    ) -> None:
        with patch("egf.cli.view.find_available_port") as mock_find_port:
            mock_find_port.side_effect = RuntimeError("No available ports")

            exit_code = run_view(str(minimal_egf_path), 8080, False)
            captured = capsys.readouterr()

            assert exit_code == 1
            assert "Error:" in captured.out
