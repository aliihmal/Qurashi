from __future__ import annotations

from app.schemas import Preferences
from app.templates import CLARIFY

MIN_CATEGORIES = 2
ASK_ORDER = ["occasions", "families", "budget_max", "notes"]
MAX_QUESTIONS = 2


def categories_present(p: Preferences) -> list[str]:
    cats = []
    if p.families:
        cats.append("families")
    if p.notes:
        cats.append("notes")
    if p.occasions or p.seasons:
        cats.append("occasions")
    if p.budget_max is not None:
        cats.append("budget_max")
    if p.intensity:
        cats.append("intensity")
    return cats


def is_sufficient(p: Preferences) -> bool:
    return len(categories_present(p)) >= MIN_CATEGORIES


def clarification_for(p: Preferences, lang: str) -> tuple[list[str], list[str]]:
    """Return (questions, quick_replies): only what is missing, at most MAX_QUESTIONS."""
    have = set(categories_present(p))
    questions: list[str] = []
    replies: list[str] = []
    for key in ASK_ORDER:
        if key in have:
            continue
        q, chips = CLARIFY[key][lang if lang in ("en", "ar") else "en"]
        questions.append(q)
        replies.extend(chips)
        if len(questions) >= MAX_QUESTIONS:
            break
    return questions, replies
