import yt_dlp


def list_channel_videos(url: str, limit: int = 10) -> list[dict]:
    """
    Given a channel URL (e.g. https://www.youtube.com/@xxxxxxx) or a
    playlist URL, return the most recent `limit` videos.
    """
    # A bare channel URL points at the channel's tabs, not its videos.
    # Appending /videos makes yt-dlp list the actual video uploads.
    if "playlist?list=" not in url and "/videos" not in url:
        url = url.rstrip("/") + "/videos"

    opts = {
        "extract_flat": "in_playlist",  # list only, don't dig into each video
        "playlistend": limit,           # stop after `limit` entries
        "quiet": True,
        "skip_download": True,          # we only want metadata, never the video file
    }

    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)

    channel = info.get("channel") or info.get("uploader")

    videos = []
    for entry in info.get("entries", []):
        if not entry or not entry.get("id"):
            continue
        videos.append({
            "video_id": entry["id"],
            "title": entry.get("title"),
            "channel": channel,
            "url": f"https://www.youtube.com/watch?v={entry['id']}",
        })
    return videos