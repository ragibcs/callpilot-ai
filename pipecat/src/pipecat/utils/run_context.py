"""Async context variables for per-run org_id, run_id, and turn tracking."""

from contextvars import ContextVar

org_id_var: ContextVar[int | None] = ContextVar("org_id_var", default=None)
run_id_var: ContextVar[int | str | None] = ContextVar("run_id_var", default=None)
turn_var: ContextVar[int] = ContextVar("turn_var", default=0)


def get_current_org_id() -> int | None:
    return org_id_var.get()


def set_current_org_id(org_id: int | None):
    return org_id_var.set(org_id)


def get_current_run_id() -> int | str | None:
    return run_id_var.get()


def set_current_run_id(run_id: int | str | None):
    return run_id_var.set(run_id)
