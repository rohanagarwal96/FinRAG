"""
Upload router — receive files, parse, chunk, embed, store in ChromaDB + SQLite.
"""
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from auth import TokenData, get_current_user
from database import (
    add_file,
    count_files,
    get_session,
    get_summary,
    update_session_title,
)
from state import MAX_FILES_PER_SESSION, MAX_TOTAL_SIZE_MB
from services.rag_service import ingest_file

router = APIRouter()

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_TOTAL_BYTES = MAX_TOTAL_SIZE_MB * 1024 * 1024


class FileResult(BaseModel):
    filename: str
    size: int
    chunks: int
    error: str | None = None


class UploadResponse(BaseModel):
    session_id: str
    results: list[FileResult]


@router.post("/upload", response_model=UploadResponse)
async def upload_files(
    session_id: str = Form(...),
    files: list[UploadFile] = File(...),
    user: TokenData = Depends(get_current_user),
):
    session = get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found. Please create a new session.")
    if session["user_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    existing_count = count_files(session_id)
    if existing_count >= MAX_FILES_PER_SESSION:
        raise HTTPException(
            status_code=400,
            detail=f"Maximum {MAX_FILES_PER_SESSION} files per session already reached.",
        )

    results: list[FileResult] = []
    total_bytes = 0
    newly_added = 0

    for upload in files:
        filename = upload.filename or "unknown"
        ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

        if ext not in ALLOWED_EXTENSIONS:
            results.append(FileResult(filename=filename, size=0, chunks=0, error=f"Unsupported file type '{ext}'."))
            continue

        if existing_count + newly_added >= MAX_FILES_PER_SESSION:
            results.append(FileResult(filename=filename, size=0, chunks=0, error=f"Session file limit ({MAX_FILES_PER_SESSION}) reached."))
            continue

        file_bytes = await upload.read()
        file_size = len(file_bytes)
        total_bytes += file_size

        if total_bytes > MAX_TOTAL_BYTES:
            results.append(FileResult(filename=filename, size=file_size, chunks=0, error=f"Total upload exceeds {MAX_TOTAL_SIZE_MB}MB."))
            continue

        try:
            num_chunks = ingest_file(session_id, filename, file_bytes)
            add_file(session_id, filename, file_size, num_chunks)
            newly_added += 1
            results.append(FileResult(filename=filename, size=file_size, chunks=num_chunks))
        except Exception as exc:
            results.append(FileResult(filename=filename, size=file_size, chunks=0, error=str(exc)))

    # Auto-title session from first uploaded filenames (if title is still default)
    if newly_added > 0 and session["title"] == "New Chat":
        success_names = [r.filename for r in results if r.error is None]
        if success_names:
            raw = ", ".join(n.rsplit(".", 1)[0] for n in success_names[:2])
            title = raw[:60] + ("…" if len(raw) > 60 else "")
            update_session_title(session_id, title)

    # Invalidate cached summary whenever new files are added
    if newly_added > 0:
        _invalidate_summary(session_id)

    return UploadResponse(session_id=session_id, results=results)


def _invalidate_summary(session_id: str) -> None:
    """Delete cached summary so it gets regenerated after new uploads."""
    from database import get_db
    with get_db() as conn:
        conn.execute("DELETE FROM session_summaries WHERE session_id = ?", (session_id,))

