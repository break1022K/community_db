"""
seed.py — 팀 공용 시드 데이터 스크립트

목표: 누가, 몇 번 실행해도 "완전히 같은" 데이터가 들어가야 한다.
  - 랜덤 없음 (모든 값은 고정 목록 + 규칙으로 생성)
  - 시간값도 고정 (now() 사용 안 함)
  - 실행 전 기존 데이터를 TRUNCATE ... RESTART IDENTITY CASCADE 로 비움
    → id 도 1부터 동일하게 다시 매겨짐
    → likes / categories 등 나중에 추가될 FK 테이블도 CASCADE 로 함께 비워짐

사용법:
  pip install sqlalchemy psycopg2-binary
  set DATABASE_URL=postgresql+psycopg2://postgres:비번@localhost:5432/community_db   (Windows cmd)
  $env:DATABASE_URL="postgresql+psycopg2://..."                                        (PowerShell)

  python seed.py           # 데이터 초기화 + 시드 입력 + 검증 출력
  python seed.py --check   # 입력 없이 현재 DB 건수/지문만 출력 (팀원 간 비교용)

팀원 간 확인 방법:
  각자 실행 후 마지막에 출력되는 "건수"와 "FINGERPRINT" 가 모두 같으면 데이터 일치.

가정한 기본 스키마 (마이그레이션 M1~M5 이전):
  users    (id, username UNIQUE, email UNIQUE, created_at)
  posts    (id, user_id FK→users, title, content, created_at)
  comments (id, post_id FK→posts, user_id FK→users, content, created_at)
  ※ 컬럼명이 다르면 아래 INSERT 문만 맞춰 고치면 된다.
  ※ M2(view_count 기본 0), M4(is_deleted 기본 false) 등 기본값이 있는 컬럼은
    시드에서 건드리지 않으므로 마이그레이션 후에도 그대로 동작한다.
"""

import os
import sys
from datetime import datetime, timedelta

from sqlalchemy import create_engine, text

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@localhost:5432/community_db",
)

# ---------------------------------------------------------------------------
# 고정 데이터 정의 (여기 값을 바꾸면 팀 전원이 같이 바꿔야 함)
# ---------------------------------------------------------------------------
BASE_TIME = datetime(2026, 1, 1, 9, 0, 0)

USERS = [
    "alice", "bob", "charlie", "david", "emma",
    "frank", "grace", "henry", "irene", "jack",
]

POST_TOPICS = [
    ("PostgreSQL 설치 후기", "윈도우에서 설치할 때 포트 충돌이 있었습니다."),
    ("Alembic 처음 써봤어요", "revision --autogenerate 가 생각보다 편하네요."),
    ("FastAPI Swagger 팁", "/docs 에서 바로 API 테스트가 가능합니다."),
    ("ERD 그리는 도구 추천", "dbdiagram.io 를 주로 씁니다."),
    ("인덱스는 언제 거나요?", "WHERE 절에 자주 쓰는 컬럼부터 고민해 보세요."),
    ("pg_dump 백업 연습", "-Fc 옵션으로 커스텀 포맷 백업을 떠봤습니다."),
    ("트랜잭션 격리수준 정리", "READ COMMITTED 가 기본값입니다."),
    ("N+1 문제 겪은 썰", "joinedload 로 해결했습니다."),
    ("외래키 ON DELETE 옵션", "CASCADE 와 SET NULL 차이를 정리했습니다."),
    ("오늘 스터디 회고", "마이그레이션 충돌 해결이 제일 어려웠어요."),
]

POSTS_PER_USER = 3          # 사용자 10명 × 3 = 게시글 30개
COMMENTS_PER_POST = 2       # 게시글 30개 × 2 = 댓글 60개

COMMENT_TEXTS = [
    "좋은 정보 감사합니다!",
    "저도 같은 문제 겪었어요.",
    "혹시 예제 코드 공유 가능할까요?",
    "정리 깔끔하네요 👍",
    "다음 스터디 때 같이 봐요.",
]

EXPECTED = {
    "users": len(USERS),
    "posts": len(USERS) * POSTS_PER_USER,
    "comments": len(USERS) * POSTS_PER_USER * COMMENTS_PER_POST,
}


def build_rows():
    """고정 규칙으로 행 목록을 만든다 (DB id 는 입력 순서대로 1부터)."""
    users = []
    for i, name in enumerate(USERS):
        users.append({
            "username": name,
            "email": f"{name}@community.test",
            "created_at": BASE_TIME + timedelta(days=i),
        })

    posts = []
    post_no = 0
    for u_idx in range(len(USERS)):
        for k in range(POSTS_PER_USER):
            title, content = POST_TOPICS[post_no % len(POST_TOPICS)]
            posts.append({
                "user_id": u_idx + 1,
                "title": f"[{post_no + 1:02d}] {title}",
                "content": content,
                "created_at": BASE_TIME + timedelta(days=10, hours=post_no),
            })
            post_no += 1

    comments = []
    c_no = 0
    for p_idx in range(len(posts)):
        author_of_post = posts[p_idx]["user_id"]
        for k in range(COMMENTS_PER_POST):
            # 글쓴이 본인이 아닌 사람이 댓글을 달도록 규칙적으로 배정
            commenter = (author_of_post - 1 + k + 1) % len(USERS) + 1
            comments.append({
                "post_id": p_idx + 1,
                "user_id": commenter,
                "content": COMMENT_TEXTS[c_no % len(COMMENT_TEXTS)],
                "created_at": BASE_TIME + timedelta(days=20, minutes=c_no * 10),
            })
            c_no += 1

    return users, posts, comments


# ---------------------------------------------------------------------------
# 검증: 건수 + 내용 지문(md5). 팀원끼리 이 출력만 비교하면 된다.
# id 와 기본 컬럼만 사용하므로 M1~M5 마이그레이션 후에도 값이 변하지 않는다.
# ---------------------------------------------------------------------------
FINGERPRINT_SQL = text("""
SELECT md5(
    coalesce((SELECT string_agg(concat_ws('|', id, username, email, created_at), ',' ORDER BY id) FROM users), '')
 || '#'
 || coalesce((SELECT string_agg(concat_ws('|', id, user_id, title, content, created_at), ',' ORDER BY id) FROM posts), '')
 || '#'
 || coalesce((SELECT string_agg(concat_ws('|', id, post_id, user_id, content, created_at), ',' ORDER BY id) FROM comments), '')
)
""")


def report(conn):
    print("\n=== 시드 검증 결과 ===")
    ok = True
    for table, expected in EXPECTED.items():
        cnt = conn.execute(text(f"SELECT count(*) FROM {table}")).scalar()
        mark = "OK " if cnt == expected else "XX "
        ok &= cnt == expected
        print(f"  {mark}{table:<9} {cnt:>4} 건 (기대값 {expected})")
    fp = conn.execute(FINGERPRINT_SQL).scalar()
    print(f"\n  FINGERPRINT: {fp}")
    print("  → 팀원 전원의 건수와 FINGERPRINT 가 같으면 데이터 일치\n")
    return ok


def seed(conn):
    users, posts, comments = build_rows()

    # 기존 데이터 삭제 + id 시퀀스 1로 초기화 (FK 로 연결된 likes 등도 함께 비움)
    conn.execute(text("TRUNCATE TABLE comments, posts, users RESTART IDENTITY CASCADE"))

    conn.execute(
        text("INSERT INTO users (username, email, created_at) "
             "VALUES (:username, :email, :created_at)"),
        users,
    )
    conn.execute(
        text("INSERT INTO posts (user_id, title, content, created_at) "
             "VALUES (:user_id, :title, :content, :created_at)"),
        posts,
    )
    conn.execute(
        text("INSERT INTO comments (post_id, user_id, content, created_at) "
             "VALUES (:post_id, :user_id, :content, :created_at)"),
        comments,
    )
    print(f"입력 완료: users {len(users)}, posts {len(posts)}, comments {len(comments)}")


def main():
    engine = create_engine(DATABASE_URL)
    check_only = "--check" in sys.argv

    # executemany 는 행 순서대로 실행되므로 id 가 항상 같은 순서로 매겨진다.
    with engine.begin() as conn:   # 하나의 트랜잭션: 중간에 실패하면 전부 롤백
        # created_at 이 timestamptz 여도 PC/서버 시간대와 무관하게 같은 값·같은 지문이 나오도록 고정
        conn.execute(text("SET LOCAL TIME ZONE 'Asia/Seoul'"))
        if not check_only:
            seed(conn)
        ok = report(conn)

    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
