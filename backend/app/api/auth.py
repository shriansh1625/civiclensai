"""
CivicLens AI — Authentication API Routes
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Set

from app.core.database import get_db
from app.core.security import hash_password, verify_password, verify_password_async, create_access_token, get_current_user
from app.models.user import User, UserPreference
from app.schemas.models import UserRegister, UserLogin, TokenResponse, UserOut, PreferenceCreate, PreferenceOut

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


DEFAULT_CATEGORIES = {
    "student": ["education", "technology", "employment"],
    "farmer": ["agriculture", "welfare", "health"],
    "msme": ["business", "technology", "employment"],
    "startup": ["startup", "business", "technology"],
    "ngo": ["welfare", "health", "education"],
    "citizen": ["welfare", "health", "education"],
}

INTEREST_CATEGORY_MAP = {
    "scholarships": ["education"],
    "education": ["education"],
    "healthcare": ["health"],
    "health": ["health"],
    "farming": ["agriculture"],
    "agriculture": ["agriculture"],
    "startup": ["startup", "business"],
    "business": ["business"],
    "jobs": ["employment"],
    "employment": ["employment"],
    "technology": ["technology"],
    "housing": ["housing", "welfare"],
    "welfare": ["welfare"],
}

CHALLENGE_CATEGORY_MAP = {
    "funding": ["startup", "business", "welfare"],
    "awareness": ["welfare", "education"],
    "documents": ["welfare"],
    "deadlines": ["welfare", "employment"],
    "health costs": ["health"],
    "market access": ["business", "agriculture"],
    "skills": ["employment", "education"],
}


def _clean_text(value: str) -> str:
    return (value or "").strip()


def _build_profile_categories(data: UserRegister) -> List[str]:
    normalized_user_type = _clean_text(data.user_type).lower() or "citizen"
    categories: Set[str] = set(DEFAULT_CATEGORIES.get(normalized_user_type, ["welfare"]))

    if data.needs_disability_support:
        categories.update(["health", "welfare"])

    income = _clean_text(data.income_bracket).lower()
    if income in {"below_2_lakh", "2_to_5_lakh", "economically_weaker"}:
        categories.update(["welfare", "health", "education"])

    education = _clean_text(data.education_level).lower()
    if education:
        categories.update(["education", "employment"])

    for interest in data.interests:
        categories.update(INTEREST_CATEGORY_MAP.get(_clean_text(interest).lower(), []))

    for challenge in data.challenges:
        categories.update(CHALLENGE_CATEGORY_MAP.get(_clean_text(challenge).lower(), []))

    return sorted(categories)


def _build_profile_keywords(data: UserRegister) -> str:
    raw_keywords: List[str] = [
        _clean_text(data.user_type),
        _clean_text(data.state),
        _clean_text(data.district),
        _clean_text(data.occupation),
        _clean_text(data.education_level),
        _clean_text(data.income_bracket),
        "first-time-applicant" if data.is_first_time_applicant else "experienced-applicant",
        "disability-support" if data.needs_disability_support else "",
    ]

    raw_keywords.extend(_clean_text(i) for i in data.interests)
    raw_keywords.extend(_clean_text(c) for c in data.challenges)

    seen: Set[str] = set()
    normalized: List[str] = []
    for kw in raw_keywords:
        if not kw:
            continue
        low = kw.lower()
        if low in seen:
            continue
        seen.add(low)
        normalized.append(low)

    return ",".join(normalized)


@router.post("/register", response_model=TokenResponse)
async def register(data: UserRegister, db: AsyncSession = Depends(get_db)):
    """Register a new user."""
    if len(data.password or "") < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")

    normalized_user_type = (data.user_type or "citizen").strip().lower()

    # Check existing
    result = await db.execute(select(User).where(User.email == data.email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=data.email,
        hashed_password=hash_password(data.password),
        full_name=data.full_name,
        user_type=normalized_user_type,
        state=data.state,
        district=data.district,
    )
    db.add(user)
    await db.flush()

    profile_categories = _build_profile_categories(data)
    profile_keywords = _build_profile_keywords(data)

    # Create personalization preferences from onboarding profile.
    for cat in profile_categories:
        pref = UserPreference(user_id=user.id, category=cat, keywords=profile_keywords)
        db.add(pref)

    await db.flush()

    token = create_access_token({"sub": str(user.id)})
    return TokenResponse(
        access_token=token,
        user={
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "user_type": user.user_type,
            "state": user.state,
            "is_admin": user.is_admin,
        },
    )


@router.post("/login", response_model=TokenResponse)
async def login(data: UserLogin, db: AsyncSession = Depends(get_db)):
    """Login and receive JWT token."""
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()

    if not user or not await verify_password_async(data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token = create_access_token({"sub": str(user.id)})
    return TokenResponse(
        access_token=token,
        user={
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "user_type": user.user_type,
            "state": user.state,
            "is_admin": user.is_admin,
        },
    )


@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_user)):
    """Get current user profile."""
    return current_user


@router.post("/preferences", response_model=PreferenceOut)
async def add_preference(
    data: PreferenceCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Add a user preference."""
    pref = UserPreference(
        user_id=current_user.id,
        category=data.category,
        keywords=data.keywords,
        notify_email=data.notify_email,
        notify_in_app=data.notify_in_app,
    )
    db.add(pref)
    await db.flush()
    await db.refresh(pref)
    return pref


@router.get("/preferences")
async def get_preferences(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get user preferences."""
    result = await db.execute(
        select(UserPreference).where(UserPreference.user_id == current_user.id)
    )
    return result.scalars().all()
