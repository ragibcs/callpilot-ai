"""FreeSWITCH <-> Pipecat bridge enforcing mandatory BD recording disclosure."""

from dataclasses import dataclass

from api.services.voice.bangla_presets import VoicePreset, get_voice_preset


@dataclass(frozen=True)
class BridgedCallSession:
    call_uuid: str
    organization_id: int
    caller_e164: str
    preset: VoicePreset
    recording_enabled: bool
    disclosure_required: bool
    disclosure_text: str
    minio_recording_key: str


def prepare_freeswitch_pipecat_session(
    *,
    call_uuid: str,
    organization_id: int,
    caller_e164: str,
    preset_id: str = "bn-BD",
    recording_enabled: bool = True,
    custom_disclosure: str | None = None,
) -> BridgedCallSession:
    """Build a verified bridge spec; recording calls MUST play disclosure before media starts."""
    preset = get_voice_preset(preset_id)
    disclosure_text = (custom_disclosure or preset.disclosure_script).strip()
    if recording_enabled and not disclosure_text:
        raise ValueError("Recording disclosure text is mandatory for recorded calls")
    return BridgedCallSession(
        call_uuid=call_uuid,
        organization_id=organization_id,
        caller_e164=caller_e164,
        preset=preset,
        recording_enabled=recording_enabled,
        disclosure_required=recording_enabled,
        disclosure_text=disclosure_text,
        minio_recording_key=f"{organization_id}/recordings/{call_uuid}.wav",
    )
