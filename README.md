# Community API — 팀 미션

FastAPI + SQLAlchemy 2 + Alembic + PostgreSQL (`community_db`)

## 실행 방법 (PowerShell)

```powershell
# 1) DB 생성 (pgAdmin 에서 community_db 만들거나)
psql -U postgres -c "CREATE DATABASE community_db ENCODING 'UTF8';"

# 2) 가상환경 + 패키지
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 3) 접속 주소 (비밀번호는 각자)
$env:DATABASE_URL="postgresql+psycopg2://postgres:비밀번호@localhost:5432/community_db"

# 4) 마이그레이션 → 시드
alembic upgrade head
python seed.py          # 건수 10/30/60 + FINGERPRINT 확인

# 5) 서버 → http://127.0.0.1:8000/docs (Swagger)
uvicorn app.main:app --reload
```

## M3. 카테고리 (담당: 본인)

| 항목 | 내용 |
|---|---|
| 마이그레이션 | `alembic/versions/m3_add_categories.py` (revision `m3_categories`, down `0001_initial`) |
| 새 테이블 | `categories (id PK, name VARCHAR(50) UNIQUE, created_at)` |
| 컬럼 추가 | `posts.category_id INTEGER NULL` + 인덱스 `ix_posts_category_id` |
| FK | `fk_posts_category_id_categories` → `categories.id` **ON DELETE SET NULL** |
| 기본 데이터 | 1 자유 / 2 질문 / 3 정보 / 4 후기 (고정 id, 시퀀스 보정) |

설계 이유
- `category_id` 를 NULL 허용 → 기존 글(seed 30건)은 "미분류", **seed.py 수정 불필요**, FINGERPRINT 변화 없음
- 카테고리를 지워도 글은 남도록 `SET NULL` (CASCADE 로 글이 사라지는 사고 방지)
- `name UNIQUE` → 중복 생성 시 API 가 409 반환
- `categories` 는 seed.py 의 TRUNCATE 대상이 아니라서 seed 를 다시 돌려도 기본 카테고리 유지

### M3 API (Swagger 태그: `M3 categories`)

| Method | Path | 설명 |
|---|---|---|
| GET | `/categories` | 목록 + 카테고리별 글 수 |
| POST | `/categories` | 생성 `{"name": "공지"}` (중복이면 409) |
| GET | `/categories/{id}/posts` | 해당 카테고리 글 목록 |
| DELETE | `/categories/{id}` | 삭제 (소속 글의 category_id → NULL) |
| PATCH | `/posts/{id}/category` | 글 카테고리 지정/해제 `{"category_id": 2}` / `null` |
| GET | `/posts?category_id=2` · `/posts?uncategorized=true` | 필터 조회 |
| POST | `/posts` | 글 작성 시 `category_id` 선택 입력 |

### 확인용 SQL

```sql
SELECT * FROM categories ORDER BY id;
\d posts      -- category_id, ix_posts_category_id, fk_posts_category_id_categories 확인
SELECT * FROM alembic_version;   -- m3_categories
```

## 팀 병합 시 (multiple heads 대비)

다른 팀원 마이그레이션도 `0001_initial` 을 부모로 하면 head 가 여러 개가 된다.

```powershell
alembic heads                          # head 가 2개 이상이면 충돌
alembic merge heads -m "merge M1~M5"   # 병합용 revision 생성
alembic upgrade head
```
