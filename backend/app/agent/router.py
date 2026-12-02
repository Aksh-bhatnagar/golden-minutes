"""Decides whether a caller turn is an answer to the form question or a question
about the process (refunds, helpline, what to do). Rule-based on purpose: it is fast,
free, and testable. Process questions go to the grounded guidance branch."""
import re

_SPLIT = re.compile(r"[\s,.;:!?।\-\"'()]+")

TOPIC_TERMS = {
    # English
    "refund", "refunds", "recover", "recovery", "recovered", "freeze", "frozen", "block",
    "fir", "police", "complaint", "1930", "cybercrime", "helpline", "portal", "liability",
    "reversal", "reverse", "return", "safe", "money back", "get my money", "golden hour",
    "how long", "what should i do",
    "what do i do", "what happens", "is this official",
    # Hinglish / Hindi
    "wapas", "वापस", "paisa wapas", "पैसे वापस", "ब्लॉक", "शिकायत", "shikayat", "एफआईआर",
    "पुलिस", "हेल्पलाइन", "kitne din", "कितने दिन", "kya karun", "क्या करूं", "क्या करूँ",
    "क्या करना", "kya karna", "official hai", "kaun ho", "कौन हैं",
}

# Words that signal a question wherever they appear.
STRONG_MARKERS = {
    "kya", "क्या", "kaise", "कैसे", "kab", "कब", "kitne", "कितने", "kitna", "कितना",
    "milega", "मिलेगा", "milenge", "मिलेंगे", "how", "what", "when", "why", "sakta", "sakte",
    "sakti", "सकता", "सकते", "सकती", "chahiye", "चाहिए", "karun", "करूं", "करूँ", "karna",
    "करना", "dega", "देगा",
}
# Auxiliary verbs only start a question; inside a statement ("they said it will be
# refunded") they do not, so they count only as the first word.
WEAK_FIRST_WORDS = {"will", "should", "can", "could", "do", "does", "is", "are", "am", "would"}
FILLERS = {"so", "and", "but", "ok", "okay", "also", "then"}

_PHRASES = {t for t in TOPIC_TERMS if " " in t}
_WORDS = {t for t in TOPIC_TERMS if " " not in t}


def tokens(text: str) -> list[str]:
    return [t for t in _SPLIT.split(text.lower()) if t]


def _has_topic(text_lower: str, toks: list[str]) -> bool:
    if any(p in text_lower for p in _PHRASES):
        return True
    for term in _WORDS:
        if len(term) >= 5:
            if any(t.startswith(term) for t in toks):
                return True
        elif term in toks:
            return True
    return False


def _has_question(text: str, toks: list[str]) -> bool:
    if "?" in text or "？" in text or any(t in STRONG_MARKERS for t in toks):
        return True
    lead = [t for t in toks if t not in FILLERS][:1]
    return bool(lead) and lead[0] in WEAK_FIRST_WORDS


def classify_turn(transcript: str, asked_field: str | None, language: str = "en") -> str:
    """Return "guidance" for a process question, otherwise "collect"."""
    toks = tokens(transcript)

    # The opening narrative and very short replies are always data, never a question.
    if asked_field == "fraud_type" or len(toks) <= 3:
        return "collect"

    if _has_topic(transcript.lower(), toks) and _has_question(transcript, toks):
        return "guidance"
    return "collect"
