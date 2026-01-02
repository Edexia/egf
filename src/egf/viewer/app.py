"""FastAPI application for the EGF web viewer."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from egf.viewer.routes import create_api_router


def create_app(egf_path: Path) -> FastAPI:
    """Create FastAPI application for EGF viewer.

    Args:
        egf_path: Path to the EGF file or unzipped directory to view.

    Returns:
        Configured FastAPI application.
    """
    app = FastAPI(
        title="EGF Viewer",
        description="Interactive viewer for Edexia Grading Files",
    )

    # Store EGF path in app state
    app.state.egf_path = egf_path

    # Auto-detect if path is a directory (ephemeral mode)
    is_directory = egf_path.is_dir()
    app.state.is_directory = is_directory

    # Include API routes
    app.include_router(create_api_router(egf_path, is_directory=is_directory), prefix="/api")

    # Serve index.html at root
    @app.get("/", response_class=HTMLResponse)
    async def index() -> str:
        template_path = Path(__file__).parent / "templates" / "index.html"
        return template_path.read_text()

    return app
