"""View command for starting the web viewer."""

from __future__ import annotations

import socket
import webbrowser
from pathlib import Path

import uvicorn


def find_available_port(start_port: int, max_tries: int = 100) -> int:
    """Find an available port starting from start_port.

    Args:
        start_port: Port to start searching from.
        max_tries: Maximum number of ports to try.

    Returns:
        First available port found.

    Raises:
        RuntimeError: If no available port found in range.
    """
    for offset in range(max_tries):
        port = start_port + offset
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("localhost", port))
                return port
            except OSError:
                continue
    raise RuntimeError(
        f"No available ports in range {start_port}-{start_port + max_tries}"
    )


def run_view(file_path: str, port: int, open_browser: bool) -> int:
    """Start FastAPI web viewer for EGF file.

    Args:
        file_path: Path to the .egf file.
        port: Port to serve on.
        open_browser: Whether to open browser automatically.

    Returns:
        Exit code (0 for normal exit, 1 for error).
    """
    from egf.viewer.app import create_app

    path = Path(file_path).resolve()

    if not path.exists():
        print(f"Error: File not found: {file_path}")
        return 1

    # Find available port
    try:
        actual_port = find_available_port(port)
    except RuntimeError as e:
        print(f"Error: {e}")
        return 1

    if actual_port != port:
        print(f"Port {port} in use, using port {actual_port}")

    print(f"Starting EGF viewer for: {path}")
    print(f"Open http://localhost:{actual_port} in your browser")
    print("Press Ctrl+C to stop")

    # Create FastAPI app
    app = create_app(path)

    # Open browser
    if open_browser:
        webbrowser.open(f"http://localhost:{actual_port}")

    try:
        uvicorn.run(app, host="localhost", port=actual_port, log_level="warning")
        return 0
    except KeyboardInterrupt:
        print("\nStopped")
        return 0
