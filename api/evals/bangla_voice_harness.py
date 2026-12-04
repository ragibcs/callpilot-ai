"""30-Call Voice Evaluation Harness (10 Bangla, 10 Banglish, 10 English, 8kHz G.711)."""

from dataclasses import dataclass
from statistics import median
from typing import Callable, Literal


@dataclass(frozen=True)
class VoiceEvalCase:
    case_id: str
    cohort: Literal["bangla", "banglish", "english"]
    sample_rate_hz: int
    codec: str
    reference_transcript: str
    expected_intent: str


@dataclass(frozen=True)
class VoiceEvalResult:
    case_id: str
    cohort: str
    wer: float
    e2e_latency_ms: float
    barge_in_clean: bool
    intent_matched: bool


def build_default_30_call_suite() -> list[VoiceEvalCase]:
    """Generate the canonical 30-call Bangladesh PSTN evaluation suite (8kHz G.711)."""
    cases: list[VoiceEvalCase] = []
    bangla_prompts = [
        ("আমার বিকাশ লেনদেন ব্যর্থ হয়েছে", "mfs_tx_failed"),
        ("আমার কার্ডটি ব্লক করতে চাই", "card_block"),
        ("আজকে ডাক্তারের অ্যাপয়েন্টমেন্ট নিতে চাই", "hospital_booking"),
        ("আমার অর্ডারের ডেলিভারি কবে হবে", "order_status"),
        ("ব্যালেন্স চেক করতে পারছি না", "balance_inquiry"),
        ("পিন রিসেট করার নিয়ম কী", "pin_reset"),
        ("হোম ডেলিভারি চার্জ কত টাকা", "delivery_fee"),
        ("আমি একজন প্রতিনিধির সাথে কথা বলতে চাই", "human_handoff"),
        ("দয়া করে আর কল দেবেন না", "dnd_opt_out"),
        ("আমার অ্যাকাউন্টের স্টেটমেন্ট দরকার", "account_statement"),
    ]
    banglish_prompts = [
        ("Vai amar bKash cash-out pending dekhaiche", "mfs_tx_failed"),
        ("Amar credit card block kore den please", "card_block"),
        ("Dr. Rahman er appointment book korte chai kal ke", "hospital_booking"),
        ("Order number 4521 er delivery status ki", "order_status"),
        ("Internet package renew hocche na keno", "telco_pack"),
        ("EMI installment koto taka porbe monthly", "bank_emi"),
        ("Cash on delivery confirm korte phone disi", "cod_confirm"),
        ("Human agent er sathe kotha bolbo ekhon", "human_handoff"),
        ("Promotional call off kore den DND te rakhen", "dnd_opt_out"),
        ("Branch location Gulshan 2 e kothay", "branch_info"),
    ]
    english_prompts = [
        ("My bKash transaction failed and money was deducted", "mfs_tx_failed"),
        ("Please block my lost debit card immediately", "card_block"),
        ("I want to book a cardiology appointment tomorrow", "hospital_booking"),
        ("Where is my e-commerce order number 9012", "order_status"),
        ("How do I reset my mobile banking PIN", "pin_reset"),
        ("What is the international roaming rate", "telco_roaming"),
        ("Confirming my cash on delivery order", "cod_confirm"),
        ("Transfer me to a human support agent", "human_handoff"),
        ("Please add my number to the Do Not Disturb list", "dnd_opt_out"),
        ("I need my last three months bank statement", "account_statement"),
    ]

    for idx, (text, intent) in enumerate(bangla_prompts, start=1):
        cases.append(VoiceEvalCase(f"bn-{idx:02d}", "bangla", 8000, "PCMU", text, intent))
    for idx, (text, intent) in enumerate(banglish_prompts, start=1):
        cases.append(VoiceEvalCase(f"bng-{idx:02d}", "banglish", 8000, "PCMU", text, intent))
    for idx, (text, intent) in enumerate(english_prompts, start=1):
        cases.append(VoiceEvalCase(f"en-{idx:02d}", "english", 8000, "PCMU", text, intent))
    return cases


def compute_wer(reference: str, hypothesis: str) -> float:
    ref_words = reference.strip().lower().split()
    hyp_words = hypothesis.strip().lower().split()
    if not ref_words:
        return 0.0
    dp = [[0] * (len(hyp_words) + 1) for _ in range(len(ref_words) + 1)]
    for i in range(len(ref_words) + 1):
        dp[i][0] = i
    for j in range(len(hyp_words) + 1):
        dp[0][j] = j
    for i in range(1, len(ref_words) + 1):
        for j in range(1, len(hyp_words) + 1):
            cost = 0 if ref_words[i - 1] == hyp_words[j - 1] else 1
            dp[i][j] = min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost)
    return round(dp[len(ref_words)][len(hyp_words)] / len(ref_words), 4)


def run_voice_eval_suite(
    runner: Callable[[VoiceEvalCase], VoiceEvalResult],
    cases: list[VoiceEvalCase] | None = None,
) -> dict[str, object]:
    suite = cases or build_default_30_call_suite()
    results = [runner(case) for case in suite]
    latencies = [r.e2e_latency_ms for r in results]
    med_latency = median(latencies) if latencies else 0.0
    avg_wer = round(sum(r.wer for r in results) / len(results), 4) if results else 0.0
    barge_in_rate = round(
        sum(1 for r in results if r.barge_in_clean) / len(results), 4
    ) if results else 0.0
    intent_acc = round(
        sum(1 for r in results if r.intent_matched) / len(results), 4
    ) if results else 0.0
    return {
        "total_cases": len(results),
        "median_e2e_latency_ms": med_latency,
        "passes_latency_slo": med_latency < 1200.0,
        "average_wer": avg_wer,
        "barge_in_pass_rate": barge_in_rate,
        "intent_accuracy": intent_acc,
    }
