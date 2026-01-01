"""Info command for displaying EGF file summary."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from egf.core import EGF
from egf.exceptions import EGFError


def format_timestamp(ms: int) -> str:
    """Format Unix milliseconds to ISO string."""
    dt = datetime.fromtimestamp(ms / 1000, tz=UTC)
    return dt.isoformat()


def run_info(file_path: str) -> int:
    """Display EGF file summary information.

    Args:
        file_path: Path to the .egf file.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    path = Path(file_path)

    if not path.exists():
        print(f"Error: File not found: {file_path}")
        return 1

    try:
        # Open without full validation for info display
        with EGF.open(path, validate=False) as egf:
            # Format timestamps
            created = format_timestamp(egf.created_at) if egf.created_at else "N/A"
            source_created = format_timestamp(egf.source.created_at)

            stats = egf.statistics
            failed_count = stats.submission_count - stats.graded_count

            print(f"EGF Version:     {egf.egf_version}")
            print(f"Grading ID:      {egf.grading_id}")
            print(f"Created:         {created}")
            print(f"Content Hash:    {egf.content_hash or 'N/A'}")
            print()
            print("Source EDF:")
            print(f"  Task ID:       {egf.source.task_id}")
            print(f"  Content Hash:  {egf.source.content_hash}")
            print(f"  Created:       {source_created}")
            print(f"  Max Grade:     {egf.source.max_grade}")
            print()
            print("Grading Config:")
            desc = egf.grading_config.description
            if len(desc) > 80:
                desc = desc[:77] + "..."
            print(f"  {desc}")
            print()
            print("Statistics:")
            print(f"  Submissions:   {stats.submission_count}")
            print(f"  Graded:        {stats.graded_count}")
            print(f"  Failed:        {failed_count}")
            print(f"  LLM Calls:     {stats.total_llm_calls}")
            print(f"  Input Tokens:  {stats.total_input_tokens:,}")
            print(f"  Output Tokens: {stats.total_output_tokens:,}")

        return 0

    except EGFError as e:
        print(f"Error: {e}")
        return 1
    except Exception as e:
        print(f"Error: {e}")
        return 1
