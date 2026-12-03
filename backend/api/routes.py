import asyncio
from fastapi import Request
from sqlalchemy import select
from backend.db.models import Video, Chunk
from backend.services.crawler import list_channel_videos
from arq.jobs import Job, JobStatus
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from backend.services.transcript import extract_video_id, fetch_transcript, fetch_video_info, format_transcript
from backend.services.summarizer import summarize_transcript
from backend.services.video_service import (
    get_summary_by_video_id, get_or_create_video, has_chunks, store_chunks,
    save_summary, get_all_summaries,
)
from backend.db.database import get_db

router = APIRouter()  # must exist before any @router.post / @router.get below


class ChannelIngestRequest(BaseModel):
    url: str
    limit: int = 10

@router.post("/ingest/channel", status_code=202)
async def ingest_channel(
    body: ChannelIngestRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    limit = min(body.limit, 50)  # safety cap

    # yt-dlp is blocking, so run it in a thread
    try:
        videos = await asyncio.to_thread(list_channel_videos, body.url, limit)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not read channel: {e}")

    # Skip videos we've already ingested (they have chunks in the DB)
    result = await db.execute(
        select(Video.video_id).join(Chunk, Chunk.video_id == Video.id).distinct()
    )
    already_done = set(result.scalars().all())

    job_ids, skipped = [], 0
    for v in videos:
        if v["video_id"] in already_done:
            skipped += 1
            continue
        job = await request.app.state.redis.enqueue_job(
            "ingest_video", v["url"], v["title"], v["channel"]
        )
        job_ids.append(job.job_id)

    return {
        "videos_found": len(videos),
        "queued": len(job_ids),
        "already_ingested": skipped,
        "job_ids": job_ids,
    }


class IngestRequest(BaseModel):
    url: str

class SummarizeRequest(BaseModel):
    url: str

@router.post("/ingest/video", status_code=202)
async def ingest_video_endpoint(body: IngestRequest, request: Request):
    url = body.url.strip()
    if not extract_video_id(url):
        # Reject bad links now instead of queueing a job that's bound to fail
        raise HTTPException(status_code=400, detail=f"Not a valid YouTube URL: {url}")
    # "ingest_video" is the function name from tasks.py, as a string.
    job = await request.app.state.redis.enqueue_job("ingest_video", url)
    return {"job_id": job.job_id, "status": "queued"}


@router.get("/jobs/{job_id}")
async def job_status(job_id: str, request: Request):
    job = Job(job_id, request.app.state.redis)
    status = await job.status()
    response = {"job_id": job_id, "status": status.value}

    if status == JobStatus.complete:
        info = await job.result_info()
        response["success"] = info.success
        response["result"] = info.result if info.success else str(info.result)

    return response

@router.post("/summarize")
async def summarize(request: SummarizeRequest, db: AsyncSession = Depends(get_db)):
    url = request.url.strip()
    video_id = extract_video_id(url)
    if not video_id:
        raise HTTPException(status_code=400, detail=f"Not a valid YouTube URL: {url}")

    existing = await get_summary_by_video_id(db, video_id)
    if existing:
        # Summaries saved before chunking existed have no chunks yet — backfill them
        # (no Gemini call needed, only the transcript)
        video = await get_or_create_video(db, url)
        if not await has_chunks(db, video):
            try:
                transcript = await asyncio.to_thread(fetch_transcript, video_id)
                await store_chunks(db, video, transcript)
            except Exception:
                pass  # the summary is still valid; chunks can be retried next time
        return existing

    # Transcript, title and Gemini calls are blocking — run them off the event loop.
    # The title lookup runs in parallel with the transcript fetch.
    info_task = asyncio.create_task(asyncio.to_thread(fetch_video_info, video_id))
    try:
        transcript = await asyncio.to_thread(fetch_transcript, video_id)
    except Exception as e:
        info_task.cancel()
        raise HTTPException(status_code=400, detail=f"Could not fetch transcript: {str(e)}")

    formatted = format_transcript(transcript)

    try:
        result = await asyncio.to_thread(summarize_transcript, formatted)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gemini error: {str(e)}")

    info = await info_task
    video = await get_or_create_video(db, url, info["title"], info["channel"])
    await store_chunks(db, video, transcript)
    return await save_summary(db, video, result["summary"], result["key_moments"])


@router.get("/summaries")
async def get_summaries(db: AsyncSession = Depends(get_db)):
    summaries = await get_all_summaries(db)
    return {"summaries": summaries}
