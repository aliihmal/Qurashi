from __future__ import annotations

import re

_DIGITS = re.compile(r"[0-9٠-٩]")
_URL = re.compile(r"https?://|www\.", re.IGNORECASE)
MAX_WHY = 280


def validate_explanations(raw: object, allowed_ids: set[int]) -> dict[int, str]:
    """Return {product_id: why} for the items that pass. Bad items are dropped (caller falls back)."""
    if not isinstance(raw, dict):
        return {}
    items = raw.get("items")
    if not isinstance(items, list):
        return {}
    out: dict[int, str] = {}
    for it in items:
        if not isinstance(it, dict):
            continue
        pid, why = it.get("id"), it.get("why")
        if not isinstance(pid, int) or pid not in allowed_ids or pid in out:
            continue
        if not isinstance(why, str):
            continue
        why = why.strip()
        if not why or len(why) > MAX_WHY or _DIGITS.search(why) or _URL.search(why):
            continue
        out[pid] = why
    return out


def validate_intro(raw: object) -> str | None:
    if not isinstance(raw, dict):
        return None
    intro = raw.get("intro")
    if not isinstance(intro, str):
        return None
    intro = intro.strip()
    if not intro or len(intro) > MAX_WHY or _DIGITS.search(intro) or _URL.search(intro):
        return None
    return intro
