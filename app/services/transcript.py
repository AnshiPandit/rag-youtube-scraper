from youtube_transcript_api import YouTubeTranscriptApi, NoTranscriptFound
from urllib.parse import urlparse, parse_qs

def extract_video_id(url: str) -> str:
    # handles both youtu.be/xxx and youtube.com/watch?v=xxx
    parsed = urlparse(url)
    if parsed.hostname == "youtu.be":
        return parsed.path[1:]
    return parse_qs(parsed.query).get("v", [None])[0]

def fetch_transcript(url: str) -> list[dict]:
    video_id = extract_video_id(url)
    if not video_id:
        raise ValueError(f"Could not extract video ID from URL: {url}")
    ytt_api = YouTubeTranscriptApi()
    try:
        # tries English first, falls back to auto-generated captions
        transcript = ytt_api.fetch(video_id, languages=["en"])
    except NoTranscriptFound:
        transcript = ytt_api.fetch(video_id)
    for t in transcript:
        print(t)
    return transcript  # list of {text, start, duration}

def format_transcript(transcript: list[dict]) -> str:
    # Flattens the list into a single string with timestamps
    # e.g. "[0:12] hey welcome back to the channel..."
    lines = []
    for entry in transcript:
        minutes = int(entry.start) // 60
        seconds = int(entry.start) % 60
        lines.append(f"[{minutes}:{seconds:02d}] {entry.text}")
    return "\n".join(lines)