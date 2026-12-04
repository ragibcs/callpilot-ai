"""FAQ-gap mining ported from MIT Aiva-main/lib/faqSuggest.ts."""

from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class FAQSuggestion:
    question: str
    occurrences: int
    language: str


def mine_faq_suggestions(
    unresolved_questions: list[str], *, min_occurrences: int = 2, limit: int = 10
) -> list[FAQSuggestion]:
    """Group repeated unresolved caller questions into candidate KB FAQs."""
    normalized = [q.strip() for q in unresolved_questions if q and q.strip()]
    counts = Counter(normalized)
    suggestions: list[FAQSuggestion] = []
    for question, count in counts.most_common(limit):
        if count < min_occurrences:
            continue
        has_bangla = any("\u0980" <= ch <= "\u09FF" for ch in question)
        suggestions.append(
            FAQSuggestion(
                question=question,
                occurrences=count,
                language="bn-BD" if has_bangla else "en-US",
            )
        )
    return suggestions
