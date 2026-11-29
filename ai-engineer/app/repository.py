from __future__ import annotations

import uuid
from typing import Protocol

from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import models as m
from app.recommender import ProductData, Scored
from app.schemas import Preferences

LIST_KEYS = {"families": "family", "notes": "note", "disliked_notes": "disliked_note",
             "occasions": "occasion", "seasons": "season"}
SCALAR_KEYS = ("budget_max", "intensity", "gender")


class Repo(Protocol):
    async def get_or_create_user(self, external_ref: str) -> str: ...
    async def get_or_create_conversation(self, user_id: str, session_id: str) -> str: ...
    async def load_preferences(self, user_id: str) -> Preferences: ...
    async def save_preferences(self, user_id: str, prefs: Preferences) -> None: ...
    async def recent_messages(self, conversation_id: str, n: int = 6) -> list[dict]: ...
    async def disliked_product_ids(self, user_id: str) -> set[int]: ...
    async def candidates(self, prefs: Preferences, exclude_ids: set[int]) -> list[ProductData]: ...
    async def add_messages(self, conversation_id: str, msgs: list[tuple[str, str, dict | None]]) -> None: ...
    async def save_recommendation(self, conversation_id: str, user_id: str, prefs: Preferences,
                                  scored: list[Scored]) -> str: ...


def to_product_data(p: m.Product) -> ProductData:
    return ProductData(id=p.id, sku=p.sku, name=p.name, brand=p.brand, family=p.family,
                       notes=list(p.notes or []), occasions=list(p.occasions or []), seasons=list(p.seasons or []),
                       price=float(p.price), currency=p.currency, intensity=p.intensity, gender=p.gender,
                       image_url=p.image_url, url=p.url)


class SqlRepo:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_or_create_user(self, external_ref: str) -> str:
        u = (await self.db.execute(select(m.User).where(m.User.external_ref == external_ref))).scalar_one_or_none()
        if u is None:
            u = m.User(external_ref=external_ref)
            self.db.add(u)
            await self.db.flush()
        else:
            u.last_seen_at = func.now()
        return str(u.id)

    async def get_or_create_conversation(self, user_id: str, session_id: str) -> str:
        c = (await self.db.execute(select(m.Conversation).where(m.Conversation.session_id == session_id))).scalar_one_or_none()
        if c is None:
            c = m.Conversation(user_id=uuid.UUID(user_id), session_id=session_id)
            self.db.add(c)
            await self.db.flush()
        return str(c.id)

    async def load_preferences(self, user_id: str) -> Preferences:
        rows = (await self.db.execute(select(m.UserPreference).where(m.UserPreference.user_id == uuid.UUID(user_id)))).scalars().all()
        d: dict = {k: [] for k in LIST_KEYS}
        inv = {v: k for k, v in LIST_KEYS.items()}
        for r in rows:
            if r.key in inv:
                d[inv[r.key]].append(r.value)
            elif r.key in SCALAR_KEYS:
                d[r.key] = r.value
        return Preferences(**d)

    async def save_preferences(self, user_id: str, prefs: Preferences) -> None:
        uid = uuid.UUID(user_id)
        data = prefs.model_dump()
        for field, key in LIST_KEYS.items():
            vals = data[field]
            if not vals:
                continue
            if field != "disliked_notes":  # dislikes accumulate; others are replaced
                await self.db.execute(delete(m.UserPreference).where(m.UserPreference.user_id == uid, m.UserPreference.key == key))
            existing = set((await self.db.execute(select(m.UserPreference.value).where(
                m.UserPreference.user_id == uid, m.UserPreference.key == key))).scalars())
            for v in vals:
                if v not in existing:
                    self.db.add(m.UserPreference(user_id=uid, key=key, value=v[:64]))
        for key in SCALAR_KEYS:
            if data[key] is None:
                continue
            await self.db.execute(delete(m.UserPreference).where(m.UserPreference.user_id == uid, m.UserPreference.key == key))
            self.db.add(m.UserPreference(user_id=uid, key=key, value=str(data[key])))

    async def recent_messages(self, conversation_id: str, n: int = 6) -> list[dict]:
        rows = (await self.db.execute(select(m.Message).where(m.Message.conversation_id == uuid.UUID(conversation_id))
                                      .order_by(m.Message.id.desc()).limit(n))).scalars().all()
        return [{"role": r.role, "content": r.content} for r in reversed(rows)]

    async def disliked_product_ids(self, user_id: str) -> set[int]:
        rows = await self.db.execute(select(m.Interaction.product_id).where(
            m.Interaction.user_id == uuid.UUID(user_id), m.Interaction.type == "dislike"))
        return set(rows.scalars())

    async def candidates(self, prefs: Preferences, exclude_ids: set[int]) -> list[ProductData]:
  
        base = select(m.Product).where(m.Product.in_stock.is_(True))
        if prefs.budget_max is not None:
            base = base.where(m.Product.price <= prefs.budget_max * (1 + settings.budget_tolerance))
        if prefs.gender:
            base = base.where(m.Product.gender.in_([prefs.gender, "unisex"]))
        if exclude_ids:
            base = base.where(m.Product.id.notin_(exclude_ids))

        soft = []
        if prefs.families:
            soft.append(func.lower(m.Product.family).in_(prefs.families))
        if prefs.notes:
            soft.append(m.Product.notes.overlap(prefs.notes))
        if prefs.occasions:
            soft.append(m.Product.occasions.overlap(prefs.occasions))
        if prefs.seasons:
            soft.append(m.Product.seasons.overlap(prefs.seasons))

        for q in ([base.where(or_(*soft))] if soft else []) + [base]:
            rows = (await self.db.execute(q.limit(settings.top_k_candidates))).scalars().all()
            if rows:
                return [to_product_data(r) for r in rows]
        return []

    async def add_messages(self, conversation_id: str, msgs: list[tuple[str, str, dict | None]]) -> None:
        cid = uuid.UUID(conversation_id)
        for role, content, parsed in msgs:
            self.db.add(m.Message(conversation_id=cid, role=role, content=content[:4000], parsed_json=parsed))

    async def save_recommendation(self, conversation_id: str, user_id: str, prefs: Preferences,
                                  scored: list[Scored]) -> str:
        rec = m.Recommendation(conversation_id=uuid.UUID(conversation_id), user_id=uuid.UUID(user_id),
                               query_json=prefs.model_dump())
        self.db.add(rec)
        await self.db.flush()
        for i, s in enumerate(scored, 1):
            self.db.add(m.RecommendationItem(recommendation_id=rec.id, product_id=s.product.id, rank=i,
                                             score=s.score, score_breakdown=s.breakdown, reason_data=s.matched))
        return str(rec.id)

    async def record_interaction(self, external_ref: str, product_id: int, type_: str, rec_id: str | None) -> None:
        uid = uuid.UUID(await self.get_or_create_user(external_ref))
        self.db.add(m.Interaction(user_id=uid, product_id=product_id, type=type_,
                                  recommendation_id=uuid.UUID(rec_id) if rec_id else None))
