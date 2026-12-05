"""Workflow-run usage accounting hook (local PostgreSQL accounting; external MPS removed)."""

from typing import Any

from loguru import logger


def _workflow_run_organization_id(workflow_run) -> int | None:
    workflow = getattr(workflow_run, "workflow", None)
    return getattr(workflow, "organization_id", None)


def _duration_seconds_from_usage_info(workflow_run) -> float | None:
    usage_info: dict[str, Any] = getattr(workflow_run, "usage_info", None) or {}
    duration = usage_info.get("call_duration_seconds")
    try:
        duration_seconds = float(duration)
    except (TypeError, ValueError):
        return None
    return duration_seconds if duration_seconds > 0 else None


async def report_workflow_run_platform_usage(workflow_run) -> None:
    """Local CallPilot AI billing accounts call minutes directly in Postgres; no external MPS calls."""
    org_id = _workflow_run_organization_id(workflow_run)
    duration = _duration_seconds_from_usage_info(workflow_run)
    if org_id is not None and duration is not None:
        logger.debug(
            "Workflow run {} completed for org {} ({}s); accounted locally without MPS",
            getattr(workflow_run, "id", None),
            org_id,
            duration,
        )
    return None


async def report_completed_workflow_run_platform_usage(workflow_run_id: int) -> None:
    """Completion task hook; local accounting happens directly via CDR/ESL listeners."""
    logger.debug(
        "Workflow run {} completion hook acknowledged locally without MPS",
        workflow_run_id,
    )
    return None
