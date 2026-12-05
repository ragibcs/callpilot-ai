"""Compatibility shim for Dograh's langfuse_helpers."""

import os
from typing import Callable

_resolver: Callable[..., bool] | None = None


def mark_trace_public(*args, **kwargs) -> None:
    return None


def set_trace_public_resolver(resolver: Callable[..., bool] | None) -> None:
    global _resolver
    _resolver = resolver


def traces_public_from_env() -> bool:
    return os.getenv("LANGFUSE_TRACES_PUBLIC", "false").lower() == "true"
