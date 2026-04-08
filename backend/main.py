"""
FinRAG Backend — FastAPI application entry point.
"""
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import session, upload, summary, chat, sessions_list
from routers.auth_register import router as auth_register_router
from database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="FinRAG API", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth_register_router, tags=["auth"])
app.include_router(session.router, prefix="/session", tags=["session"])
app.include_router(upload.router, tags=["upload"])
app.include_router(summary.router, tags=["summary"])
app.include_router(chat.router, tags=["chat"])
app.include_router(sessions_list.router, tags=["sessions"])


@app.get("/health")
def health_check():
    return {"status": "ok"}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
