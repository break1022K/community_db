# Community DB — 팀 미션

FastAPI + SQLAlchemy 2 + Alembic + PostgreSQL (`community_db`)

> **기본 스키마는 이 저장소 main 의 `0001_base` 하나뿐이다.**
> 각자 기본 구조(alembic 초기 리비전, database.py 등)를 새로 만들지 말 것.

## 1. 처음 세팅 (전원 동일)

```powershell
git clone https://github.com/break1022K/community_db.git
cd community_db

python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

Copy-Item .env.example .env      # .env 열어서 본인 postgres 비밀번호 입력

python setup_db.py               # DB 생성(없으면) + alembic upgrade head + 구조 출력
python seed.py                   # 시드 데이터 입력 + 건수/FINGERPRINT 출력
uvicorn app.main:app --reload    # http://127.0.0.1:8000/docs
```

- `setup_db.py` 출력(테이블 구조)과 `seed.py` 출력(건수 10/30/60 + FINGERPRINT)을 **팀원끼리 비교** → 같으면 1·2단계 완료
- `python seed.py --check` : 데이터 변경 없이 건수/FINGERPRINT 만 확인
- `python setup_db.py --reset` : DB 를 지우고 처음부터 (확인 질문 있음)
- 비밀번호가 틀리면 한글 Windows 에서 `UnicodeDecodeError` 가 난다 → `.env` 확인

## 2. 기본 스키마 (`0001_base`)

| 테이블 | 컬럼 |
|---|---|
| users | id PK, username VARCHAR(50) UNIQUE, email VARCHAR(100) UNIQUE, created_at TIMESTAMP |
| posts | id PK, user_id FK→users (CASCADE), title VARCHAR(200), content TEXT, created_at |
| comments | id PK, post_id FK→posts (CASCADE), user_id FK→users (CASCADE), content TEXT, created_at |

## 3. 기능 추가 마이그레이션 (1인 1개)

| | 기능 | 담당 브랜치 |
|---|---|---|
| M1 | 좋아요 — likes 테이블, (user_id, post_id) UNIQUE | |
| M2 | 조회수 — posts.view_count, 기본 0, CHECK >= 0 | |
| M3 | 카테고리 — categories 테이블 + posts.category_id FK | |
| M4 | 댓글 숨김 — comments.is_deleted (soft delete) | leere |
| M5 | 닉네임 — users.nickname UNIQUE | |

### 작업 규칙

1. **main 에서 브랜치를 딴다** — `git switch main; git pull; git switch -c <이름>_M?`
2. 바꾸는 파일
   - `alembic/versions/m?_<설명>.py` — `down_revision = "0001_base"`, revision id 는 `m?_<설명>`
   - `app/models.py` — 해당 모델에 컬럼 추가 (제약/인덱스 이름을 마이그레이션과 동일하게)
   - `app/schemas.py` — 해당 섹션에 필드 추가
   - `app/routers/<기능>.py` 새 파일 + `app/main.py` 에 `include_router` 한 줄
3. **NULL 허용 또는 server_default 필수** — seed.py 가 새 컬럼 없이 INSERT 하므로 NOT NULL + 기본값 없음이면 시드가 깨진다
4. 확인: `alembic upgrade head` → `alembic downgrade -1` → `alembic upgrade head` 가 모두 성공해야 PR
5. `.env`, `venv/`, `__pycache__/` 는 커밋하지 않는다 (.gitignore 에 있음)

### multiple heads 해결 (기록할 것)

M1~M5 가 모두 `0001_base` 를 부모로 하므로 main 에 2개 이상 합쳐지면 head 가 갈라진다.

```powershell
alembic heads                                     # head 가 여러 개인지 확인
alembic merge -m "merge M1~M5" <rev1> <rev2> ...  # 병합 리비전 생성 → 커밋
alembic upgrade head
alembic history                                   # 이력 확인 (발표 자료용)
```

`setup_db.py` 실행 시 `Multiple head revisions are present` 가 나오면 이 상황이다.

## 4. 백업·복구

```powershell
pg_dump -U postgres -Fc -f backups\community_db.dump community_db      # 백업
createdb -U postgres community_db_restore                               # 새 DB
pg_restore -U postgres -d community_db_restore backups\community_db.dump  # 복원
```

`backups/`, `*.dump` 는 git 에 올라가지 않는다.
