"""Compatibility enum shim for Pipecat EndTaskReason."""

from enum import StrEnum


class EndTaskReason(StrEnum):
    CALL_DURATION_EXCEEDED = "call_duration_exceeded"
    CALL_TRANSFERRED = "call_transferred"
    USER_QUALIFIED = "user_qualified"
    USER_IDLE_MAX_DURATION_EXCEEDED = "user_idle_max_duration_exceeded"
    VOICEMAIL_DETECTED = "voicemail_detected"
    END_CALL_TOOL_REASON = "end_call_tool"
    UNEXPECTED_ERROR = "unexpected_error"
    USER_HANGUP = "user_hangup"
    UNKNOWN = "unknown"
