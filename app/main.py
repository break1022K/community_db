from fastapi import FastAPI

from app.routers import categories, comments, posts, users

app = FastAPI(title="Community API", description="팀 미션 — M3 카테고리 포함")

app.include_router(users.router)
app.include_router(posts.router)
app.include_router(comments.router)
app.include_router(categories.router)
