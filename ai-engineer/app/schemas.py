from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

INTENSITIES = ("light", "moderate", "strong")
GENDERS = ("men", "women", "unisex")


def _norm(xs) -> list[str]:
    return list(dict.fromkeys(str(x).strip().lower() for x in (xs or []) if x and str(x).strip()))


class Preferences(BaseModel):
    families: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    disliked_notes: list[str] = Field(default_factory=list)
    occasions: list[str] = Field(default_factory=list)
    seasons: list[str] = Field(default_factory=list)
    budget_max: float | None = None
    intensity: Literal["light", "moderate", "strong"] | None = None
    gender: Literal["men", "women", "unisex"] | None = None

    @field_validator("families", "notes", "disliked_notes", "occasions", "seasons", mode="before")
    @classmethod
    def _lists(cls, v):
        return _norm(v if isinstance(v, list) else [v] if v else [])

    @field_validator("budget_max", mode="before")
    @classmethod
    def _budget(cls, v):
        try:
            v = float(v)
        except (TypeError, ValueError):
            return None
        return v if v > 0 else None

    @field_validator("intensity", mode="before")
    @classmethod
    def _intensity(cls, v):
        return v if v in INTENSITIES else None

    @field_validator("gender", mode="before")
    @classmethod
    def _gender(cls, v):
        return v if v in GENDERS else None

    def merged_with(self, new: "Preferences") -> "Preferences":
        """New message wins over stored prefs; dislikes accumulate."""
        d = self.model_dump()
        for k in ("families", "notes", "occasions", "seasons"):
            if getattr(new, k):
                d[k] = getattr(new, k)
        d["disliked_notes"] = _norm(self.disliked_notes + new.disliked_notes)
        for k in ("budget_max", "intensity", "gender"):
            if getattr(new, k) is not None:
                d[k] = getattr(new, k)
        return Preferences(**d)


class Understanding(BaseModel):
    """Structured output of LLM call #1 (Rewriter + Analyzer)."""
    rewritten_query: str
    is_perfume: bool
    intent: Literal["recommend", "compare", "info", "greeting", "other"] = "recommend"
    language: Literal["en", "ar"] = "en"
    preferences: Preferences = Field(default_factory=Preferences)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    session_id: str | None = Field(default=None, max_length=64)
    user_id: str | None = Field(default=None, max_length=64)  # website customer id; derive from JWT in prod


class ProductCard(BaseModel):
    id: int
    sku: str
    name: str
    brand: str
    family: str
    notes: list[str]
    price: float
    currency: str
    image_url: str | None = None
    url: str | None = None
    score: float
    why: str


class ChatResponse(BaseModel):
    type: Literal["recommendations", "clarification", "off_topic", "cooldown", "no_results", "error"]
    session_id: str
    message: str
    products: list[ProductCard] = Field(default_factory=list)
    clarification_questions: list[str] = Field(default_factory=list)
    quick_replies: list[str] = Field(default_factory=list)
    recommendation_id: str | None = None
    retry_after: int | None = None


class InteractionRequest(BaseModel):
    user_id: str = Field(max_length=64)
    product_id: int
    type: Literal["click", "like", "dislike", "add_to_cart", "purchase"]
    recommendation_id: str | None = None
