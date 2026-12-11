from dataclasses import dataclass
import re
import unicodedata
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Decision:
    flagged: bool
    should_mute: bool
    reason: str = ""
    category: str = "clean"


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
    r"\bfree\s+(gift|airdrop|crypto|token)\b",
    r"\bclaim\s+(your|my)\s+(reward|prize|gift)\b",
]
URL_RE = re.compile(r"(?i)(?:https?://|www\.)[^\s<>()]+")
HIGH_RE = [re.compile(p, re.IGNORECASE) for p in HIGH_CONFIDENCE]
AMBIGUOUS_RE = [re.compile(p, re.IGNORECASE) for p in AMBIGUOUS]


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    value = value.replace("\u200b", "").replace("\u200c", "").replace("\u200d", "")
    value = re.sub(r"[\u200e\u200f\u202a-\u202e]", "", value)
    return re.sub(r"\s+", " ", value).strip()


def extract_urls(value: str) -> list[str]:
    return [match.group(0).rstrip(".,!?;:") for match in URL_RE.finditer(value or "")]


def inspect_text(value: str) -> Decision:
    text = normalize(value)
    if not text:
        return Decision(False, False)
    if any(pattern.search(text) for pattern in HIGH_RE):
        return Decision(True, True, "explicit promotional invitation", "promotion")
    if any(pattern.search(text) for pattern in AMBIGUOUS_RE):
        return Decision(True, False, "possible scam/promotion; admin review", "review")
    for raw_url in extract_urls(text):
        candidate = raw_url if "://" in raw_url else "https://" + raw_url
        try:
            host = (urlsplit(candidate).hostname or "").casefold()
        except ValueError:
            host = ""
        if host == "t.me" or host == "telegram.me" or host.endswith(".t.me"):
            return Decision(True, False, "Telegram invite/link requires review", "link_review")
    return Decision(False, False)


def is_flood_candidate(text: str) -> bool:
    normalized = normalize(text)
    return bool(normalized) and len(normalized) <= 300
