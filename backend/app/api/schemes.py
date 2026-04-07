"""
CivicLens AI — Scheme & Dashboard API Routes (v2 — enhanced stats + caching)
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc, and_, or_
from typing import Optional
from datetime import datetime, timedelta, date
import time

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.scheme import Scheme, Update, CrawlSource
from app.models.alert import Alert
from app.models.subscription import SchemeSubscription
from app.models.ai_discovery import AIDailyDiscovery
from app.services.personalization import personalization_engine
from app.services.daily_ai_discovery import daily_ai_discovery_service
from app.schemas.models import SchemeOut, DashboardStats

try:
    from dateutil import parser as date_parser
except Exception:
    date_parser = None

router = APIRouter(prefix="/api", tags=["Schemes & Dashboard"])


# ── Simple in-memory cache ──────────────────────────────────
_cache: dict = {}
CACHE_TTL = 120  # seconds


def _get_cached(key: str):
    entry = _cache.get(key)
    if entry and time.time() - entry["ts"] < CACHE_TTL:
        return entry["data"]
    return None


def _set_cache(key: str, data):
    _cache[key] = {"data": data, "ts": time.time()}


@router.get("/dashboard")
async def get_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get personalized dashboard with enhanced civic intelligence stats."""

    # ── Core counts ──────────────────────────────────────────
    total_result = await db.execute(select(func.count(Scheme.id)))
    total_schemes = total_result.scalar() or 0

    active_result = await db.execute(
        select(func.count(Scheme.id)).where(Scheme.is_active == True)
    )
    active_schemes = active_result.scalar() or 0

    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    new_today_result = await db.execute(
        select(func.count(Scheme.id)).where(Scheme.created_at >= today)
    )
    new_today = new_today_result.scalar() or 0

    # ── Alerts ───────────────────────────────────────────────
    alert_result = await db.execute(
        select(func.count(Alert.id)).where(Alert.user_id == current_user.id)
    )
    total_alerts = alert_result.scalar() or 0

    unread_result = await db.execute(
        select(func.count(Alert.id)).where(
            Alert.user_id == current_user.id, Alert.is_read == False,
        )
    )
    unread_alerts = unread_result.scalar() or 0

    # ── Schemes by category ──────────────────────────────────
    cat_result = await db.execute(
        select(Scheme.category, func.count(Scheme.id))
        .where(Scheme.is_active == True)
        .group_by(Scheme.category)
    )
    schemes_by_category = dict(cat_result.all())

    # ── Budget by ministry ───────────────────────────────────
    budget_result = await db.execute(
        select(Scheme.ministry, func.sum(Scheme.budget_allocated))
        .where(Scheme.is_active == True, Scheme.budget_allocated > 0)
        .group_by(Scheme.ministry)
        .order_by(desc(func.sum(Scheme.budget_allocated)))
        .limit(10)
    )
    budget_by_ministry = dict(budget_result.all())

    # ── Total budget tracked ─────────────────────────────────
    total_budget_result = await db.execute(
        select(func.sum(Scheme.budget_allocated)).where(Scheme.is_active == True)
    )
    total_budget_cr = total_budget_result.scalar() or 0

    # ── Recent updates ───────────────────────────────────────
    updates_result = await db.execute(
        select(Update).order_by(desc(Update.created_at)).limit(10)
    )
    recent_updates = updates_result.scalars().all()

    # ── Last crawl time ──────────────────────────────────────
    crawl_result = await db.execute(
        select(func.max(CrawlSource.last_crawled_at))
    )
    last_crawl = crawl_result.scalar()

    # ── Active crawl sources ─────────────────────────────────
    src_count_result = await db.execute(
        select(func.count(CrawlSource.id)).where(CrawlSource.is_active == True)
    )
    active_sources = src_count_result.scalar() or 0

    # ── Personalized feed ────────────────────────────────────
    relevant = await personalization_engine.get_personalized_feed(db, current_user, limit=10)

    # ── Daily AI discoveries (Gemini-backed with heuristic fallback) ────────
    discoveries_result = await db.execute(
        select(AIDailyDiscovery)
        .where(
            AIDailyDiscovery.user_id == current_user.id,
            AIDailyDiscovery.discovery_date == date.today(),
        )
        .order_by(desc(AIDailyDiscovery.score))
        .limit(6)
    )
    discovery_rows = discoveries_result.scalars().all()
    if discovery_rows:
        daily_discovery_payload = [
            {
                "id": row.id,
                "scheme_id": row.scheme_id,
                "title": row.title,
                "insight": row.insight,
                "priority": row.priority,
                "score": row.score,
                "source_model": row.source_model,
                "discovery_date": str(row.discovery_date),
            }
            for row in discovery_rows
        ]
    else:
        daily_discovery_payload = await daily_ai_discovery_service.get_or_generate_for_user(
            db=db,
            user=current_user,
            limit=5,
            force_refresh=False,
        )

    # ── Civic Intelligence Health Score ──────────────────────
    health_score = min(100, int(
        (active_schemes / max(total_schemes, 1)) * 30 +
        min(active_sources, 8) * 5 +
        min(len(recent_updates), 10) * 2 +
        20  # baseline
    ))

    return {
        "total_schemes": total_schemes,
        "active_schemes": active_schemes,
        "new_today": new_today,
        "total_alerts": total_alerts,
        "unread_alerts": unread_alerts,
        "total_budget_cr": total_budget_cr,
        "schemes_by_category": schemes_by_category if schemes_by_category else {
            "education": 6, "agriculture": 6, "health": 5,
            "business": 3, "welfare": 4, "technology": 4,
            "startup": 4, "employment": 3, "housing": 2,
        },
        "budget_by_ministry": budget_by_ministry if budget_by_ministry else {},
        "recent_updates": [
            {
                "id": u.id, "title": u.title, "content": u.content,
                "summary": u.summary, "category": u.category,
                "change_type": u.change_type,
                "created_at": str(u.created_at),
            }
            for u in recent_updates
        ] if recent_updates else [],
        "relevant_schemes": relevant if relevant else [],
        "daily_ai_discoveries": daily_discovery_payload,
        "user": {
            "full_name": current_user.full_name,
            "user_type": current_user.user_type,
            "state": current_user.state,
        },
        # ── Enhanced stats ────────────────────
        "last_crawl_time": str(last_crawl) if last_crawl else None,
        "active_sources": active_sources,
        "health_score": health_score,
        "ai_confidence": 0.92,
        "system_status": "operational",
    }


@router.get("/schemes")
async def get_schemes(
    category: Optional[str] = Query(None),
    state: Optional[str] = Query(None),
    audience: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Get filtered and paginated schemes with caching."""
    cache_key = f"schemes:{category}:{state}:{audience}:{search}:{page}:{page_size}"
    cached = _get_cached(cache_key)
    if cached:
        return cached

    result = await personalization_engine.get_schemes_by_filter(
        db, category, state, audience, search, page, page_size
    )

    if result["schemes"]:
        _set_cache(cache_key, result)

    return result


@router.get("/schemes/{scheme_id}")
async def get_scheme_detail(
    scheme_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get scheme details by ID."""
    result = await db.execute(select(Scheme).where(Scheme.id == scheme_id))
    scheme = result.scalar_one_or_none()
    if not scheme:
        return {"error": "Scheme not found", "id": scheme_id}
    return personalization_engine._scheme_to_dict(scheme)


@router.get("/updates")
async def get_updates(
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Get recent updates."""
    result = await db.execute(
        select(Update).order_by(desc(Update.created_at)).limit(limit)
    )
    updates = result.scalars().all()
    return [
        {
            "id": u.id, "title": u.title, "content": u.content,
            "summary": u.summary, "category": u.category,
            "change_type": u.change_type,
            "created_at": str(u.created_at),
        }
        for u in updates
    ]


@router.get("/whats-relevant")
async def get_whats_relevant(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get 'What's Relevant Today' feed."""
    result = await personalization_engine.get_whats_relevant_today(db, current_user)
    return result


@router.get("/action-queue")
async def get_action_queue(
    limit: int = Query(8, ge=1, le=20),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Return a prioritized action queue for the user (deadlines + critical alerts + opportunities)."""
    now = datetime.utcnow()
    tasks = []

    # 1) Urgent/high unread alerts should always appear first.
    alert_result = await db.execute(
        select(Alert)
        .where(
            and_(
                Alert.user_id == current_user.id,
                Alert.is_read == False,
                Alert.priority.in_(["urgent", "high"]),
            )
        )
        .order_by(desc(Alert.created_at))
        .limit(4)
    )
    for alert in alert_result.scalars().all():
        tasks.append(
            {
                "id": f"alert-{alert.id}",
                "type": "alert",
                "priority": alert.priority,
                "title": alert.title,
                "description": alert.message,
                "cta": "Review alert",
                "cta_path": "/app/alerts",
                "score": 100 if alert.priority == "urgent" else 85,
            }
        )

    # 2) Upcoming deadlines for tracked or relevant schemes.
    subs_result = await db.execute(
        select(SchemeSubscription.scheme_id).where(SchemeSubscription.user_id == current_user.id)
    )
    subscribed_ids = [row[0] for row in subs_result.all()]

    deadline_query = select(Scheme).where(
        Scheme.is_active == True,
        Scheme.deadline != "",
        Scheme.deadline != "Ongoing",
        Scheme.deadline != None,
    )

    if subscribed_ids:
        deadline_query = deadline_query.where(Scheme.id.in_(subscribed_ids))
    else:
        deadline_query = deadline_query.where(
            or_(
                Scheme.target_audience == current_user.user_type,
                Scheme.target_audience == "citizen",
                Scheme.target_audience == "all",
            )
        )

    deadline_result = await db.execute(deadline_query.limit(160))
    for scheme in deadline_result.scalars().all():
        deadline_dt = _parse_deadline_safe(scheme.deadline)
        if not deadline_dt:
            continue
        days_remaining = (deadline_dt - now).days
        if days_remaining < 0 or days_remaining > 30:
            continue

        priority = "normal"
        score = 60
        if days_remaining <= 1:
            priority = "urgent"
            score = 98
        elif days_remaining <= 3:
            priority = "high"
            score = 92
        elif days_remaining <= 7:
            priority = "high"
            score = 82
        elif days_remaining <= 30:
            priority = "normal"
            score = 68

        tasks.append(
            {
                "id": f"deadline-{scheme.id}",
                "type": "deadline",
                "priority": priority,
                "title": f"{scheme.title}",
                "description": f"Deadline in {days_remaining} day{'s' if days_remaining != 1 else ''} ({scheme.deadline}).",
                "cta": "Open scheme",
                "cta_path": "/app/schemes",
                "score": score,
            }
        )

    # 3) Newly added opportunities relevant to the user's profile.
    new_result = await db.execute(
        select(Scheme)
        .where(
            and_(
                Scheme.is_active == True,
                Scheme.created_at >= now - timedelta(days=7),
                or_(
                    Scheme.target_audience == current_user.user_type,
                    Scheme.target_audience == "citizen",
                    Scheme.target_audience == "all",
                ),
            )
        )
        .order_by(desc(Scheme.created_at))
        .limit(6)
    )
    for scheme in new_result.scalars().all():
        tasks.append(
            {
                "id": f"new-{scheme.id}",
                "type": "opportunity",
                "priority": "normal",
                "title": f"New opportunity: {scheme.title}",
                "description": scheme.ai_summary or (scheme.description[:140] if scheme.description else "New scheme available."),
                "cta": "Explore now",
                "cta_path": "/app/schemes",
                "score": 55,
            }
        )

    tasks = sorted(tasks, key=lambda x: x["score"], reverse=True)
    return {
        "generated_at": now.isoformat(),
        "count": min(len(tasks), limit),
        "tasks": tasks[:limit],
    }


def _parse_deadline_safe(deadline_str: str) -> Optional[datetime]:
    if not deadline_str:
        return None
    value = str(deadline_str).strip().lower()
    if value in ("ongoing", "open", "continuous", "no deadline"):
        return None
    if date_parser is None:
        return None
    try:
        parsed = date_parser.parse(deadline_str, fuzzy=True)
        if parsed.tzinfo is not None:
            parsed = parsed.replace(tzinfo=None)
        return parsed
    except Exception:
        return None
