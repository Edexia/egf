"""API routes for the EGF web viewer."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from fastapi import APIRouter, HTTPException

from egf.core import EGF
from egf.models import FailedGradeResult


def create_api_router(egf_path: Path, is_directory: bool = False) -> APIRouter:
    """Create API router with EGF data endpoints.

    Args:
        egf_path: Path to the EGF file or unzipped directory.
        is_directory: Whether egf_path is a directory (ephemeral mode).

    Returns:
        Configured APIRouter.
    """
    router = APIRouter()

    @contextmanager
    def _open_egf() -> Iterator[EGF]:
        """Open EGF from file or directory."""
        if is_directory:
            egf = EGF.from_directory(egf_path, dangerously_load_unzipped_egf=True)
            try:
                yield egf
            finally:
                egf.close()
        else:
            with EGF.open(egf_path, validate=False) as egf:
                yield egf

    @router.get("/manifest")
    async def get_manifest() -> dict[str, Any]:
        """Get manifest data."""
        with _open_egf() as egf:
            stats = egf.statistics
            return {
                "egf_version": egf.egf_version,
                "grading_id": egf.grading_id,
                "created_at": egf.created_at,
                "content_hash": egf.content_hash,
                "source": {
                    "task_id": egf.source.task_id,
                    "content_hash": egf.source.content_hash,
                    "created_at": egf.source.created_at,
                    "max_grade": egf.source.max_grade,
                },
                "grading_config": {
                    "description": egf.grading_config.description,
                },
                "statistics": {
                    "submission_count": stats.submission_count,
                    "graded_count": stats.graded_count,
                    "total_llm_calls": stats.total_llm_calls,
                    "total_input_tokens": stats.total_input_tokens,
                    "total_output_tokens": stats.total_output_tokens,
                },
            }

    @router.get("/grades")
    async def list_grades() -> dict[str, Any]:
        """List all grade results (summary)."""
        with _open_egf() as egf:
            successful = []
            for g in egf.successful_grades:
                successful.append(
                    {
                        "submission_id": g.submission_id,
                        "grade": g.grade,
                        "confidence": g.confidence,
                    }
                )

            failed = []
            for fg in egf.failed_grades:
                failed.append(
                    {
                        "submission_id": fg.submission_id,
                        "error_code": fg.error.code,
                    }
                )

            return {
                "successful": successful,
                "failed": failed,
            }

    @router.get("/grades/{submission_id}")
    async def get_grade(submission_id: str) -> dict[str, Any]:
        """Get full grade details for a submission."""
        with _open_egf() as egf:
            try:
                grade = egf.get_grade(submission_id)
            except KeyError:
                raise HTTPException(404, f"Submission not found: {submission_id}") from None

            if isinstance(grade, FailedGradeResult):
                return {
                    "submission_id": grade.submission_id,
                    "failed": True,
                    "error": {
                        "code": grade.error.code,
                        "message": grade.error.message,
                        "fatal": grade.error.fatal,
                    },
                    "call_ids": grade.call_ids,
                    "metadata": grade.metadata,
                }
            else:
                return {
                    "submission_id": grade.submission_id,
                    "failed": False,
                    "grade": grade.grade,
                    "confidence": grade.confidence,
                    "grade_distribution": grade.grade_distribution,
                    "justification": grade.justification,
                    "call_ids": grade.call_ids,
                    "graded_at": grade.graded_at,
                    "metadata": grade.metadata,
                }

    @router.get("/llm_calls")
    async def list_llm_calls() -> dict[str, Any]:
        """List all LLM calls (summary)."""
        with _open_egf() as egf:
            calls = []
            for c in egf.llm_calls:
                calls.append(
                    {
                        "call_id": c.call_id,
                        "model": c.model,
                        "timestamp": c.timestamp,
                        "input_tokens": c.usage.input_tokens,
                        "output_tokens": c.usage.output_tokens,
                    }
                )
            return {"calls": calls}

    @router.get("/llm_calls/{call_id}")
    async def get_llm_call(call_id: str) -> dict[str, Any]:
        """Get full LLM call details."""
        with _open_egf() as egf:
            try:
                call = egf.get_llm_call(call_id)
            except KeyError:
                raise HTTPException(404, f"Call not found: {call_id}") from None

            params = {
                "temperature": call.parameters.temperature,
                "max_tokens": call.parameters.max_tokens,
            }
            if call.parameters.top_p is not None:
                params["top_p"] = call.parameters.top_p
            params.update(call.parameters.extra)

            usage = {
                "input_tokens": call.usage.input_tokens,
                "output_tokens": call.usage.output_tokens,
                "latency_ms": call.usage.latency_ms,
            }
            usage.update(call.usage.extra)

            return {
                "call_id": call.call_id,
                "timestamp": call.timestamp,
                "model": call.model,
                "parameters": params,
                "input": {
                    "system": call.input.system,
                    "messages": [
                        {"role": m.role, "content": m.content}
                        for m in call.input.messages
                    ],
                },
                "output": {
                    "content": call.output.content,
                    "stop_reason": call.output.stop_reason,
                },
                "usage": usage,
            }

    return router
