from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from backend.db.models import Video, Summary
import json

async def save_summary(
    db: AsyncSession,
    url: str,
    summary_text: str,
    key_moments: list[dict]
) -> Summary:
    # Check if this video URL was already summarized
    # If yes, return the existing one — don't duplicate
    existing = await db.execute(
        select(Summary).where(Summary.url == url)
    )
    existing_summary = existing.scalar_one_or_none()
    if existing_summary:
        return existing_summary

    # Create a minimal Video record first (we'll enrich this in Week 2)
    video = Video(
        video_id=url.split("v=")[-1],  # extract video ID from URL
        url=url,
    )
    db.add(video)
    await db.flush()  # flush assigns video.id without committing the transaction yet
    # Why flush and not commit? Because if the Summary insert below fails,
    # we want the whole thing to roll back — not leave an orphaned Video row

    summary = Summary(
        video_id=video.id,
        url=url,
        summary_text=summary_text,
        key_moments=json.dumps(key_moments),  # serialize list → JSON string
    )
    db.add(summary)
    await db.commit()
    return summary


async def get_all_summaries(db: AsyncSession) -> list[dict]:
    result = await db.execute(
        select(Summary).order_by(Summary.created_at.desc())
        # most recent first
    )
    summaries = result.scalars().all()

    return [
        {
            "id": s.id,
            "url": s.url,
            "summary": s.summary_text,
            "key_moments": json.loads(s.key_moments),  # deserialize JSON string → list
            "created_at": s.created_at.isoformat(),
        }
        for s in summaries
    ]