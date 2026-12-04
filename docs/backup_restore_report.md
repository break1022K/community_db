# 4단계 — 백업·복구 보고서

> 진행 방식: ① 전원이 같은 상태에서 pg_dump 백업 → ② 팀원 1명이 **몰래** 사고를 낸다 →
> ③ 나머지 팀원이 사고를 찾아내고 **새 DB 에 복원**한다 → ④ 원본과 비교해 잃은 데이터를 확정한다.
> `[ ]` 로 표시된 칸은 훈련 후 실제 값으로 채운다.

## 0. 훈련 절차 (명령어)

```powershell
# (1) 사고 전 — 상태 기록 + 백업
python backup_tool.py snapshot                 # 테이블별 건수/md5 → 아래 1번 표에 붙여넣기
python backup_tool.py backup                   # backups\community_db_YYYYMMDD_HHMMSS.dump

# (2) 백업 이후 정상 작업 (백업에 없는 데이터 → "잃은 데이터" 확인용)
#     Swagger 로 좋아요 몇 개, 댓글 1개 등을 추가하고 시각을 기록

# (3) 사고 담당자만 — 예시 중 하나를 몰래 실행 (나머지 팀원에게 알리지 않음)
#     DELETE FROM posts WHERE id <= 10;                 -- CASCADE 로 댓글/좋아요까지 삭제
#     UPDATE users SET email = 'x@x';                   -- 실패함(UNIQUE) → UPDATE users SET nickname = NULL;
#     DROP TABLE likes CASCADE;
#     TRUNCATE comments;

# (4) 발견 → 복원 (원본은 증거로 남겨 두고 새 DB 에 복원)
python backup_tool.py snapshot                 # 사고 후 상태 → 1번 표와 비교해 이상 발견
python backup_tool.py restore backups\<파일>.dump community_db_restore    # 소요시간 출력

# (5) 피해 확정
python backup_tool.py compare community_db community_db_restore
#   A=community_db(사고 후 원본), B=community_db_restore(복원본)
#   "A 에 없는 id" : 사고로 지워졌다가 복원으로 되찾은 데이터
#   "B 에 없는 id" : 백업 이후에 생겨 덤프에 없는 데이터 → 잃은 데이터

# (6) 앱을 복원 DB 로 전환해 확인: .env 의 DB 이름을 community_db_restore 로 바꾸고 uvicorn 실행
```

---

## 1. 사고 전 상태 (백업 시점)

| 항목 | 값 |
|---|---|
| 백업 파일 | `backups/community_db_20261204_163911.dump` |
| 백업 시각 | `2026-12-04 16:39:11` (pg_dump 0.23s) |
| 파일 크기 | `19,346 bytes` |
| alembic_version | `merge_m1_m5` |

| 테이블 | 건수 | md5 |
|---|---|---|
| users | 10 | `e4f59a6e9f780bbd9c049b315c1c271b` |
| posts | 30 | `86f46e4ef96b4fcc6419743e0c6827e4` |
| comments | 60 | `e8df9095fb26f6cfb8267e3d9f7a15ea` |
| likes | 0 | `d41d8cd98f00b204e9800998ecf8427e` |
| categories | 4 | `ac2b3e0ba82b68d085b459490fa310a0` |

**백업 이후 정상 작업** (16:39:22 ~ 16:39:34, Swagger 와 같은 `PATCH /users/{id}/nickname`)

| user | 닉네임 설정 |
|---|---|
| 1 alice | 앨리스 |
| 2 bob | 밥돌이 (먼저 `밥` 1글자 시도 → 422 거부: 닉네임 2~30자 규칙) |
| 3 charlie | 찰리 |

## 2. 사고 내용

| 항목 | 내용 |
|---|---|
| 사고 낸 사람 | wjdduf43 (M5 닉네임 담당) |
| 실행한 SQL | `DELETE FROM users WHERE nickname IS NULL;` |
| 실행 시각 | `2026-12-04 16:39:34` |
| 의도(시나리오) | "닉네임 미설정 계정 정리". 시드 사용자는 원래 닉네임이 없다(M5 는 NULL 허용으로 추가)는 사실을 놓침 |
| 직접 피해 | users 7건 삭제 (id 4~10: david, emma, frank, grace, henry, irene, jack) |
| 연쇄 피해 | `ON DELETE CASCADE` 로 posts 21건(id 10~30), comments 51건 함께 삭제. 남은 글(1~9)에 삭제된 사용자가 단 댓글(id 8, 10)도 `comments.user_id` CASCADE 로 삭제됨 |

사고 직후 snapshot (16:39:35): users 3 / posts 9 / comments 9 / likes 0 / categories 4

## 3. 발견 방법

| 항목 | 내용 |
|---|---|
| 발견한 사람 / 시각 | `[ ]` / `[ ]` (이번 훈련은 사고 담당자가 직접 복원까지 진행: 복원 시작 16:41:51) |
| 처음 이상을 본 곳 | Swagger `GET /users` 가 10명이 아니라 3명만 반환 / pgAdmin `users` 3건 |
| 확인 방법 | `python backup_tool.py snapshot` 결과를 1번 표와 비교 → users·posts·comments 의 건수와 md5 가 모두 달라짐, categories·likes 는 같음 |
| 사고 후 → 발견까지 걸린 시간 | `약 2분 17초` (16:39:34 → 16:41:51) |

## 4. 사용한 백업

| 항목 | 내용 |
|---|---|
| 파일 | `backups/community_db_20261204_163911.dump` (`pg_dump -Fc`, 커스텀 포맷) |
| 복원 대상 | 새 DB `community_db_restore` (원본 `community_db` 는 증거 보존을 위해 그대로 둠) |
| 명령 | `python backup_tool.py restore backups\community_db_20261204_163911.dump community_db_restore` (= `pg_restore --no-owner --exit-on-error`) |
| 복원 후 alembic_version | `merge_m1_m5` |
| 복원 검증 | 복원본 5개 테이블의 건수·md5 가 1번 표(백업 시점)와 **완전히 일치** |

## 5. 잃은 데이터

`python backup_tool.py compare community_db community_db_restore` 결과:

```text
=== compare  A=community_db  B=community_db_restore ===
  alembic_version  A=['merge_m1_m5']  B=['merge_m1_m5']  같음
  categories      A     4  B     4  같음
  comments        A     9  B    60  다름  | A 에 없는 id 51개: [8, 10, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24] ...
  likes           A     0  B     0  같음
  posts           A     9  B    30  다름  | A 에 없는 id 21개: [10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24] ...
  users           A     3  B    10  다름  | A 에 없는 id 7개: [4, 5, 6, 7, 8, 9, 10]
```

compare 는 id 가 빠진 테이블에서 "값이 바뀐 행"을 따로 표시하지 않으므로, 닉네임은 직접 조회해 확인했다.

```text
SELECT id, username, nickname FROM users WHERE id <= 3;
사고 후 원본(community_db)         : (1, alice, 앨리스) (2, bob, 밥돌이) (3, charlie, 찰리)
복원본(community_db_restore)       : (1, alice, NULL)  (2, bob, NULL)   (3, charlie, NULL)
```

| 구분 | 내용 |
|---|---|
| 복원으로 되찾은 데이터 | users id 4~10 (7건), posts id 10~30 (21건), comments 51건 (id 8, 10, 12~60) |
| **잃은 데이터** (백업 이후 ~ 사고 전에 생긴 것) | users 1~3 의 닉네임 3건 (앨리스, 밥돌이, 찰리) → 복원본에서는 NULL |
| 잃은 이유 | 닉네임은 백업(16:39:11) 이후에 설정되어 덤프에 없음 (RPO = 백업 주기). 사고 후 원본에는 남아 있어 16:48:05 에 원본에서 다시 옮겨 **회수 완료** (아래 2-0) |

## 6. 복구 시간

| 구간 | 시각 | 걸린 시간 |
|---|---|---|
| 사고 발생 | `16:39:34` | |
| 발견 / 복원 시작 | `16:41:51` | 2분 17초 |
| 복원 완료 (`restore` 출력) | `16:41:52` | 0.54s |
| 앱 전환·확인 완료 (복원 DB 로 `GET /users` → 200, 10명 / `/db-check` → `merge_m1_m5`) | `16:42:03` | 11초 |
| **총 장애 시간 (RTO)** | | **약 2분 29초** |

## 7. 재발 방지

| 문제 | 대책 |
|---|---|
| 누구나 `postgres` 슈퍼유저로 접속 | 앱 전용 계정(`community_app`)을 만들고 DML 권한만 부여. DROP/TRUNCATE 는 관리자만 |
| WHERE 없는(또는 범위가 넓은) DELETE/UPDATE | 수동 SQL 은 `BEGIN;` → 실행 → 건수 확인 → `COMMIT;` 습관. 운영 DB 직접 수정 금지 |
| CASCADE 로 피해가 커짐 | 중요 데이터는 soft delete (M4 `is_deleted` 방식)를 쓰고, 물리 삭제는 배치로만 |
| 백업 이후 데이터 손실 | 백업 주기 단축 (예: 매시간 `backup_tool.py backup` 예약) + WAL 아카이빙/PITR 검토 |
| 사고 발견이 늦음 | 배포/작업 전후 `backup_tool.py snapshot` 으로 건수 비교, 건수 급변 알림 |
| 백업이 실제로 복원되는지 모름 | 정기적으로 새 DB 에 복원 훈련 (이번 훈련을 반복) |
| **[M5] NULL 의미를 놓친 조건 삭제** | `nickname IS NULL` = "닉네임 안 정한 정상 사용자"(M5 가 NULL 허용으로 추가됨). 삭제 전 `SELECT count(*) ... WHERE <같은 조건>` 으로 건수 확인 필수 (이번엔 7명 = 70%) |
| **[M5] 사용자 삭제가 글·댓글까지 연쇄 삭제** | users 는 물리 삭제 대신 비활성화(soft delete) 컬럼 검토, 또는 FK 를 `ON DELETE RESTRICT` 로 바꿔 실수 삭제를 DB 가 막게 함 |
| **compare 도구가 값 변경을 놓침** | id 가 빠진 테이블은 값이 바뀐 행(닉네임 3건)을 표시하지 않음 → 공통 id 행끼리 md5 비교 기능 추가 필요 |

---

# 2차 훈련 — M1 좋아요 테이블 삭제 (DDL 사고)

1차(행 삭제, DML)와 달리 **테이블 자체가 사라지는** 사고. 1차 복원본을 운영 DB 로 전환한 뒤 진행했다.

## 2-0. 1차 훈련 마무리 (16:48:05)

| 작업 | 내용 |
|---|---|
| 증거 보관 | 사고 난 `community_db` → `community_db_incident1` 로 이름 변경 (지우지 않음) |
| 운영 전환 | 복원본 `community_db_restore` → `community_db` 로 이름 변경 (`.env` 수정 없이 앱이 그대로 복원본을 사용) |
| 잃은 데이터 회수 | 백업에 없던 닉네임 3건(앨리스, 밥돌이, 찰리)을 증거 DB 에서 운영 DB 로 다시 옮김 → **1차 사고의 최종 손실 0건** |
| 걸림돌 | pgAdmin 이 `community_db` 에 연결된 채라 `ALTER DATABASE ... RENAME` 이 `ObjectInUse` 로 실패 → 연결을 끊고 재시도 |

## 2-1. 사고 전 상태 (백업 시점)

좋아요 30건을 API 로 생성 (16:48:15, 사용자 10명 × 3글). 같은 사람이 같은 글에 다시 누르면 **409** 로 거부되는 것도 확인 (UNIQUE `uq_likes_user_id_post_id`).

| 항목 | 값 |
|---|---|
| 백업 파일 | `backups/community_db_20261204_164815.dump` |
| 백업 시각 | `2026-12-04 16:48:16` (pg_dump 0.16s) |
| 파일 크기 | `19,615 bytes` |
| alembic_version | `merge_m1_m5` |

| 테이블 | 건수 | md5 |
|---|---|---|
| users | 10 | `342dbd639fea81d7551f618f688d863a` (닉네임 3건 포함) |
| posts | 30 | `86f46e4ef96b4fcc6419743e0c6827e4` |
| comments | 60 | `e8df9095fb26f6cfb8267e3d9f7a15ea` |
| likes | 30 | `4244531d669dedf51c2b65832d8e1f09` |
| categories | 4 | `ac2b3e0ba82b68d085b459490fa310a0` |

**백업 이후 정상 작업** (16:48:25): 좋아요 3건 추가 → likes 33건

| like id | 글 | 누른 사람 |
|---|---|---|
| 32 | post 2 | user 1 alice |
| 33 | post 5 | user 2 bob |
| 34 | post 30 | user 3 charlie |

(id 31 이 비는 이유: 409 로 실패한 중복 INSERT 도 시퀀스 값을 하나 소비함)

## 2-2. 사고 내용

| 항목 | 내용 |
|---|---|
| 사고 낸 사람 | wjdduf43 |
| 실행한 SQL | `DROP TABLE likes;` |
| 실행 시각 | `2026-12-04 16:48:25` |
| 직접 피해 | likes 테이블 통째로 삭제 (행 33건 + UNIQUE 제약 + post_id 인덱스) |
| 연쇄 피해 | 없음 (likes 를 참조하는 테이블이 없어 CASCADE 불필요). 다른 테이블 md5 변화 없음 |
| 특이점 | `alembic_version` 은 여전히 `merge_m1_m5` → Alembic 은 "M1 적용됨"으로 알고 있어 `alembic upgrade head` 로는 복구되지 않음 |

## 2-3. 발견 방법

| 항목 | 내용 |
|---|---|
| 처음 이상을 본 곳 | Swagger `GET /posts/1/likes` → **500**, `POST /posts/3/likes` → **500**. `GET /users` 는 200 (다른 기능 정상) |
| 확인 방법 | `backup_tool.py snapshot` 결과에서 **likes 줄 자체가 없음** (건수 변화가 아니라 테이블 소실) |
| 사고 후 → 발견까지 걸린 시간 | 1초 이내 (16:48:25, 좋아요 API 호출 즉시 500) |

## 2-4. 사용한 백업

| 항목 | 내용 |
|---|---|
| 파일 | `backups/community_db_20261204_164815.dump` |
| 복원 대상 | 새 DB `community_db_restore` (원본은 증거로 보존) |
| 명령 | `python backup_tool.py restore backups\community_db_20261204_164815.dump community_db_restore` |
| 복원 후 alembic_version | `merge_m1_m5` |
| 복원 검증 | 5개 테이블 건수·md5 가 2-1 표와 완전히 일치 (likes 30건, 테이블·제약·인덱스 포함) |

## 2-5. 잃은 데이터

```text
=== compare  A=community_db  B=community_db_restore ===
  alembic_version  A=['merge_m1_m5']  B=['merge_m1_m5']  같음
  categories      A     4  B     4  같음
  comments        A    60  B    60  같음
  likes           B 에만 있음  ← 테이블 자체가 없음
  posts           A    30  B    30  같음
  users           A    10  B    10  같음
```

| 구분 | 내용 |
|---|---|
| 복원으로 되찾은 데이터 | likes 테이블 구조 + 좋아요 30건 (id 1~30) |
| **잃은 데이터** | 백업 이후 좋아요 3건 (id 32, 33, 34). 복원본 likes 최대 id = 30, (post 2,user 1)(post 5,user 2)(post 30,user 3) 0건 |
| 잃은 이유 | 백업(16:48:16) 이후 생성 → 덤프에 없음. 1차와 달리 **원본 테이블도 사라져 회수 불가** (영구 손실) |

## 2-6. 복구 시간

| 구간 | 시각 | 걸린 시간 |
|---|---|---|
| 사고 발생 | `16:48:25` | |
| 발견 | `16:48:25` | 1초 이내 |
| 복원 시작 → 완료 | `16:48:35` → `16:48:36` | 0.41s |
| 앱 전환·확인 완료 (복원 DB 로 `GET /posts/1/likes` → 200) | `16:48:38` | 2초 |
| **총 장애 시간 (RTO)** | | **약 13초** (좋아요 기능만 장애, 나머지는 계속 정상) |

**운영 전환 (16:56:10)**: 사고 난 `community_db` → `community_db_incident2` (증거 보관), 복원본 `community_db_restore` → `community_db`.
전환 후 `GET /posts/1/likes` → 200, likes 30건 / users 10 / posts 30 / comments 60 / categories 4, 닉네임 3건 유지.

| 최종 DB | 내용 |
|---|---|
| `community_db` | 운영 (2차 복원본) |
| `community_db_incident1` | 1차 사고 증거 (users 3명) |
| `community_db_incident2` | 2차 사고 증거 (likes 테이블 없음) |

## 2-7. 1차 vs 2차 비교 · 추가 재발 방지

| | 1차 (M5 닉네임) | 2차 (M1 좋아요) |
|---|---|---|
| 사고 SQL | `DELETE FROM users WHERE nickname IS NULL` | `DROP TABLE likes` |
| 종류 | DML (행 삭제) + CASCADE 연쇄 | DDL (테이블 삭제) |
| 피해 범위 | users 7 / posts 21 / comments 51 | likes 33건 + 구조 |
| 발견 | 건수 감소 (조용히 진행, 2분 17초) | 즉시 500 에러 (1초 이내) |
| 백업 이후 데이터 | 원본에 남아 있어 **회수함** (손실 0) | 원본 테이블도 사라져 **영구 손실 3건** |
| RTO | 약 2분 29초 | 약 13초 |

| 문제 | 대책 |
|---|---|
| 슈퍼유저라 DROP 이 그냥 실행됨 | 앱/개발용 계정에는 테이블 소유권·DROP 권한을 주지 않음 (`REVOKE`, 소유자는 관리자 계정) |
| `alembic_version` 과 실제 스키마가 어긋나도 모름 | 배포 전후 `alembic check` 또는 snapshot 의 테이블 목록 비교. 테이블 하나 복구는 `pg_restore -t likes` 로 원본 DB 에 부분 복원도 가능 |
| 백업 이후 데이터 영구 손실 | DDL 사고는 원본에서도 회수가 안 되므로 백업 주기 단축 / WAL 아카이빙(PITR) 이 유일한 대책 |
