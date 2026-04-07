"""
CivicLens AI — Scheme Tracking & Push Notification API Routes
Feature 2: Subscribe to schemes, receive notifications, manage push subscriptions.
"""

import logging
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, update, delete, func, and_, or_
from pydantic import BaseModel
from typing import Optional

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.scheme import Scheme
from app.models.subscription import SchemeSubscription, Notification, PushSubscription
from app.services.daily_ai_discovery import daily_ai_discovery_service

logger = logging.getLogger("civiclens.api.tracking")

router = APIRouter(prefix="/api", tags=["Scheme Tracking & Notifications"])


# ── Pydantic Schemas ─────────────────────────────────────────

class PushSubscriptionCreate(BaseModel):
    endpoint: str
    p256dh_key: str
    auth_key: str


class NotificationOut(BaseModel):
    id: int
    title: str
    message: str
    notification_type: str
    read: bool
    scheme_id: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True


# ═══════════════════════════════════════════════════════════════
# SCHEME SUBSCRIPTIONS
# ═══════════════════════════════════════════════════════════════

@router.post("/subscribe/{scheme_id}")
async def subscribe_to_scheme(
    scheme_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Subscribe to a scheme for deadline and update notifications."""
    # Verify scheme exists
    scheme = await db.execute(select(Scheme).where(Scheme.id == scheme_id))
    scheme_obj = scheme.scalar_one_or_none()
    if not scheme_obj:
        raise HTTPException(status_code=404, detail="Scheme not found")

    # Check if already subscribed
    existing = await db.execute(
        select(SchemeSubscription).where(
            and_(
                SchemeSubscription.user_id == current_user.id,
                SchemeSubscription.scheme_id == scheme_id,
            )
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Already tracking this scheme")

    sub = SchemeSubscription(user_id=current_user.id, scheme_id=scheme_id)
    db.add(sub)
    await db.flush()

    # Create a welcome notification
    notif = Notification(
        user_id=current_user.id,
        scheme_id=scheme_id,
        title=f"Now tracking: {scheme_obj.title[:100]}",
        message=f"You'll receive updates and deadline reminders for {scheme_obj.title}.",
        notification_type="system",
    )
    db.add(notif)
    await db.flush()

    logger.info(f"User {current_user.id} subscribed to scheme {scheme_id}")
    return {"status": "subscribed", "scheme_id": scheme_id, "scheme_title": scheme_obj.title}


@router.delete("/subscribe/{scheme_id}")
async def unsubscribe_from_scheme(
    scheme_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Unsubscribe from a scheme."""
    result = await db.execute(
        delete(SchemeSubscription).where(
            and_(
                SchemeSubscription.user_id == current_user.id,
                SchemeSubscription.scheme_id == scheme_id,
            )
        )
    )
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Subscription not found")

    logger.info(f"User {current_user.id} unsubscribed from scheme {scheme_id}")
    return {"status": "unsubscribed", "scheme_id": scheme_id}


@router.get("/subscriptions")
async def get_subscriptions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get all schemes the user is tracking."""
    result = await db.execute(
        select(SchemeSubscription)
        .where(SchemeSubscription.user_id == current_user.id)
        .order_by(desc(SchemeSubscription.created_at))
    )
    subs = result.scalars().all()

    # Enrich with scheme details
    out = []
    for sub in subs:
        sch = await db.execute(select(Scheme).where(Scheme.id == sub.scheme_id))
        scheme = sch.scalar_one_or_none()
        out.append({
            "subscription_id": sub.id,
            "scheme_id": sub.scheme_id,
            "scheme_title": scheme.title if scheme else "Unknown",
            "scheme_category": scheme.category if scheme else "",
            "scheme_deadline": scheme.deadline if scheme else "",
            "created_at": str(sub.created_at),
        })
    return out


@router.get("/subscriptions/insights")
async def get_subscription_insights(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get tracking health metrics for the current user."""
    subs_result = await db.execute(
        select(SchemeSubscription.scheme_id).where(SchemeSubscription.user_id == current_user.id)
    )
    tracked_ids = [row[0] for row in subs_result.all()]

    if not tracked_ids:
        return {
            "total_tracked": 0,
            "upcoming_7_days": 0,
            "upcoming_30_days": 0,
            "urgent_count": 0,
            "high_count": 0,
            "normal_count": 0,
        }

    schemes_result = await db.execute(
        select(Scheme).where(Scheme.id.in_(tracked_ids), Scheme.is_active == True)
    )
    schemes = schemes_result.scalars().all()

    upcoming_7 = 0
    upcoming_30 = 0
    urgent = 0
    high = 0
    normal = 0

    for scheme in schemes:
        days = _days_to_deadline(scheme.deadline)
        if days is None:
            normal += 1
            continue

        if days <= 7:
            upcoming_7 += 1
        if days <= 30:
            upcoming_30 += 1

        if days <= 3:
            urgent += 1
        elif days <= 14:
            high += 1
        else:
            normal += 1

    return {
        "total_tracked": len(tracked_ids),
        "upcoming_7_days": upcoming_7,
        "upcoming_30_days": upcoming_30,
        "urgent_count": urgent,
        "high_count": high,
        "normal_count": normal,
    }


@router.get("/subscriptions/recommendations")
async def get_tracking_recommendations(
    limit: int = Query(5, ge=1, le=15),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Recommend schemes to track based on user profile and timeline urgency."""
    recommendations = await _recommend_schemes_for_user(db, current_user, limit=limit)
    return {"count": len(recommendations), "items": recommendations}


@router.post("/subscriptions/auto-track")
async def auto_track_recommendations(
    limit: int = Query(3, ge=1, le=8),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Automatically track top AI-recommended schemes for the user."""
    recommendations = await _recommend_schemes_for_user(db, current_user, limit=limit)
    if not recommendations:
        return {"tracked": 0, "items": []}

    tracked = []
    for rec in recommendations:
        scheme_id = rec.get("scheme_id")
        exists = await db.execute(
            select(SchemeSubscription).where(
                and_(
                    SchemeSubscription.user_id == current_user.id,
                    SchemeSubscription.scheme_id == scheme_id,
                )
            )
        )
        if exists.scalar_one_or_none():
            continue

        sub = SchemeSubscription(user_id=current_user.id, scheme_id=scheme_id)
        db.add(sub)
        tracked.append(rec)

    if tracked:
        db.add(
            Notification(
                user_id=current_user.id,
                title=f"Auto-tracked {len(tracked)} recommended schemes",
                message="Your tracking feed now includes top AI-prioritized opportunities.",
                notification_type="system",
            )
        )

    await db.flush()
    return {"tracked": len(tracked), "items": tracked}


@router.get("/daily-discoveries")
async def get_daily_discoveries(
    limit: int = Query(5, ge=1, le=15),
    refresh: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Return daily personalized AI discoveries (Gemini-backed with fallback)."""
    items = await daily_ai_discovery_service.get_or_generate_for_user(
        db=db,
        user=current_user,
        limit=limit,
        force_refresh=refresh,
    )
    return {
        "count": len(items),
        "items": items,
    }


# ═══════════════════════════════════════════════════════════════
# NOTIFICATIONS (IN-APP)
# ═══════════════════════════════════════════════════════════════

@router.get("/notifications")
async def get_notifications(
    unread_only: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get user notifications."""
    query = select(Notification).where(Notification.user_id == current_user.id)
    if unread_only:
        query = query.where(Notification.read == False)
    query = query.order_by(desc(Notification.created_at)).limit(limit)

    result = await db.execute(query)
    notifs = result.scalars().all()

    return [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "notification_type": n.notification_type,
            "read": n.read,
            "scheme_id": n.scheme_id,
            "created_at": str(n.created_at),
        }
        for n in notifs
    ]


@router.get("/notifications/count")
async def get_notification_count(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get unread notification count."""
    result = await db.execute(
        select(func.count(Notification.id)).where(
            and_(Notification.user_id == current_user.id, Notification.read == False)
        )
    )
    count = result.scalar() or 0
    return {"unread_count": count}


@router.put("/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mark a notification as read."""
    await db.execute(
        update(Notification)
        .where(and_(Notification.id == notification_id, Notification.user_id == current_user.id))
        .values(read=True)
    )
    return {"status": "ok"}


@router.put("/notifications/read-all")
async def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mark all notifications as read."""
    await db.execute(
        update(Notification)
        .where(and_(Notification.user_id == current_user.id, Notification.read == False))
        .values(read=True)
    )
    return {"status": "ok"}


# ═══════════════════════════════════════════════════════════════
# PUSH SUBSCRIPTIONS (Web Push)
# ═══════════════════════════════════════════════════════════════

@router.post("/push/subscribe")
async def register_push_subscription(
    data: PushSubscriptionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Register a Web Push subscription for the current user."""
    # Check if this endpoint already registered
    existing = await db.execute(
        select(PushSubscription).where(
            and_(
                PushSubscription.user_id == current_user.id,
                PushSubscription.endpoint == data.endpoint,
            )
        )
    )
    if existing.scalar_one_or_none():
        return {"status": "already_registered"}

    sub = PushSubscription(
        user_id=current_user.id,
        endpoint=data.endpoint,
        p256dh_key=data.p256dh_key,
        auth_key=data.auth_key,
    )
    db.add(sub)
    await db.flush()

    logger.info(f"Push subscription registered for user {current_user.id}")
    return {"status": "registered"}


@router.delete("/push/subscribe")
async def unregister_push_subscription(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Remove all push subscriptions for the current user."""
    await db.execute(
        delete(PushSubscription).where(PushSubscription.user_id == current_user.id)
    )
    return {"status": "unregistered"}


async def _recommend_schemes_for_user(db: AsyncSession, user: User, limit: int = 5):
    subs_result = await db.execute(
        select(SchemeSubscription.scheme_id).where(SchemeSubscription.user_id == user.id)
    )
    tracked_ids = {row[0] for row in subs_result.all()}

    schemes_result = await db.execute(
        select(Scheme).where(Scheme.is_active == True).limit(240)
    )
    schemes = schemes_result.scalars().all()

    scored = []
    now = datetime.utcnow()
    user_type = (user.user_type or "citizen").lower()
    user_state = (user.state or "All India").lower()

    for scheme in schemes:
        if scheme.id in tracked_ids:
            continue

        score = 0
        audience = (scheme.target_audience or "").lower()
        if audience == user_type:
            score += 30
        elif audience in ("citizen", "all"):
            score += 12

        scheme_state = (scheme.state or "All India").lower()
        if scheme_state == "all india" or user_state in scheme_state:
            score += 18

        if scheme.created_at and (now - scheme.created_at) <= timedelta(days=14):
            score += 20

        days = _days_to_deadline(scheme.deadline)
        if days is not None:
            if days <= 3:
                score += 28
            elif days <= 7:
                score += 22
            elif days <= 30:
                score += 14

        if score <= 0:
            continue

        scored.append((score, scheme, days))

    scored.sort(key=lambda x: x[0], reverse=True)
    out = []
    for score, scheme, days in scored[:limit]:
        urgency = "urgent" if (days is not None and days <= 3) else "high" if (days is not None and days <= 10) else "normal"
        out.append(
            {
                "scheme_id": scheme.id,
                "title": scheme.title,
                "category": scheme.category,
                "state": scheme.state,
                "deadline": scheme.deadline,
                "priority": urgency,
                "score": score,
                "reason": _recommendation_reason(user, scheme, days),
            }
        )
    return out


def _recommendation_reason(user: User, scheme: Scheme, days_to_deadline: Optional[int]) -> str:
    reason_bits = []
    if (scheme.target_audience or "").lower() == (user.user_type or "citizen").lower():
        reason_bits.append(f"Fits your {user.user_type} profile")

    if scheme.state == "All India" or (user.state and user.state.lower() in (scheme.state or "").lower()):
        reason_bits.append(f"Available in {user.state}")

    if days_to_deadline is not None:
        reason_bits.append(f"Deadline in {days_to_deadline} day{'s' if days_to_deadline != 1 else ''}")

    return " • ".join(reason_bits[:3]) or "Strong relevance score"


def _days_to_deadline(deadline: Optional[str]) -> Optional[int]:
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
