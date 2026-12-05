"""Compatibility enum shim for Pipecat EndTaskReason and RealtimeFeedbackType."""

from enum import StrEnum


class EndTaskReason(StrEnum):
    CALL_DURATION_EXCEEDED = "call_duration_exceeded"
    CALL_TRANSFERRED = "call_transferred"
    END_CALL = "end_call"
    END_CALL_TOOL_REASON = "end_call_tool"
    PIPELINE_ERROR = "pipeline_error"
    SYSTEM_CANCELLED = "system_cancelled"
    TRANSFER_CALL = "transfer_call"
    UNEXPECTED_ERROR = "unexpected_error"
    USER_HANGUP = "user_hangup"
    USER_IDLE_MAX_DURATION_EXCEEDED = "user_idle_max_duration_exceeded"
    USER_QUALIFIED = "user_qualified"
    VOICEMAIL_DETECTED = "voicemail_detected"
    UNKNOWN = "unknown"


class RealtimeFeedbackType(StrEnum):
    BOT_STARTED_SPEAKING = "bot_started_speaking"
    BOT_STOPPED_SPEAKING = "bot_stopped_speaking"
    BOT_TEXT = "bot_text"
    FUNCTION_CALL_END = "function_call_end"
    FUNCTION_CALL_START = "function_call_start"
    LATENCY_MEASURED = "latency_measured"
    NODE_TRANSITION = "node_transition"
    PIPELINE_ERROR = "pipeline_error"
    PROCESSING_METRIC = "processing_metric"
    SYSTEM = "system"
    TTFB_METRIC = "ttfb_metric"
    USER_MUTE_STARTED = "user_mute_started"
    USER_MUTE_STOPPED = "user_mute_stopped"
    USER_TRANSCRIPTION = "user_transcription"
