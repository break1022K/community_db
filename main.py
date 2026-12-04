"""실행: uvicorn app.main:app --reload  →  http://localhost:8000/docs"""
from fastapi import FastAPI

from app.api import posts

app = FastAPI(title="Community API", description="M2 조회수 기능 포함")
app.include_router(posts.router)
