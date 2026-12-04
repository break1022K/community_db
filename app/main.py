"""
실행: uvicorn app.main:app --reload   →  Swagger: http://127.0.0.1:8000/docs

테이블은 Alembic 으로만 만든다 (create_all 금지):  python setup_db.py  또는  alembic upgrade head
새 기능 라우터는 app/routers/ 에 파일을 만들고 아래에 include_router 한 줄만 추가한다.
"""
from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers import categories, comments, likes, posts, users

app = FastAPI(title="Community API", version="0.1.0")

app.include_router(users.router)
app.include_router(posts.router)
app.include_router(comments.router)
app.include_router(likes.router)  # [M1] 좋아요
app.include_router(categories.router)  # [M3] 카테고리


@app.get("/db-check", tags=["system"], summary="DB 연결 + 현재 마이그레이션 버전 확인")
def db_check(db: Session = Depends(get_db)):
    version = db.execute(text("SELECT version_num FROM alembic_version")).scalars().all()
    return {"connected": True, "alembic_version": version}
