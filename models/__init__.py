# 새 모델을 만들면 여기에 import 해야 Alembic autogenerate 가 인식한다.
from app.models.post import Post
from app.models.user import User

__all__ = ["User", "Post"]
