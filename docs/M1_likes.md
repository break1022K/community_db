# M1. 좋아요 (likes)

> 요구사항: likes 테이블, **같은 사람이 같은 글에 한 번만**

## 1. 마이그레이션

| 항목 | 값 |
|---|---|
| 리비전 | `m1_likes` |
| 부모 리비전 | `0001_base` (users / posts / comments) |
| 파일 | `alembic/versions/m1_create_likes.py` |

### likes 테이블

| 컬럼 | 타입 | 제약 |
|---|---|---|
| id | integer | PK |
| user_id | integer | NOT NULL, FK → users.id **ON DELETE CASCADE** |
| post_id | integer | NOT NULL, FK → posts.id **ON DELETE CASCADE**, 인덱스 |
| created_at | timestamp | NOT NULL, 기본값 now() |

- **`uq_likes_user_id_post_id` UNIQUE (user_id, post_id)**: 한 사람이 한 글에 좋아요 1회
  - API를 거치지 않고 SQL로 직접 넣어도 DB가 막습니다.
  - 복합 UNIQUE 인덱스가 `user_id` 단독 조회도 처리하므로 user_id 인덱스는 따로 만들지 않았습니다.
- 게시글이나 사용자가 삭제되면 그 좋아요도 DB가 자동으로 삭제합니다.
- 좋아요는 수정할 일이 없어서 `updated_at`은 두지 않았습니다.
- `seed.py`는 `TRUNCATE ... CASCADE`를 쓰므로 likes도 함께 비워집니다. FINGERPRINT는 likes를 보지 않아서 값이 변하지 않습니다.

### ERD 변경

```
변경 전:  users 1 ──< posts 1 ──< comments
변경 후:  users 1 ──< likes >── 1 posts      (user_id, post_id) UNIQUE
```

## 2. 변경 파일

| 파일 | 변경 내용 |
|---|---|
| `alembic/versions/m1_create_likes.py` | 신규 |
| `app/routers/likes.py` | 신규 (스키마도 이 파일 안에 둠 → 공용 `app/schemas.py`와 충돌 없음) |
| `app/models.py` | 파일 끝에 `Like` 클래스 추가. `User`/`Post` 클래스는 수정하지 않음 (관계는 Like 쪽에만 단방향으로 둠) |
| `app/main.py` | `likes` 라우터 include 1줄 |
| 그 외 기본 파일 | `0001_base`, `database.py`, alembic 설정 등은 **GUGU 브랜치와 같은 내용**입니다 (M5 변경만 뺌) |

## 3. API (Swagger `/docs`의 **likes** 태그)

| 메서드 | 경로 | 설명 | 응답 |
|---|---|---|---|
| POST | `/posts/{post_id}/likes` | 좋아요 누르기, body `{"user_id": 1}` | 201 / 이미 누름 **409** / 글·사용자 없음 404 |
| GET | `/posts/{post_id}/likes` | 좋아요 수와 누른 사람 목록 | 200 |
| DELETE | `/posts/{post_id}/likes/{user_id}` | 좋아요 취소 | 204 / 기록 없음 404 |

### 다른 팀원이 Swagger로 확인하는 순서

1. `alembic upgrade head` → `python seed.py`
2. `POST /posts/1/likes`, body `{"user_id": 1}` → **201**
3. 같은 요청을 한 번 더 보내면 → **409 "이미 좋아요를 누른 게시글입니다."** (핵심 확인 포인트)
4. `GET /posts/1/likes` → `count: 1`
5. `DELETE /posts/1/likes/1` → **204**. 다시 GET 하면 `count: 0`

## 4. 테스트 결과 (2026-12-04, 테스트 DB `community_db_m1`)

마이그레이션: `upgrade head` → `downgrade -1` → `upgrade head` 모두 정상. 모델과 DB 사이 차이 없음.
시드: users 10 / posts 30 / comments 60, **FINGERPRINT `3923af1e5aa5790f4f2c5881c5b28692`** (M1 적용 전후 같음)

| # | 시나리오 | 결과 |
|---|---|---|
| 1 | alice(1)가 글1에 좋아요 | 201 |
| 2 | alice가 글1에 다시 좋아요 | **409** |
| 3 | bob(2)이 글1에 좋아요 | 201 |
| 4 | 글1 좋아요 목록 | 200, count 2 |
| 5 | 없는 글(9999)에 좋아요 | 404 |
| 6 | 없는 사용자(9999)가 좋아요 | 404 |
| 7 | alice 좋아요 취소 | 204 |
| 8 | 취소한 것을 또 취소 | 404 |
| 9 | 목록 다시 확인 | count 1 (bob) |
| 10 | 취소 후 다시 좋아요 | 201 |
| 11 | `/db-check` | `alembic_version: ["m1_likes"]` |
| 12 | SQL로 직접 중복 INSERT | **UniqueViolation으로 차단** |
| 13 | 글1 삭제 | 좋아요 CASCADE 삭제 (0건) |
| 14 | bob 삭제 | 좋아요 CASCADE 삭제 (0건) |

## 5. 취합 시뮬레이션: M1 + M5(GUGU) 병합 (팀장 참고용)

로컬 임시 브랜치에서 `git merge origin/GUGU`를 미리 해 봤습니다. 시뮬레이션 브랜치는 이후 삭제했습니다.

### 5-1. Git 충돌 (add/add)

`main`에 기본 코드가 없어서 두 브랜치가 같은 파일을 각자 "새로 추가한" 것으로 처리됩니다.

| 파일 | 충돌 | 해결 |
|---|---|---|
| `app/models.py` | 3곳 (M5 nickname 2곳, M1 Like 1곳) | **양쪽 모두 유지** |
| `app/main.py` | 1곳 (import / include_router) | `from app.routers import likes, users`와 include 2줄로 정리 |
| 나머지 기본 파일 | 없음 (내용이 같아서 자동 병합됨) | 그대로 |

> 기본 코드(0001_base 등)를 `main`에 먼저 올리고 각자 rebase하면 add/add 충돌은 대부분 사라집니다.

### 5-2. Alembic multiple heads

```powershell
alembic heads
# m1_likes (head)
# m5_nickname (head)

alembic upgrade head
# FAILED: Multiple head revisions are present for given argument 'head' ...

alembic merge -m "merge M1 M5" heads       # 모든 head를 부모로 갖는 merge 리비전 생성
alembic heads
# <merge_rev> (head)
alembic upgrade head                       # 성공
alembic history
# m1_likes, m5_nickname -> <merge_rev> (head) (mergepoint), merge M1 M5
# 0001_base -> m1_likes, M1: likes 테이블 추가
# 0001_base -> m5_nickname, M5: users.nickname 추가
# <base> -> 0001_base (branchpoint), base schema
```

통합 후 확인 결과:
- M5 닉네임 설정 200 / 중복 409, M1 좋아요 201 / 중복 409 → 두 기능 모두 정상
- `seed.py` FINGERPRINT 그대로 (`3923af1e...`)

M1~M5를 한꺼번에 합칠 때도 `alembic merge -m "merge M1~M5" heads` 한 번이면 됩니다. 만든 merge 리비전 파일은 커밋하고, 팀원 전원이 pull → `alembic upgrade head` 하면 됩니다.

### 5-3. 주의: merge 지점에서 downgrade

merge 리비전에서 `alembic downgrade -1`을 하면 **`FAILED: Ambiguous walk`** 로 거부됩니다(부모가 둘이라서).
`alembic downgrade <리비전id>`처럼 내려갈 대상을 직접 지정해야 합니다.

## 6. 실행 방법

```powershell
python -m venv .venv; .venv\Scripts\activate
pip install -r requirements.txt
Copy-Item .env.example .env        # 비밀번호 입력
alembic upgrade head
python seed.py
uvicorn app.main:app --reload      # http://127.0.0.1:8000/docs
```
