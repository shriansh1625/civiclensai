"""One-time utility to sanitize and refresh stored scheme AI summaries."""

import asyncio
import os
import sys

from sqlalchemy import select

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.core.database import async_session
from app.models.scheme import Scheme
from app.services.ai_engine import sanitize_summary_text


async def refresh_summaries() -> None:
    updated = 0
    total = 0

    async with async_session() as db:
        result = await db.execute(select(Scheme))
        schemes = result.scalars().all()

        for scheme in schemes:
            total += 1
            current = (scheme.ai_summary or "").strip()
            refreshed = sanitize_summary_text(current, fallback_text=scheme.description or "").strip()

            if refreshed and refreshed != current:
                scheme.ai_summary = refreshed
                updated += 1

        await db.commit()

    print(f"Scanned schemes: {total}")
    print(f"Updated summaries: {updated}")


if __name__ == "__main__":
    asyncio.run(refresh_summaries())