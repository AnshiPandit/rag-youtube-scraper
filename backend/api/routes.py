import asyncio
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

router = APIRouter()

class SummarizeRequest(BaseModel):
    url: str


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
        video = await get_or_create_video(db, video_id, url)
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
    video = await get_or_create_video(db, video_id, url, info["title"], info["channel"])
    await store_chunks(db, video, transcript)
    return await save_summary(db, video, result["summary"], result["key_moments"])


@router.get("/summaries")
async def get_summaries(db: AsyncSession = Depends(get_db)):
    summaries = await get_all_summaries(db)
    return {"summaries": summaries}
