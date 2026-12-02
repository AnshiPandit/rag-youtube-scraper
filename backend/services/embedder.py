from sentence_transformers import SentenceTransformer

# Loaded once when this file is first imported.
# First run downloads the model (~90MB), after that it's cached locally.
model = SentenceTransformer("all-MiniLM-L6-v2")


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed many texts at once (used when ingesting a video's chunks)."""
    # Passing a list lets the model process texts in batches,
    # which is much faster than calling encode() once per chunk.
    vectors = model.encode(texts, normalize_embeddings=True)
    return vectors.tolist()  # numpy array -> plain Python lists


def embed_query(query: str) -> list[float]:
    """Embed one search question (used in Week 3 for Q&A)."""
    return model.encode(query, normalize_embeddings=True).tolist()