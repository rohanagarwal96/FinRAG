"""
Sessions list router — list user's sessions and load full session history.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from auth import TokenData, get_current_user
from database import (
    get_session,
    get_files,
    get_summary as db_get_summary,
    get_messages,
    list_sessions,
    update_session_title,
)

router = APIRouter()


# ── List all sessions for the current user ─────────────────────────────────────

class SessionMeta(BaseModel):
    session_id: str
    title: str
    created_at: str
    updated_at: str
    file_count: int


@router.get("/sessions", response_model=list[SessionMeta])
def get_user_sessions(user: TokenData = Depends(get_current_user)):
    return [SessionMeta(**s) for s in list_sessions(user.user_id)]


# ── Load full session data (for resuming a past chat) ─────────────────────────

class FileMeta(BaseModel):
    filename: str
    file_size: int
    chunks: int


class SummaryData(BaseModel):
    summary: str
    doc_types: list[str]
    starter_questions: list[str]
    filenames: list[str]


class MessageData(BaseModel):
    role: str
    content: str
    citations: list[dict]
    isError: bool = False


class SessionHistory(BaseModel):
    session_id: str
    title: str
    files: list[FileMeta]
    summary: SummaryData | None
    messages: list[MessageData]


@router.get("/sessions/{session_id}/history", response_model=SessionHistory)
def get_session_history(session_id: str, user: TokenData = Depends(get_current_user)):
    session = get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    if session["user_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    files = get_files(session_id)
    cached_summary = db_get_summary(session_id)
    messages = get_messages(session_id)

    summary_response = None
    if cached_summary:
        summary_response = SummaryData(
            summary=cached_summary["summary"],
            doc_types=cached_summary["doc_types"],
            starter_questions=cached_summary["starter_questions"],
            filenames=[f["filename"] for f in files],
        )

    return SessionHistory(
        session_id=session_id,
        title=session["title"],
        files=[FileMeta(**f) for f in files],
        summary=summary_response,
        messages=[MessageData(**m) for m in messages],
    )


# ── Update session title ───────────────────────────────────────────────────────

class TitleUpdate(BaseModel):
    title: str


@router.patch("/sessions/{session_id}/title")
def patch_session_title(
    session_id: str,
    body: TitleUpdate,
    user: TokenData = Depends(get_current_user),
):
    session = get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    if session["user_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    title = body.title.strip()[:80] or "New Chat"
    update_session_title(session_id, title)
    return {"detail": "Title updated", "title": title}
