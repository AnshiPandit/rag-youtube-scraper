import requests
from youtube_transcript_api import YouTubeTranscriptApi, NoTranscriptFound
from youtube_transcript_api._transcripts import FetchedTranscript
from urllib.parse import urlparse, parse_qs

YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}
PATH_PREFIXES = ("/shorts/", "/embed/", "/live/", "/v/")


def extract_video_id(url: str) -> str | None:
    # handles youtu.be/xxx, youtube.com/watch?v=xxx and /shorts/, /embed/, /live/ links
    parsed = urlparse(url.strip())
    host = (parsed.hostname or "").lower()

    if host == "youtu.be":
        return parsed.path.lstrip("/").split("/")[0] or None

    if host in YOUTUBE_HOSTS:
        if parsed.path == "/watch":
            return parse_qs(parsed.query).get("v", [None])[0]
        for prefix in PATH_PREFIXES:
            if parsed.path.startswith(prefix):
                return parsed.path[len(prefix):].split("/")[0] or None

    return None


def fetch_transcript(url_or_id: str) -> FetchedTranscript:
    # Accepts a full YouTube URL or a bare video ID
    video_id = extract_video_id(url_or_id) or url_or_id.strip()
    if not video_id or "/" in video_id:
        raise ValueError(f"Could not extract video ID from: {url_or_id}")

    ytt_api = YouTubeTranscriptApi()
    try:
        # English first (manual or auto-generated)
        return ytt_api.fetch(video_id, languages=["en"])
    except NoTranscriptFound:
        # No English captions — take whatever transcript the video has
        transcripts = list(ytt_api.list(video_id))
        if not transcripts:
            raise
        return transcripts[0].fetch()


def fetch_video_info(video_id: str) -> dict:
    # YouTube's oEmbed endpoint gives title + channel without needing an API key.
    # A missing title shouldn't fail the whole summary, so errors return None values.
    try:
        res = requests.get(
            "https://www.youtube.com/oembed",
            params={"url": f"https://www.youtube.com/watch?v={video_id}", "format": "json"},
            timeout=10,
        )
        res.raise_for_status()
        data = res.json()
        return {"title": data.get("title"), "channel": data.get("author_name")}
    except (requests.RequestException, ValueError):
        return {"title": None, "channel": None}


def format_transcript(transcript: FetchedTranscript) -> str:
    # Flattens the list into a single string with timestamps
    # e.g. "[0:12] hey welcome back to the channel..."
    lines = []
    for entry in transcript:
        minutes = int(entry.start) // 60
        seconds = int(entry.start) % 60
        lines.append(f"[{minutes}:{seconds:02d}] {entry.text}")
    return "\n".join(lines)
