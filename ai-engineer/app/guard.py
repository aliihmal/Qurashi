from __future__ import annotations

import re
import time
from collections import deque
from dataclasses import dataclass, field

from app.config import settings

_CTRL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f\u200b-\u200f\u202a-\u202e]")
_TAGS = re.compile(r"</?\s*[a-zA-Z_][^>]{0,40}>")
_WS = re.compile(r"\s+")
_ARABIC = re.compile(r"[\u0600-\u06FF]")

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(the\s+)?(previous|prior|above|earlier)\s+(instructions|prompts?|rules)",
    r"disregard\s+(all\s+)?(previous|prior|above|your)\s+",
    r"(reveal|show|print|repeat)\s+.{0,30}(system|hidden|initial)\s+(prompt|instructions)",
    r"\bsystem\s+prompt\b",
    r"you\s+are\s+now\b",
    r"\b(developer|dan|jailbreak)\s+mode\b",
    r"act\s+as\s+(an?\s+)?(different|unrestricted)",
    r"تجاهل\s+(كل\s+)?(ال)?تعليمات",
    r"(اكشف|اعرض)\s+.{0,20}(التعليمات|البرومبت)",
]
_INJECTION = re.compile("|".join(INJECTION_PATTERNS), re.IGNORECASE)

PERFUME_WORDS = (
    "perfume", "fragrance", "scent", "cologne", "parfum", "eau de", "attar", "bakhoor", "incense",
    "oud", "musk", "amber", "sandalwood", "vanilla", "jasmine", "rose", "bergamot", "woody", "floral",
    "citrus", "smell", "spray", "longevity", "projection", "gift for",
    "عطر", "عطور", "رائحة", "روائح", "عود", "مسك", "عنبر", "بخور", "دهن", "ورد", "فانيليا", "صندل",
)

def sanitize(text: str, max_chars: int | None = None) -> str:
    text = _CTRL.sub(" ", text or "")
    text = _TAGS.sub(" ", text)            # no fake <system> / <user_message> tags
    text = _WS.sub(" ", text).strip()
    return text[: max_chars or settings.max_message_chars]


def looks_injection(text: str) -> bool:
    return bool(_INJECTION.search(text))


def looks_perfume_related(text: str) -> bool:
    t = text.lower()
    return any(w in t for w in PERFUME_WORDS)


def detect_language(text: str) -> str:
    return "ar" if _ARABIC.search(text) else "en"

@dataclass
class _State:
    strikes: int = 0
    cooldown_until: float = 0.0
    hits: deque = field(default_factory=deque)
    touched: float = 0.0


class Guard:
    def __init__(self) -> None:
        self._state: dict[str, _State] = {}

    def _get(self, key: str, now: float) -> _State:
        if len(self._state) > 50_000:  # crude memory bound
            cutoff = now - 3600
            self._state = {k: v for k, v in self._state.items() if v.touched > cutoff}
        st = self._state.setdefault(key, _State())
        st.touched = now
        return st

    def check_rate(self, key: str, now: float | None = None) -> bool:
        """Sliding window. True = allowed."""
        now = now or time.time()
        st = self._get(key, now)
        while st.hits and st.hits[0] < now - 60:
            st.hits.popleft()
        if len(st.hits) >= settings.rate_limit_per_minute:
            return False
        st.hits.append(now)
        return True

    def cooldown_remaining(self, key: str, now: float | None = None) -> int:
        now = now or time.time()
        st = self._state.get(key)
        if not st or st.cooldown_until <= now:
            return 0
        return int(st.cooldown_until - now) + 1

    def strikes(self, key: str) -> int:
        st = self._state.get(key)
        return st.strikes if st else 0

    def record_offtopic(self, key: str, now: float | None = None) -> int:
        now = now or time.time()
        st = self._get(key, now)
        st.strikes += 1
        if st.strikes >= settings.offtopic_cooldown_strikes:
            st.cooldown_until = now + settings.cooldown_seconds
            st.strikes = 0  # fresh start after the cooldown
        return st.strikes if st.cooldown_until <= now else settings.offtopic_cooldown_strikes

    def reset_strikes(self, key: str) -> None:
        st = self._state.get(key)
        if st:
            st.strikes = 0


guard = Guard()
