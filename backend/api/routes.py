from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from backend.services.transcript import fetch_transcript, format_transcript
from backend.services.summarizer import summarize_transcript
from backend.services.video_service import save_summary, get_all_summaries
from backend.db.database import get_db

router = APIRouter()

class SummarizeRequest(BaseModel):
    url: str

@router.post("/summarize")
async def summarize(request: SummarizeRequest, db: AsyncSession = Depends(get_db)):
    # Depends(get_db) is FastAPI's dependency injection
    # FastAPI automatically calls get_db(), gives you a session, cleans it up after
    try:
        transcript = fetch_transcript(request.url)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not fetch transcript: {str(e)}")

    formatted = format_transcript(transcript)

    try:
        result = summarize_transcript(formatted)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gemini error: {str(e)}")

    # Save to Postgres
    await save_summary(db, request.url, result["summary"], result["key_moments"])

    return {
        "url": request.url,
        "summary": result["summary"],
        "key_moments": result["key_moments"]
    }


@router.get("/summaries")
async def get_summaries(db: AsyncSession = Depends(get_db)):
    summaries = await get_all_summaries(db)
    return {"summaries": summaries}