"""Compatibility enum shim for Pipecat EndTaskReason and RealtimeFeedbackType."""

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


class RealtimeFeedbackType(StrEnum):
    USER_TRANSCRIPTION = "user_transcription"
    BOT_TEXT = "bot_text"
    FUNCTION_CALL_START = "function_call_start"
    FUNCTION_CALL_END = "function_call_end"
    TTFB_METRIC = "ttfb_metric"
    PROCESSING_METRIC = "processing_metric"
    NODE_TRANSITION = "node_transition"
    LATENCY_MEASURED = "latency_measured"
    PIPELINE_ERROR = "pipeline_error"
    SYSTEM = "system"
