"""
Chat router — RAG-powered Q&A with citations. Requires authentication.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from auth import TokenData, get_current_user
from database import (
    append_message,
    get_files,
    get_history_for_llm,
    get_session,
)
from state import get_openai_client, CHAT_DEPLOYMENT
from services.rag_service import query_chunks

router = APIRouter()

CHAT_SYSTEM_PROMPT = """You are a financial analyst assistant. You have been given excerpts from one or more financial documents including earnings reports, SEC filings (10-K, 10-Q), and balance sheets.

Answer the user's question using only the provided context. Be precise, use financial terminology correctly, and always cite the specific document and page number(s) your answer draws from using the format [filename, p. X]. If the answer cannot be found in the provided context, say so clearly — do not speculate."""


class ChatRequest(BaseModel):
    session_id: str
    message: str


class Citation(BaseModel):
    filename: str
    page_number: int


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation]


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, user: TokenData = Depends(get_current_user)):
    session_id = request.session_id
    user_message = request.message.strip()

    if not user_message:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    session = get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    if session["user_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    files = get_files(session_id)
    if not files:
        raise HTTPException(status_code=400, detail="No documents uploaded for this session.")

    # Retrieve relevant chunks
    chunks = query_chunks(session_id, user_message)

    if not chunks:
        answer = "I couldn't find any relevant information in the uploaded documents to answer your question."
        append_message(session_id, "user", user_message)
        append_message(session_id, "assistant", answer)
        return ChatResponse(answer=answer, citations=[])

    # Build context block
    context_lines: list[str] = []
    seen_sources: set[tuple[str, int]] = set()
    citations: list[Citation] = []

    for chunk in chunks:
        fname = chunk["filename"]
        page = chunk["page_number"]
        context_lines.append(f"[Source: {fname}, p.{page}]\n{chunk['text']}")
        key = (fname, page)
        if key not in seen_sources:
            seen_sources.add(key)
            citations.append(Citation(filename=fname, page_number=page))

    context_block = "\n\n---\n\n".join(context_lines)

    # Build messages: system + conversation history + current context+question
    messages: list[dict] = [{"role": "system", "content": CHAT_SYSTEM_PROMPT}]
    messages.extend(get_history_for_llm(session_id))
    messages.append({
        "role": "user",
        "content": f"Context from documents:\n\n{context_block}\n\nQuestion: {user_message}",
    })

    client = get_openai_client()
    response = client.chat.completions.create(
        model=CHAT_DEPLOYMENT,
        messages=messages,
        temperature=0.1,
        max_tokens=1000,
    )

    answer = response.choices[0].message.content or "I was unable to generate a response."

    # Persist both turns
    append_message(session_id, "user", user_message)
    append_message(session_id, "assistant", answer, [c.model_dump() for c in citations])

    return ChatResponse(answer=answer, citations=citations)

