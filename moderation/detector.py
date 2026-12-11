from dataclasses import dataclass
import re
import unicodedata


@dataclass(frozen=True)
class Decision:
    flagged: bool
    should_mute: bool
    reason: str = ""


# Explicit promotional invitations only. Generic greetings and ordinary discussion
# are intentionally not treated as spam.
HIGH_CONFIDENCE = [
    r"\bjoin\s+my\s+(bio|channel|group)\b",
    r"\bcheck\s+my\s+bio\b",
    r"\blink\s+in\s+my\s+bio\b",
    r"\bclick\s+my\s+(bio|link)\b",
    r"\bdm\s+me\s+for\s+(link|promo)\b",
    r"\bsubscribe\s+to\s+my\s+channel\b",
    r"\bjoin\s+my\s+private\s+(group|channel)\b",
    r"मेरे\s+बायो\s+में\s+लिंक",
    r"मेरी\s+बायो\s+चेक\s+करो",
    r"बायो\s+चेक\s+करो",
    r"मेरे\s+चैनल\s+में\s+जुड़ो",
    r"लिंक\s+के\s+लिए\s+डीएम",
]

AMBIGUOUS = [
    r"\bcheck\s+my\s+profile\b",
    r"\bjoin\s+my\s+channel\b",
    r"\bvisit\s+my\s+profile\b",
]

HIGH_RE = [re.compile(p, re.IGNORECASE) for p in HIGH_CONFIDENCE]
AMBIGUOUS_RE = [re.compile(p, re.IGNORECASE) for p in AMBIGUOUS]


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    return re.sub(r"\s+", " ", value).strip()


def inspect_text(value: str) -> Decision:
    text = normalize(value)
    if not text:
        return Decision(False, False)

    for pattern in HIGH_RE:
        if pattern.search(text):
            return Decision(True, True, "explicit promotional invitation")

    for pattern in AMBIGUOUS_RE:
        if pattern.search(text):
            return Decision(True, False, "possible promotion; admin review")

    return Decision(False, False)
