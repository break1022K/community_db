# 3단계 — M1~M5 통합 기록 (git 충돌 + Alembic multiple heads)

통합 브랜치: `submain` (2026-12-04)

## 1. 브랜치 현황 (통합 전)

| 기능 | 브랜치 | 작성자 | 마이그레이션 | 기본 구성 | 상태 |
|---|---|---|---|---|---|
| 공통 | `leere` | LeeRE | `0001_base` | 팀 공통 | 기준 |
| M1 좋아요 | `feature/m1-likes` | k-luckyjjang | `m1_likes` ← `0001_base` | 공통과 같음 | 그대로 병합 가능 |
| M2 조회수 | `view` | mongyou | **없음** | 루트에 `api/ models/ db.py main.py` + `__pycache__` | 이식 필요 |
| M3 카테고리 | `ewa_M3` | xe0w1on2 | `m3_categories` ← **`0001_initial`** (별도 base) | 자체 구성 (timestamptz, email 255) | 부모 변경 필요 |
| M4 댓글 숨김 | `leere` | LeeRE | `m4_soft_delete` ← `0001_base` | 팀 공통 | 기준 |
| M5 닉네임 | `GUGU` | wjdduf43 | `m5_nickname` ← `0001_base` | 공통과 같음 | 그대로 병합 가능 |

`main` 에는 `seed.py` 하나만 있었고 공통 뼈대가 없었다. 그래서 모든 브랜치가 같은 파일을 각자 **새로 추가**했고, 병합할 때 add/add 충돌이 났다.

## 2. git 병합 순서와 충돌 해결

| 순서 | 병합 | 충돌 | 해결 |
|---|---|---|---|
| 1 | M1 `feature/m1-likes` | add/add 2건: `app/main.py`, `app/models.py` | 공통 쪽 유지 + `Like` 모델, `likes` 라우터 1줄 추가 |
| 2 | M5 `GUGU` | add/add 4건: `main.py`, `models.py`, `schemas.py`, `routers/users.py` | `users.py` 는 GUGU 쪽 채택 (기존 기능을 모두 포함하는 상위 버전). 나머지는 공통 쪽에 `nickname` 만 추가 |
| 3 | M3 `ewa_M3` | add/add **14건** (env.py, database.py, alembic.ini, README …) + **Alembic base 2개** | 공통 파일은 전부 공통 쪽 채택. `0001_initial.py` 삭제, `m3_categories.down_revision = "0001_base"`, `created_at` 을 timezone 없는 DateTime 으로 통일. 카테고리 API 를 공통 스키마(`PostResponse`)에 맞게 이식 |
| 4 | M2 `view` | **git 충돌 0건**, 하지만 루트에 파일 20개(`.pyc` 9개 포함)가 들어옴 | 루트 파일 전부 제거. `m2_view_count` 마이그레이션 **신규 작성**, 조회수 API 를 `app/routers/posts.py` 로 이식 |

> **교훈**: M2 처럼 git 이 "충돌 없음"이라고 해도 엉뚱한 위치에 파일이 들어올 수 있다. 병합 후 `git status` 와 폴더 구조를 반드시 확인한다.
> M3 처럼 각자 `0001_*` 를 따로 만들면 Alembic 의 base 가 2개가 되어 `alembic merge` 로도 해결이 안 된다. 기본 스키마는 저장소에 하나만 둔다.

## 3. Alembic multiple heads

M1~M5 가 모두 `0001_base` 를 부모로 가지므로 코드를 합치면 head 가 5개가 된다.

```text
> alembic heads
m1_likes (head)
m2_view_count (head)
m3_categories (head)
m4_soft_delete (head)
m5_nickname (head)

> alembic upgrade head
FAILED: Multiple head revisions are present for given argument 'head'; please specify a specific
target revision, '<branchname>@head' to narrow to a specific head, or 'heads' for all heads
```

해결: 다섯 head 를 모두 부모로 갖는 merge 리비전을 만든다. 이 리비전의 upgrade/downgrade 는 비어 있다.

```text
> alembic merge -m "merge M1~M5" --rev-id merge_m1_m5 heads
Generating alembic/versions/merge_m1_m5_merge_m1_m5.py ... done      (→ merge_m1_m5.py 로 이름 변경)

> alembic heads
merge_m1_m5 (head)

> alembic history
m1_likes, m2_view_count, m3_categories, m4_soft_delete, m5_nickname -> merge_m1_m5 (head) (mergepoint), merge M1~M5
0001_base -> m1_likes, M1: likes 테이블 추가 (같은 사람이 같은 글에 한 번만)
0001_base -> m2_view_count, M2: posts.view_count 추가 (조회수, 기본값 0, 음수 불가)
0001_base -> m3_categories, M3: categories 테이블 + posts.category_id FK
0001_base -> m4_soft_delete, M4: comments.is_deleted 추가 (댓글 숨김, soft delete)
0001_base -> m5_nickname, M5: users.nickname 추가 (중복 불가)
<base> -> 0001_base (branchpoint), base schema: users, posts, comments
```

```text
0001_base ─┬─ m1_likes ───────┐
           ├─ m2_view_count ──┤
           ├─ m3_categories ──┼── merge_m1_m5 (head)
           ├─ m4_soft_delete ─┤
           └─ m5_nickname ────┘
```

### 검증 (DB 없이 오프라인)

- `alembic upgrade head --sql`: 0001_base → M5 → M4 → M3 → M2 → M1 → merge 순서로 DDL 이 생성되는 것을 확인
- `alembic downgrade merge_m1_m5:0001_base --sql`: 각 기능의 역순 DDL(DROP) 이 모두 생성됨
- `from app.main import app`: import 성공, OpenAPI 경로 24개 (M1 3, M2 2, M3 5, M4 2, M5 3 + 기본)
- 모델의 제약/인덱스 이름이 마이그레이션과 같음: `uq_likes_user_id_post_id`, `ck_posts_view_count_non_negative`, `fk_posts_category_id_categories`, `ix_comments_post_id_visible`, `uq_users_nickname`

### 남은 확인 (실제 DB, 팀원 전원)

```powershell
git pull; python setup_db.py          # → 현재 마이그레이션 버전: merge_m1_m5
python seed.py                        # → 10 / 30 / 60, FINGERPRINT 3923af1e5aa5790f4f2c5881c5b28692
alembic downgrade 0001_base; alembic upgrade head   # 왕복 확인
uvicorn app.main:app --reload         # Swagger 에서 남의 기능 API 호출 (아래 표)
```

> merge 리비전에서 `alembic downgrade -1` 은 부모가 5개라 `Ambiguous walk` 로 거부된다. 내려갈 리비전을 직접 지정한다.

## 4. Swagger 교차 확인표 (남의 API 호출)

| 호출하는 사람 → 확인할 기능 | 요청 | 기대 결과 |
|---|---|---|
| M1 좋아요 | `POST /posts/1/likes` `{"user_id":1}` 두 번 | 201 → **409** |
| M2 조회수 | `GET /posts/1` 세 번 → `GET /posts/1/views` | `view_count: 3` |
| M3 카테고리 | `PATCH /posts/1/category` `{"category_id":2}` → `GET /categories` | 질문 `post_count: 1` |
| M4 댓글 숨김 | `DELETE /comments/1` → `GET /comments?post_id=1` → `PATCH /comments/1/restore` | 204 → 1건만 보임 → 복구 |
| M5 닉네임 | `PATCH /users/1/nickname` `{"nickname":"앨리스"}` → 같은 값으로 `/users/2/nickname` | 200 → **409** |

| 확인자 \ 기능 | M1 | M2 | M3 | M4 | M5 |
|---|---|---|---|---|---|
| k-luckyjjang (M1) | — | | | | |
| mongyou (M2) | | — | | | |
| xe0w1on2 (M3) | | | — | | |
| LeeRE (M4) | | | | — | |
| wjdduf43 (M5) | | | | | — |
