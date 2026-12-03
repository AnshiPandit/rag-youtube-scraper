import asyncio
import random
from arq.connections import RedisSettings

from backend.db.database import SessionLocal
from backend.services.transcript import fetch_transcript
from backend.services.video_service import get_or_create_video, store_chunks


async def ingest_video(ctx, url: str, title: str | None = None, channel: str | None = None) -> dict:
    try:
        transcript = await asyncio.to_thread(fetch_transcript, url)
    except Exception as e:
        # Some videos have no captions. That's expected, not a crash:
        # record why and move on to the next job.
        return {"url": url, "skipped": f"no transcript: {e}"[:200]}

    async with SessionLocal() as db:
        video = await get_or_create_video(db, url, title, channel)
        chunk_count = await store_chunks(db, video, transcript)
        await db.commit()  # also saves title/channel if the video already existed

    # Small random pause between videos. Hammering YouTube with many
    # requests in a row can get your IP temporarily blocked.
    await asyncio.sleep(random.uniform(1, 3))

    return {"url": url, "title": title, "chunks_stored": chunk_count}


class WorkerSettings:
    functions = [ingest_video]
    redis_settings = RedisSettings()
    max_jobs = 2
    job_timeout = 600