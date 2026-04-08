"""
Embedding service — wraps Azure OpenAI text-embedding-3-small.
"""
from state import get_openai_client, EMBEDDING_DEPLOYMENT


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed a list of strings, returning a list of float vectors."""
    client = get_openai_client()
    # Azure OpenAI supports batching up to 2048 inputs at once
    batch_size = 512
    all_embeddings: list[list[float]] = []

    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        response = client.embeddings.create(
            model=EMBEDDING_DEPLOYMENT,
            input=batch,
        )
        all_embeddings.extend([item.embedding for item in response.data])

    return all_embeddings


def embed_query(text: str) -> list[float]:
    """Embed a single query string."""
    return embed_texts([text])[0]
