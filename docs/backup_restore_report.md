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
| 백업 파일 | `[backups/community_db_........_......dump]` |
| 백업 시각 | `[2026-12-.. ..:..:..]` |
| 파일 크기 | `[ bytes]` |
| alembic_version | `merge_m1_m5` |

| 테이블 | 건수 | md5 |
|---|---|---|
| users | `[10]` | `[ ]` |
| posts | `[30]` | `[ ]` |
| comments | `[60]` | `[ ]` |
| likes | `[ ]` | `[ ]` |
| categories | `[4]` | `[ ]` |

## 2. 사고 내용

| 항목 | 내용 |
|---|---|
| 사고 낸 사람 | `[ ]` (훈련 후 공개) |
| 실행한 SQL | `[ ]` |
| 실행 시각 | `[ ]` |
| 직접 피해 | `[예: posts 10건 삭제]` |
| 연쇄 피해 | `[예: ON DELETE CASCADE 로 comments 20건, likes n건 함께 삭제]` |

## 3. 발견 방법

| 항목 | 내용 |
|---|---|
| 발견한 사람 / 시각 | `[ ]` |
| 처음 이상을 본 곳 | `[예: Swagger GET /posts 가 20건만 반환]` |
| 확인 방법 | `python backup_tool.py snapshot` 결과를 1번 표와 비교 → `[어떤 테이블의 건수/md5 가 달라졌는지]` |
| 사고 후 → 발견까지 걸린 시간 | `[ 분]` |

## 4. 사용한 백업

| 항목 | 내용 |
|---|---|
| 파일 | `[ ]` (`pg_dump -Fc`, 커스텀 포맷) |
| 복원 대상 | 새 DB `community_db_restore` (원본 `community_db` 는 증거 보존을 위해 그대로 둠) |
| 명령 | `pg_restore --no-owner --exit-on-error -d community_db_restore <파일>` |
| 복원 후 alembic_version | `[merge_m1_m5]` |

## 5. 잃은 데이터

`python backup_tool.py compare community_db community_db_restore` 결과:

```text
[출력 붙여넣기]
```

| 구분 | 내용 |
|---|---|
| 복원으로 되찾은 데이터 | `[예: posts id 1~10, comments id 1~20 ...]` |
| **잃은 데이터** (백업 이후 ~ 사고 전에 생긴 것) | `[예: 백업 후 누른 좋아요 3건, 댓글 1건]` |
| 잃은 이유 | 마지막 백업 이후의 변경은 덤프에 없기 때문 (RPO = 백업 주기) |

## 6. 복구 시간

| 구간 | 시각 | 걸린 시간 |
|---|---|---|
| 사고 발생 | `[ ]` | |
| 발견 | `[ ]` | `[ ]` |
| 복원 시작 → 완료 (`restore` 출력) | `[ ]` | `[ s]` |
| 앱 전환·확인 완료 | `[ ]` | `[ ]` |
| **총 장애 시간 (RTO)** | | `[ 분]` |

## 7. 재발 방지

| 문제 | 대책 |
|---|---|
| 누구나 `postgres` 슈퍼유저로 접속 | 앱 전용 계정(`community_app`)을 만들고 DML 권한만 부여. DROP/TRUNCATE 는 관리자만 |
| WHERE 없는(또는 범위가 넓은) DELETE/UPDATE | 수동 SQL 은 `BEGIN;` → 실행 → 건수 확인 → `COMMIT;` 습관. 운영 DB 직접 수정 금지 |
| CASCADE 로 피해가 커짐 | 중요 데이터는 soft delete (M4 `is_deleted` 방식)를 쓰고, 물리 삭제는 배치로만 |
| 백업 이후 데이터 손실 | 백업 주기 단축 (예: 매시간 `backup_tool.py backup` 예약) + WAL 아카이빙/PITR 검토 |
| 사고 발견이 늦음 | 배포/작업 전후 `backup_tool.py snapshot` 으로 건수 비교, 건수 급변 알림 |
| 백업이 실제로 복원되는지 모름 | 정기적으로 새 DB 에 복원 훈련 (이번 훈련을 반복) |
