def chunk_transcript(
    transcript: list[dict],
    chunk_size: int = 300,    # words per chunk
    overlap: int = 50         # words of overlap between chunks
) -> list[dict]:
    """
    Takes the raw transcript list from youtube-transcript-api and returns
    a list of chunks, each with the text and the start timestamp.

    Args:
        transcript: [{"text": "...", "start": 12.4, "duration": 3.1}, ...]
        chunk_size: how many words per chunk
        overlap: how many words from the previous chunk to repeat at the start

    Returns:
        [{"text": "...", "start_time": 12.4}, ...]
    """

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if not 0 <= overlap < chunk_size:
        # overlap >= chunk_size would make the window never move forward
        raise ValueError("overlap must be >= 0 and smaller than chunk_size")

    # Step 1: flatten transcript into a list of (word, start_time) pairs
    # We track start_time per word so each chunk knows its timestamp
    words = []
    for entry in transcript:
        # Accept both raw dicts and the snippet objects fetch_transcript returns
        text = entry["text"] if isinstance(entry, dict) else entry.text
        start = entry["start"] if isinstance(entry, dict) else entry.start
        for word in text.split():
            words.append({
                "word": word,
                "start_time": start
            })

    # Step 2: slide a window across the word list
    chunks = []
    i = 0

    while i < len(words):
        window = words[i : i + chunk_size]

        chunk_text = " ".join(w["word"] for w in window)
        chunk_start = window[0]["start_time"]  # timestamp of the first word

        chunks.append({
            "text": chunk_text,
            "start_time": chunk_start
        })

        # This window reached the end — another one would only repeat overlap words
        if i + chunk_size >= len(words):
            break

        # Move forward by (chunk_size - overlap) so the next chunk
        # starts overlap words before where this chunk ended
        # (overlap < chunk_size is validated above, so this always moves forward)
        i += chunk_size - overlap

    return chunks