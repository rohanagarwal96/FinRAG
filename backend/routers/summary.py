"""
Summary router — generate and cache AI summary, doc types, and starter questions.
"""
import json
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from auth import TokenData, get_current_user
from database import get_session, get_files, get_summary as db_get_summary, save_summary
from state import get_openai_client, CHAT_DEPLOYMENT
from services.rag_service import get_all_chunks_sample

router = APIRouter()


class SummaryResponse(BaseModel):
    summary: str
    doc_types: list[str]
    starter_questions: list[str]
    filenames: list[str]


SUMMARY_SYSTEM_PROMPT = """You are a financial analyst assistant. You will be given excerpts from one or more financial documents.
Your task is to return a JSON object with exactly these fields:
- "summary": A 3-5 sentence overview covering key financial themes (company overview, reporting period, headline metrics, major risks).
- "doc_types": A list of 1-5 short document type tags inferred from the content (e.g., "10-K", "Earnings Report", "Balance Sheet", "Income Statement", "Cash Flow Statement").
- "starter_questions": A list of exactly 4 concise questions a financial analyst would ask about these documents.

Return ONLY valid JSON. No markdown, no explanation."""


@router.get("/summary/{session_id}", response_model=SummaryResponse)
def get_summary(session_id: str, user: TokenData = Depends(get_current_user)):
    session = get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    if session["user_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    files = get_files(session_id)
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded yet.")

    # Return cached summary if available
    cached = db_get_summary(session_id)
    if cached:
        return SummaryResponse(
            summary=cached["summary"],
            doc_types=cached["doc_types"],
            starter_questions=cached["starter_questions"],
            filenames=[f["filename"] for f in files],
        )

    sample_text = get_all_chunks_sample(session_id)
    if not sample_text:
        raise HTTPException(status_code=500, detail="No document content found.")

    client = get_openai_client()
    response = client.chat.completions.create(
        model=CHAT_DEPLOYMENT,
        messages=[
            {"role": "system", "content": SUMMARY_SYSTEM_PROMPT},
            {"role": "user", "content": f"Document excerpts:\n\n{sample_text}"},
        ],
        temperature=0.2,
        max_tokens=600,
    )

    raw = (response.choices[0].message.content or "{}").strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        parsed = {}

    summary = parsed.get("summary", "Summary not available.")
    doc_types = parsed.get("doc_types", [])
    starter_questions = parsed.get("starter_questions", [])

    save_summary(session_id, summary, doc_types, starter_questions)

    return SummaryResponse(
        summary=summary,
        doc_types=doc_types,
        starter_questions=starter_questions,
        filenames=[f["filename"] for f in files],
    )

