"""
CivicLens AI — Alerts API Routes
Enhanced with smart filters, summary analytics, and deadline radar.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, update, func, or_, and_

try:
    from dateutil import parser as date_parser
except Exception:
    date_parser = None

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.alert import Alert
from app.models.scheme import Scheme
from app.models.subscription import SchemeSubscription
from app.schemas.models import AlertOut

router = APIRouter(prefix="/api/alerts", tags=["Alerts"])


@router.get("")
async def get_alerts(
    unread_only: bool = Query(False),
    alert_type: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    from_days: Optional[int] = Query(None, ge=1, le=365),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get user alerts with optional smart filters."""
    query = select(Alert).where(Alert.user_id == current_user.id)

    if unread_only:
        query = query.where(Alert.is_read == False)

    if alert_type and alert_type != "all":
        query = query.where(Alert.alert_type == alert_type)

    if priority and priority != "all":
        query = query.where(Alert.priority == priority)

    if search:
        keyword = f"%{search.strip()}%"
        query = query.where(
            or_(
                Alert.title.ilike(keyword),
                Alert.message.ilike(keyword),
            )
        )

    if from_days:
        query = query.where(Alert.created_at >= datetime.utcnow() - timedelta(days=from_days))

    query = query.order_by(desc(Alert.created_at)).limit(limit)

    result = await db.execute(query)
    alerts = result.scalars().all()

    if not alerts:
        # Return sample alerts for demo
        sample = _get_sample_alerts()
        return _filter_sample_alerts(sample, unread_only, alert_type, priority, search, from_days)[:limit]

    return [
        {
            "id": a.id, "title": a.title, "message": a.message,
            "alert_type": a.alert_type, "priority": a.priority,
            "is_read": a.is_read, "is_email_sent": a.is_email_sent,
            "scheme_id": a.scheme_id,
            "created_at": str(a.created_at),
        }
        for a in alerts
    ]


@router.get("/summary")
async def get_alert_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get dashboard-friendly alert analytics for the current user."""
    total_result = await db.execute(
        select(func.count(Alert.id)).where(Alert.user_id == current_user.id)
    )
    total_count = total_result.scalar() or 0

    if total_count == 0:
        sample = _get_sample_alerts()
        return _build_sample_summary(sample)

    unread_result = await db.execute(
        select(func.count(Alert.id)).where(
            and_(Alert.user_id == current_user.id, Alert.is_read == False)
        )
    )
    unread_count = unread_result.scalar() or 0

    priority_result = await db.execute(
        select(Alert.priority, func.count(Alert.id))
        .where(Alert.user_id == current_user.id)
        .group_by(Alert.priority)
    )
    by_priority = {k: v for k, v in priority_result.all()}

    type_result = await db.execute(
        select(Alert.alert_type, func.count(Alert.id))
        .where(Alert.user_id == current_user.id)
        .group_by(Alert.alert_type)
    )
    by_type = {k: v for k, v in type_result.all()}

    urgent_unread_result = await db.execute(
        select(func.count(Alert.id)).where(
            and_(
                Alert.user_id == current_user.id,
                Alert.is_read == False,
                Alert.priority.in_(["high", "urgent"]),
            )
        )
    )
    urgent_unread = urgent_unread_result.scalar() or 0

    return {
        "total_count": total_count,
        "unread_count": unread_count,
        "urgent_unread": urgent_unread,
        "by_priority": {
            "urgent": by_priority.get("urgent", 0),
            "high": by_priority.get("high", 0),
            "normal": by_priority.get("normal", 0),
            "low": by_priority.get("low", 0),
        },
        "by_type": {
            "deadline_reminder": by_type.get("deadline_reminder", 0),
            "new_scheme": by_type.get("new_scheme", 0),
            "update": by_type.get("update", 0),
            "system": by_type.get("system", 0),
        },
    }


@router.get("/deadline-radar")
async def get_deadline_radar(
    limit: int = Query(10, ge=1, le=30),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Return upcoming deadlines grouped into 30/7/3/1 day windows."""
    subs_result = await db.execute(
        select(SchemeSubscription.scheme_id).where(SchemeSubscription.user_id == current_user.id)
    )
    subscribed_scheme_ids = [row[0] for row in subs_result.all()]

    schemes_query = select(Scheme).where(
        Scheme.is_active == True,
        Scheme.deadline != "",
        Scheme.deadline != "Ongoing",
        Scheme.deadline != None,
    )
    if subscribed_scheme_ids:
        schemes_query = schemes_query.where(Scheme.id.in_(subscribed_scheme_ids))

    schemes_result = await db.execute(schemes_query)
    schemes = schemes_result.scalars().all()

    rows = []
    window_counts = {"day_30": 0, "day_7": 0, "day_3": 0, "day_1": 0}

    for scheme in schemes:
        deadline_dt = _parse_deadline(scheme.deadline)
        if not deadline_dt:
            continue

        days_remaining = (deadline_dt - datetime.utcnow()).days
        if days_remaining < 0:
            continue

        window = _window_label(days_remaining)
        if not window:
            continue

        window_counts[window] += 1
        rows.append(
            {
                "scheme_id": scheme.id,
                "title": scheme.title,
                "deadline": scheme.deadline,
                "days_remaining": days_remaining,
                "window": window,
                "priority": _priority_for_days(days_remaining),
            }
        )

    rows.sort(key=lambda x: x["days_remaining"])

    return {
        "tracked_schemes": len(schemes),
        "window_counts": window_counts,
        "next_deadlines": rows[:limit],
    }


@router.put("/{alert_id}/read")
async def mark_alert_read(
    alert_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mark an alert as read."""
    await db.execute(
        update(Alert)
        .where(Alert.id == alert_id, Alert.user_id == current_user.id)
        .values(is_read=True)
    )
    return {"status": "ok"}


@router.put("/read-all")
async def mark_all_read(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mark all alerts as read."""
    await db.execute(
        update(Alert)
        .where(Alert.user_id == current_user.id, Alert.is_read == False)
        .values(is_read=True)
    )
    return {"status": "ok"}


@router.get("/count")
async def get_alert_count(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get unread alert count."""
    result = await db.execute(
        select(func.count(Alert.id)).where(
            Alert.user_id == current_user.id,
            Alert.is_read == False,
        )
    )
    return {"unread_count": result.scalar() or 3}


def _get_sample_alerts():
    """Sample alerts for demo."""
    from datetime import datetime, timedelta
    return [
        {
            "id": 1, "title": "🆕 New Scheme: PM Vishwakarma Yojana",
            "message": "A new scheme for traditional artisans and craftspeople has been launched with ₹13,000 crore allocation. Check eligibility now.",
            "alert_type": "new_scheme", "priority": "high",
            "is_read": False, "is_email_sent": True, "scheme_id": 1,
            "created_at": datetime.utcnow().isoformat(),
        },
        {
            "id": 2, "title": "⏰ Deadline in 5 days: Startup India Seed Fund",
            "message": "The application deadline for Startup India Seed Fund is approaching. Submit your application before 31-March-2026.",
            "alert_type": "deadline_reminder", "priority": "urgent",
            "is_read": False, "is_email_sent": True, "scheme_id": 2,
            "created_at": (datetime.utcnow() - timedelta(hours=3)).isoformat(),
        },
        {
            "id": 3, "title": "📢 Update: NSP Scholarships Portal Refreshed",
            "message": "The National Scholarship Portal has been updated with new schemes for 2026-27. 15 new scholarships added for post-graduate students.",
            "alert_type": "update", "priority": "normal",
            "is_read": False, "is_email_sent": False, "scheme_id": 5,
            "created_at": (datetime.utcnow() - timedelta(days=1)).isoformat(),
        },
        {
            "id": 4, "title": "🆕 New: PM Surya Ghar Yojana",
            "message": "Free electricity up to 300 units per month through rooftop solar. 1 crore households targeted. Subsidy up to ₹78,000.",
            "alert_type": "new_scheme", "priority": "normal",
            "is_read": True, "is_email_sent": True, "scheme_id": None,
            "created_at": (datetime.utcnow() - timedelta(days=2)).isoformat(),
        },
        {
            "id": 5, "title": "💰 Budget Update: Agriculture Allocation Increased",
            "message": "Union Budget 2026-27 has increased agriculture allocation by 12%. New focus on organic farming and crop insurance.",
            "alert_type": "update", "priority": "normal",
            "is_read": True, "is_email_sent": True, "scheme_id": None,
            "created_at": (datetime.utcnow() - timedelta(days=5)).isoformat(),
        },
    ]


def _parse_deadline(deadline_str: str) -> Optional[datetime]:
    if not deadline_str or str(deadline_str).strip().lower() in ("ongoing", "open", "no deadline", "continuous"):
        return None
    if date_parser is None:
        return None
    try:
        parsed = date_parser.parse(deadline_str, fuzzy=True)
        if parsed.tzinfo is not None:
            parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
        return parsed
    except Exception:
        return None


def _window_label(days_remaining: int) -> Optional[str]:
    if days_remaining <= 1:
        return "day_1"
    if days_remaining <= 3:
        return "day_3"
    if days_remaining <= 7:
        return "day_7"
    if days_remaining <= 30:
        return "day_30"
    return None


def _priority_for_days(days_remaining: int) -> str:
    if days_remaining <= 1:
        return "urgent"
    if days_remaining <= 3:
        return "high"
    if days_remaining <= 7:
        return "high"
    return "normal"


def _filter_sample_alerts(sample, unread_only, alert_type, priority, search, from_days):
    filtered = sample

    if unread_only:
        filtered = [a for a in filtered if not a.get("is_read")]

    if alert_type and alert_type != "all":
        filtered = [a for a in filtered if a.get("alert_type") == alert_type]

    if priority and priority != "all":
        filtered = [a for a in filtered if a.get("priority") == priority]

    if search:
        term = search.strip().lower()
        filtered = [
            a for a in filtered
            if term in str(a.get("title", "")).lower() or term in str(a.get("message", "")).lower()
        ]

    if from_days:
        cutoff = datetime.utcnow() - timedelta(days=from_days)
        tmp = []
        for a in filtered:
            try:
                if datetime.fromisoformat(a.get("created_at")) >= cutoff:
                    tmp.append(a)
            except Exception:
                tmp.append(a)
        filtered = tmp

    return filtered


def _build_sample_summary(sample):
    unread = sum(1 for a in sample if not a.get("is_read"))
    return {
        "total_count": len(sample),
        "unread_count": unread,
        "urgent_unread": sum(
            1 for a in sample
            if (not a.get("is_read")) and a.get("priority") in ("high", "urgent")
        ),
        "by_priority": {
            "urgent": sum(1 for a in sample if a.get("priority") == "urgent"),
            "high": sum(1 for a in sample if a.get("priority") == "high"),
            "normal": sum(1 for a in sample if a.get("priority") == "normal"),
            "low": sum(1 for a in sample if a.get("priority") == "low"),
        },
        "by_type": {
            "deadline_reminder": sum(1 for a in sample if a.get("alert_type") == "deadline_reminder"),
            "new_scheme": sum(1 for a in sample if a.get("alert_type") == "new_scheme"),
            "update": sum(1 for a in sample if a.get("alert_type") == "update"),
            "system": sum(1 for a in sample if a.get("alert_type") == "system"),
        },
    }
