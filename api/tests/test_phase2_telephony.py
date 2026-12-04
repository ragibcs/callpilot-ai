"""Phase 2 Gate Tests: FreeSWITCH ESL, Pipecat bridge disclosure, BD presets, 30-call eval harness, RBAC & E.164."""

import pytest

from api.evals.bangla_voice_harness import (
    VoiceEvalCase,
    VoiceEvalResult,
    build_default_30_call_suite,
    compute_wer,
    run_voice_eval_suite,
)
from api.services.voice.freeswitch_esl import FreeSWITCHESLClient
from api.services.voice.freeswitch_pipecat_bridge import prepare_freeswitch_pipecat_session
from api.services.voice.bangla_presets import BANGLA_VOICE_PRESETS, get_voice_preset


def test_bangla_voice_presets_cover_bangla_banglish_english():
    assert "bn-BD-cascade" in BANGLA_VOICE_PRESETS
    assert "banglish-live" in BANGLA_VOICE_PRESETS
    assert "en-US-cascade" in BANGLA_VOICE_PRESETS
    bn = get_voice_preset("bn-BD")
    assert bn.tts_voice == "bn-BD-NabanitaNeural"
    assert bn.stt_provider == "deepgram" and bn.stt_model == "nova-3"
    bng = get_voice_preset("banglish")
    assert bng.mode == "native_s2s" and bng.llm_provider == "google_live"


def test_freeswitch_esl_commands_normalize_e164_and_tenant_scope():
    esl = FreeSWITCHESLClient(host="127.0.0.1", port=8021, password="secret")
    cmd = esl.build_originate_command(
        organization_id=42,
        trunk_gateway="amberit",
        destination_phone="01712345678",
        caller_id="+8809612000111",
        language="bn-BD",
    )
    rendered = cmd.format_api()
    assert "+8801712345678" in rendered
    assert "+8809612000111" in rendered
    assert "callpilot_org_id=42" in rendered
    assert "org_42_amberit" in rendered

    sup_cmd = esl.build_supervisor_monitor_command(
        supervisor_uuid="sup-1", target_call_uuid="call-9", mode="whisper"
    )
    assert sup_cmd.format_api() == "api uuid_eavesdrop sup-1 call-9 w"


def test_freeswitch_pipecat_bridge_enforces_recording_disclosure():
    session = prepare_freeswitch_pipecat_session(
        call_uuid="call-uuid-123",
        organization_id=7,
        caller_e164="+8801712345678",
        preset_id="bn-BD",
        recording_enabled=True,
    )
    assert session.disclosure_required is True
    assert len(session.disclosure_text) > 0
    assert session.minio_recording_key == "7/recordings/call-uuid-123.wav"


def test_30_call_bangla_banglish_english_eval_harness():
    suite = build_default_30_call_suite()
    assert len(suite) == 30
    assert sum(1 for c in suite if c.cohort == "bangla") == 10
    assert sum(1 for c in suite if c.cohort == "banglish") == 10
    assert sum(1 for c in suite if c.cohort == "english") == 10
    assert all(c.sample_rate_hz == 8000 and c.codec == "PCMU" for c in suite)

    assert compute_wer("amar bkash failed", "amar bkash failed") == 0.0
    assert compute_wer("amar bkash failed", "amar nagad failed") == pytest.approx(0.3333, abs=0.01)

    def _sim_runner(case: VoiceEvalCase) -> VoiceEvalResult:
        return VoiceEvalResult(
            case_id=case.case_id,
            cohort=case.cohort,
            wer=0.08,
            e2e_latency_ms=890.0 if case.cohort == "banglish" else 1020.0,
            barge_in_clean=True,
            intent_matched=True,
        )

    summary = run_voice_eval_suite(_sim_runner, suite)
    assert summary["total_cases"] == 30
    assert summary["passes_latency_slo"] is True
    assert summary["median_e2e_latency_ms"] < 1200.0
    assert summary["barge_in_pass_rate"] == 1.0
