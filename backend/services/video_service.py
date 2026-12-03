import json
import asyncio
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.db.models import Video, Summary, Chunk
from backend.services.transcript import extract_video_id
from backend.services.chunker import chunk_transcript
from backend.services.embedder import embed_texts


def _summary_to_dict(s: Summary, video: Video) -> dict:
    return {
        "id": s.id,
        "url": s.url,
        "title": video.title,
        "channel": video.channel,
        "summary": s.summary_text,
        "key_moments": json.loads(s.key_moments),
        "created_at": s.created_at.isoformat(),
    }


async def get_summary_by_video_id(db: AsyncSession, video_id: str) -> dict | None:
    # Dedupe by YouTube video ID, not raw URL — youtu.be/x and watch?v=x&t=30s are the same video
    result = await db.execute(
        select(Summary)
        .join(Video)
        .where(Video.video_id == video_id)
        .options(selectinload(Summary.video))  # async sessions can't lazy-load relationships
    )
    summary = result.scalar_one_or_none()
    return _summary_to_dict(summary, summary.video) if summary else None


async def get_or_create_video(
    db: AsyncSession, url: str, title: str | None = None, channel: str | None = None
) -> Video:
    yt_id = extract_video_id(url)
    if not yt_id:
        raise ValueError(f"Not a valid YouTube URL: {url}")
    result = await db.execute(select(Video).where(Video.video_id == yt_id))
    video = result.scalar_one_or_none()
    if video:
        # fill in metadata if we didn't have it before
        if title and not video.title:
            video.title = title
        if channel and not video.channel:
            video.channel = channel
        return video

    video = Video(video_id=yt_id, url=url, title=title, channel=channel)
    db.add(video)
    await db.flush()
    return video


async def has_chunks(db: AsyncSession, video: Video) -> bool:
    result = await db.execute(select(func.count(Chunk.id)).where(Chunk.video_id == video.id))
    return result.scalar() > 0


async def store_chunks(db: AsyncSession, video: Video, transcript) -> int:
    # Don't re-embed a video we've already processed
    if await has_chunks(db, video):
        return 0

    chunks = chunk_transcript(transcript)
    texts = [c["text"] for c in chunks]

    # Embedding is CPU-heavy. Running it directly would freeze FastAPI's event
    # loop (no other request could be served meanwhile), so we push it to a
    # separate thread. In Week 2's ARQ worker this moves out of the API entirely.
    vectors = await asyncio.to_thread(embed_texts, texts)

    db.add_all([
        Chunk(
            video_id=video.id,
            text=c["text"],
            start_time=c["start_time"],
            embedding=vec,
        )
        for c, vec in zip(chunks, vectors)
    ])
    await db.flush()  # get_db() commits chunks + summary together at the end of the request
    return len(chunks)


async def save_summary(
    db: AsyncSession, video: Video, summary_text: str, key_moments: list[dict]
) -> dict:
    existing = await db.execute(select(Summary).where(Summary.video_id == video.id))
    found = existing.scalar_one_or_none()
    if found:
        return _summary_to_dict(found, video)

    summary = Summary(
        video_id=video.id,
        url=video.url,
        summary_text=summary_text,
        key_moments=json.dumps(key_moments),
    )
    db.add(summary)
    await db.flush()
    return _summary_to_dict(summary, video)


async def search_chunks(db: AsyncSession, query_vector: list[float], k: int = 5):
    distance = Chunk.embedding.cosine_distance(query_vector)
    result = await db.execute(
        select(Chunk, Video.url, distance.label("distance"))
        .join(Video, Chunk.video_id == Video.id)
        .order_by(distance)   # smallest distance = most similar
        .limit(k)
    )
    return [
        {"text": c.text, "start_time": c.start_time, "url": url, "distance": float(d)}
        for c, url, d in result.all()
    ]


async def get_all_summaries(db: AsyncSession) -> list[dict]:
    result = await db.execute(
        select(Summary)
        .options(selectinload(Summary.video))
        .order_by(Summary.created_at.desc())  # most recent first
    )
    return [_summary_to_dict(s, s.video) for s in result.scalars().all()]
