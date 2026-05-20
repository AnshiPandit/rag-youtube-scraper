import google.generativeai as genai
import os, json
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel("gemini-2.5-flash")

def summarize_transcript(formatted_transcript: str) -> dict:
    prompt = f"""
        You are given a YouTube video transcript with timestamps in [MM:SS] format.

        Your job:
        1. Write a clear, concise summary of the video (3-5 sentences).
        2. Extract 5 key moments from the video with their timestamps and a one-line description.

        Respond ONLY in this exact JSON format, no extra text, no markdown backticks:
        {{
        "summary": "...",
        "key_moments": [
            {{"timestamp": "1:32", "description": "..."}},
            {{"timestamp": "4:10", "description": "..."}}
        ]
        }}

        Transcript:
        {formatted_transcript}
    """
    response = model.generate_content(prompt)
    
    # Strip any accidental markdown formatting Gemini might add
    raw = response.text.strip().removeprefix("```json").removesuffix("```").strip()
    
    return json.loads(raw)