"""
RAG pipeline: ingest documents into ChromaDB and query them.
"""
import uuid
from services.chroma_service import get_or_create_collection
from services.parser_service import parse_file
from services.chunker_service import chunk_text
from services.embedding_service import embed_texts, embed_query
from state import TOP_K_RESULTS


def ingest_file(session_id: str, filename: str, file_bytes: bytes) -> int:
    """
    Parse, chunk, embed, and store a single file into ChromaDB.
    Returns number of chunks stored.
    """
    collection = get_or_create_collection(session_id)
    pages = parse_file(filename, file_bytes)

    all_chunks: list[dict] = []
    for page_text, page_number in pages:
        chunks = chunk_text(
            text=page_text,
            filename=filename,
            page_number=page_number,
            session_id=session_id,
        )
        all_chunks.extend(chunks)

    if not all_chunks:
        return 0

    texts = [c["text"] for c in all_chunks]
    embeddings = embed_texts(texts)

    ids = [str(uuid.uuid4()) for _ in all_chunks]
    metadatas = [
        {
            "filename": c["filename"],
            "page_number": c["page_number"],
            "session_id": c["session_id"],
            "chunk_index": c["chunk_index"],
        }
        for c in all_chunks
    ]

    # Upsert in batches to avoid ChromaDB size limits
    batch_size = 500
    for i in range(0, len(all_chunks), batch_size):
        collection.upsert(
            ids=ids[i : i + batch_size],
            embeddings=embeddings[i : i + batch_size],
            documents=texts[i : i + batch_size],
            metadatas=metadatas[i : i + batch_size],
        )

    return len(all_chunks)


def query_chunks(session_id: str, query: str, top_k: int = TOP_K_RESULTS) -> list[dict]:
    """
    Embed query and retrieve top_k relevant chunks from the session collection.
    Returns list of dicts with keys: text, filename, page_number.
    """
    collection = get_or_create_collection(session_id)
    query_embedding = embed_query(query)

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, collection.count()),
        include=["documents", "metadatas"],
    )

    chunks: list[dict] = []
    if results["documents"] and results["documents"][0]:
        for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
            chunks.append(
                {
                    "text": doc,
                    "filename": meta.get("filename", "unknown"),
                    "page_number": meta.get("page_number", 0),
                }
            )
    return chunks


def get_all_chunks_sample(session_id: str, max_chars: int = 8000) -> str:
    """
    Retrieve a representative sample of document text for summarization.
    """
    collection = get_or_create_collection(session_id)
    count = collection.count()
    if count == 0:
        return ""

    # Fetch up to 50 evenly-spaced chunks
    sample_size = min(50, count)
    results = collection.get(
        limit=sample_size,
        include=["documents", "metadatas"],
    )

    pieces: list[str] = []
    total_chars = 0
    if results["documents"]:
        for doc, meta in zip(results["documents"], results["metadatas"]):
            header = f"[{meta.get('filename', 'doc')}, p.{meta.get('page_number', '?')}]"
            snippet = f"{header}\n{doc}"
            if total_chars + len(snippet) > max_chars:
                break
            pieces.append(snippet)
            total_chars += len(snippet)

    return "\n\n---\n\n".join(pieces)
