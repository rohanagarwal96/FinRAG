"""
Session router — create and delete sessions. Requires authentication.
"""
import uuid
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from auth import TokenData, get_current_user
from database import create_session, get_session, delete_session_db
from services.chroma_service import delete_collection

router = APIRouter()


class SessionResponse(BaseModel):
    session_id: str


@router.post("/create", response_model=SessionResponse)
def create_new_session(user: TokenData = Depends(get_current_user)):
    session_id = str(uuid.uuid4())
    create_session(session_id, user.user_id)
    return SessionResponse(session_id=session_id)


@router.delete("/{session_id}")
def delete_session(session_id: str, user: TokenData = Depends(get_current_user)):
    session = get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if session["user_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    delete_session_db(session_id)
    delete_collection(session_id)
    return {"detail": "Session deleted"}
