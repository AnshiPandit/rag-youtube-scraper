import google.generativeai as genai
import os, json
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel(
    "gemini-2.5-flash",
    # Ask Gemini for raw JSON so we don't have to strip markdown fences
    generation_config={"response_mime_type": "application/json"},
)

def summarize_transcript(formatted_transcript: str) -> dict:
    prompt = f"""
        You are given a YouTube video transcript with timestamps in [MM:SS] format.

        Your job:
        1. Write a clear, concise summary of the video (3-5 sentences).
        2. Extract 5 key moments from the video with their timestamps and a one-line description.

        Respond ONLY in this exact JSON format:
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

    # response.text raises if the response was blocked or empty
    if not response.candidates or not response.candidates[0].content.parts:
        raise ValueError(f"Gemini returned no content (feedback: {response.prompt_feedback})")

    raw = response.text.strip()
    # Safety net in case a fence still slips through
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0]

    result = json.loads(raw)
    if "summary" not in result or "key_moments" not in result:
        raise ValueError("Gemini response is missing 'summary' or 'key_moments'")
    return result
