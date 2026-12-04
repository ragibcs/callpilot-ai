"""Bangladesh Voice AI Presets (Bangla bn-BD, Banglish Gemini Live, English)."""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class VoicePreset:
    id: str
    label: str
    mode: Literal["cascade", "native_s2s"]
    language_code: str
    stt_provider: str | None
    stt_model: str | None
    llm_provider: str
    llm_model: str
    tts_provider: str | None
    tts_voice: str | None
    disclosure_script: str
    target_median_latency_ms: int = 1200


BANGLA_VOICE_PRESETS: dict[str, VoicePreset] = {
    "bn-BD-cascade": VoicePreset(
        id="bn-BD-cascade",
        label="Bangla (Bangladesh) — Deepgram Nova-3 + Azure bn-BD",
        mode="cascade",
        language_code="bn-BD",
        stt_provider="deepgram",
        stt_model="nova-3",
        llm_provider="google",
        llm_model="gemini-2.5-flash",
        tts_provider="azure",
        tts_voice="bn-BD-NabanitaNeural",
        disclosure_script="মানের উন্নয়নের জন্য এই কলটি রেকর্ড করা হচ্ছে।",
        target_median_latency_ms=1100,
    ),
    "bn-BD-male": VoicePreset(
        id="bn-BD-male",
        label="Bangla (Bangladesh Male) — Deepgram Nova-3 + Azure Pradeep",
        mode="cascade",
        language_code="bn-BD",
        stt_provider="deepgram",
        stt_model="nova-3",
        llm_provider="google",
        llm_model="gemini-2.5-flash",
        tts_provider="azure",
        tts_voice="bn-BD-PradeepNeural",
        disclosure_script="মানের উন্নয়নের জন্য এই কলটি রেকর্ড করা হচ্ছে।",
        target_median_latency_ms=1100,
    ),
    "banglish-live": VoicePreset(
        id="banglish-live",
        label="Banglish Code-Switching — Gemini Live Native Audio",
        mode="native_s2s",
        language_code="bn-BD",
        stt_provider=None,
        stt_model=None,
        llm_provider="google_live",
        llm_model="gemini-2.5-flash-native-audio",
        tts_provider=None,
        tts_voice="Puck",
        disclosure_script="মানের উন্নয়নের জন্য এই কলটি রেকর্ড করা হচ্ছে। This call is recorded for quality assurance.",
        target_median_latency_ms=850,
    ),
    "en-US-cascade": VoicePreset(
        id="en-US-cascade",
        label="English — Deepgram Nova-3 + Azure Neural",
        mode="cascade",
        language_code="en-US",
        stt_provider="deepgram",
        stt_model="nova-3",
        llm_provider="openai",
        llm_model="gpt-4o-mini",
        tts_provider="azure",
        tts_voice="en-US-JennyNeural",
        disclosure_script="This call may be recorded for quality and training purposes.",
        target_median_latency_ms=950,
    ),
}


def get_voice_preset(preset_id: str) -> VoicePreset:
    if preset_id in BANGLA_VOICE_PRESETS:
        return BANGLA_VOICE_PRESETS[preset_id]
    if preset_id == "bn-BD":
        return BANGLA_VOICE_PRESETS["bn-BD-cascade"]
    if preset_id == "banglish":
        return BANGLA_VOICE_PRESETS["banglish-live"]
    if preset_id == "en-US":
        return BANGLA_VOICE_PRESETS["en-US-cascade"]
    raise KeyError(f"Unknown voice preset: {preset_id}")
