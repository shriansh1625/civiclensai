"""
CivicLens AI — Daily AI Discovery Service
Generates daily personalized scheme opportunities using Gemini (with fallback).
"""

import json
import logging
import importlib
import re
from datetime import datetime, timedelta, date
from typing import Optional, List, Dict

from sqlalchemy import select, and_, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.user import User
from app.models.scheme import Scheme
from app.models.subscription import SchemeSubscription, Notification
from app.models.ai_discovery import AIDailyDiscovery

try:
    genai = importlib.import_module("google.generativeai")
except Exception:
    genai = None

logger = logging.getLogger("civiclens.daily_ai_discovery")


class DailyAIDiscoveryService:
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY or settings.AIT_API_KEY
        self.model_name = "gemini-1.5-flash"

    async def get_or_generate_for_user(
        self,
        db: AsyncSession,
        user: User,
        limit: int = 5,
        force_refresh: bool = False,
    ) -> List[dict]:
        today = date.today()

        if not force_refresh:
            existing = await db.execute(
                select(AIDailyDiscovery)
                .where(
                    and_(
                        AIDailyDiscovery.user_id == user.id,
                        AIDailyDiscovery.discovery_date == today,
                    )
                )
                .order_by(AIDailyDiscovery.score.desc())
                .limit(limit)
            )
            rows = existing.scalars().all()
            if rows:
                return [self._row_to_dict(r) for r in rows]

        return await self.generate_for_user(db, user, limit=limit)

    async def generate_for_user(
        self,
        db: AsyncSession,
        user: User,
        limit: int = 5,
    ) -> List[dict]:
        candidates = await self._fetch_candidate_schemes(db, user, max(limit * 6, 20))
        if not candidates:
            return []

        ai_ranked = self._rank_with_gemini(user, candidates, limit=limit)
        if not ai_ranked:
            ai_ranked = self._rank_with_heuristics(user, candidates, limit=limit)

        today = date.today()
        await db.execute(
            delete(AIDailyDiscovery).where(
                and_(
                    AIDailyDiscovery.user_id == user.id,
                    AIDailyDiscovery.discovery_date == today,
                )
            )
        )

        source_model = "gemini" if self._gemini_available() else "heuristic"
        for item in ai_ranked:
            row = AIDailyDiscovery(
                user_id=user.id,
                scheme_id=item.get("scheme_id"),
                title=item.get("title", "Opportunity"),
                insight=item.get("insight", ""),
                priority=item.get("priority", "normal"),
                score=max(0, min(100, int(item.get("score", 60)))),
                discovery_date=today,
                source_model=source_model,
            )
            db.add(row)

        # Create one lightweight notification so users notice fresh AI picks.
        db.add(
            Notification(
                user_id=user.id,
                title="Daily AI opportunities are ready",
                message=f"{len(ai_ranked)} personalized upcoming schemes were analyzed for you today.",
                notification_type="daily_ai_discovery",
            )
        )

        await db.flush()
        return ai_ranked

    async def generate_for_all_users(self, db: AsyncSession, limit: int = 4) -> Dict[str, int]:
        users_result = await db.execute(
            select(User).where(User.is_active == True)
        )
        users = users_result.scalars().all()

        generated_users = 0
        total_items = 0

        for user in users:
            try:
                items = await self.generate_for_user(db, user, limit=limit)
                if items:
                    generated_users += 1
                    total_items += len(items)
            except Exception as exc:
                logger.warning("Daily discovery failed for user %s: %s", user.id, exc)

        return {
            "users_processed": len(users),
            "users_with_discoveries": generated_users,
            "discoveries_created": total_items,
        }

    async def _fetch_candidate_schemes(self, db: AsyncSession, user: User, limit: int) -> List[dict]:
        now = datetime.utcnow()
        result = await db.execute(
            select(Scheme).where(Scheme.is_active == True).limit(260)
        )
        schemes = result.scalars().all()

        subs_result = await db.execute(
            select(SchemeSubscription.scheme_id).where(SchemeSubscription.user_id == user.id)
        )
        tracked_ids = {row[0] for row in subs_result.all()}

        scored = []
        for scheme in schemes:
            if scheme.id in tracked_ids:
                continue

            score = 0
            audience = (scheme.target_audience or "").lower()
            user_type = (user.user_type or "citizen").lower()

            if audience == user_type:
                score += 30
            elif audience in ("citizen", "all"):
                score += 18

            state = (scheme.state or "All India").lower()
            user_state = (user.state or "All India").lower()
            if state == "all india" or user_state in state:
                score += 20

            if scheme.created_at and (now - scheme.created_at) <= timedelta(days=14):
                score += 22

            days_remaining = self._days_to_deadline(scheme.deadline)
            if days_remaining is not None:
                if days_remaining <= 3:
                    score += 30
                elif days_remaining <= 7:
                    score += 24
                elif days_remaining <= 30:
                    score += 16
                elif days_remaining <= 45:
                    score += 8

            if scheme.budget_allocated and scheme.budget_allocated > 0:
                score += 5

            if score <= 0:
                continue

            scored.append(
                {
                    "scheme_id": scheme.id,
                    "title": scheme.title,
                    "category": scheme.category,
                    "state": scheme.state,
                    "deadline": scheme.deadline,
                    "benefits": (scheme.benefits or "")[:300],
                    "eligibility": (scheme.eligibility or "")[:240],
                    "score": score,
                }
            )

        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:limit]

    def _rank_with_gemini(self, user: User, candidates: List[dict], limit: int) -> List[dict]:
        if not self._gemini_available():
            return []

        try:
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel(self.model_name)
            prompt = (
                "You are a GovTech assistant. Select the top personalized schemes for the user and return strict JSON only.\n"
                "Output format: {\"items\":[{\"scheme_id\":int,\"title\":str,\"insight\":str,\"priority\":\"normal|high|urgent\",\"score\":int}]}\n"
                "Rules: keep insight under 160 chars; score 0-100; prioritize upcoming deadlines and user-fit.\n"
                f"User profile: user_type={user.user_type}, state={user.state}.\n"
                f"Candidates: {json.dumps(candidates[:30], ensure_ascii=True)}\n"
                f"Return top {limit} items."
            )
            response = model.generate_content(prompt)
            payload = self._extract_json_object(response.text if response else "")
            items = payload.get("items", []) if isinstance(payload, dict) else []

            normalized = []
            lookup = {c["scheme_id"]: c for c in candidates}
            for item in items:
                scheme_id = int(item.get("scheme_id", 0))
                if scheme_id not in lookup:
                    continue
                base = lookup[scheme_id]
                normalized.append(
                    {
                        "scheme_id": scheme_id,
                        "title": item.get("title") or base["title"],
                        "insight": (item.get("insight") or "").strip()[:180],
                        "priority": item.get("priority") if item.get("priority") in ("normal", "high", "urgent") else self._priority_from_score(base["score"]),
                        "score": int(item.get("score", base["score"])),
                    }
                )

            normalized.sort(key=lambda x: x["score"], reverse=True)
            return normalized[:limit]
        except Exception as exc:
            logger.warning("Gemini ranking failed, fallback enabled: %s", exc)
            return []

    def _rank_with_heuristics(self, user: User, candidates: List[dict], limit: int) -> List[dict]:
        output = []
        for candidate in candidates[:limit]:
            days_remaining = self._days_to_deadline(candidate.get("deadline", ""))
            if days_remaining is None:
                time_hint = "No fixed deadline; can apply on rolling basis"
            else:
                time_hint = f"Deadline in {days_remaining} day{'s' if days_remaining != 1 else ''}"

            insight = f"{time_hint}. Strong match for {user.user_type} applicants in {user.state}."
            output.append(
                {
                    "scheme_id": candidate["scheme_id"],
                    "title": candidate["title"],
                    "insight": insight[:180],
                    "priority": self._priority_from_score(candidate["score"]),
                    "score": candidate["score"],
                }
            )
        return output

    def _gemini_available(self) -> bool:
        return bool(self.api_key and genai is not None)

    def _extract_json_object(self, raw: str) -> dict:
        if not raw:
            return {}

        text = raw.strip()
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()

        try:
            return json.loads(text)
        except Exception:
            pass

        match = re.search(r"\{[\s\S]*\}", text)
        if match:
            try:
                return json.loads(match.group(0))
            except Exception:
                return {}
        return {}

    def _days_to_deadline(self, deadline: Optional[str]) -> Optional[int]:
        if not deadline:
            return None

        value = str(deadline).strip().lower()
        if value in ("ongoing", "open", "continuous", "no deadline"):
            return None

        try:
            from dateutil import parser as date_parser
            parsed = date_parser.parse(deadline, fuzzy=True)
            if parsed.tzinfo is not None:
                parsed = parsed.replace(tzinfo=None)
            days = (parsed - datetime.utcnow()).days
            return days if days >= 0 else None
        except Exception:
            return None

    def _priority_from_score(self, score: int) -> str:
        if score >= 80:
            return "urgent"
        if score >= 60:
            return "high"
        return "normal"

    def _row_to_dict(self, row: AIDailyDiscovery) -> dict:
        return {
            "id": row.id,
            "scheme_id": row.scheme_id,
            "title": row.title,
            "insight": row.insight,
            "priority": row.priority,
            "score": row.score,
            "discovery_date": str(row.discovery_date),
            "source_model": row.source_model,
            "created_at": str(row.created_at),
        }


daily_ai_discovery_service = DailyAIDiscoveryService()
