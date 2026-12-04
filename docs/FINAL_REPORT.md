# Community DB 팀 미션 — 최종 보고서

FastAPI + SQLAlchemy 2 + Alembic + PostgreSQL (`community_db`) · 2026-12-04

- **발표 자료 PDF (16장)**: [Community DB 팀 미션 최종 발표.pdf](../Community%20DB%20팀%20미션%20최종%20발표.pdf) (저장소 루트)
- 발표 자료 원본 (Slides): https://claude.ai/artifact/SbFFrpUn5Wvb1eAXTKr9UL
  ERD 변경 전/후 · 마이그레이션 이력 · 복구 기록 · 리포트 매칭표
  (Share › Export 에서 PDF / PowerPoint 로 받을 수 있음)
- 초안: [Community DB 팀 미션 초안.pdf](Community%20DB%20팀%20미션%20초안.pdf) (복구 기록이 비어 있던 버전)

## 1. 리포트 매칭표

| 과제 | 산출물 (저장소 / 슬라이드) | 상태 |
|---|---|---|
| 1 팀 저장소 + DB 맞추기 | `setup_db.py`, [README](../README.md) 1절 · 슬라이드 2–3 | 완료 |
| 2 시드 `seed.py` | `seed.py` (10 / 30 / 60 + FINGERPRINT `3923af1e5aa5790f4f2c5881c5b28692`) · 슬라이드 3 | 완료 |
| 3 M1~M5 마이그레이션 | `alembic/versions/m1~m5` · 슬라이드 4–6 | 완료 |
| 3 충돌 해결 기록 | [merge_log.md](merge_log.md), `merge_m1_m5` · 슬라이드 7–9 | 완료 |
| 3 Swagger 교차 확인 | [merge_log.md](merge_log.md) 4절 · 슬라이드 10 | M1 · M5 확인, 나머지 남음 |
| 4 백업 · 복구 보고서 | `backup_tool.py`, [backup_restore_report.md](backup_restore_report.md) · 슬라이드 11–15 | 완료 (훈련 2회) |
| 5 발표 자료 + kimadam | 발표 자료 링크, 이 문서 · GitHub 협업자 kimadam (Write) | 완료 |

## 2. ERD 변경 요약

| 테이블 | 변경 전 (0001_base) | 변경 후 (merge_m1_m5) |
|---|---|---|
| users | id, username UQ, email UQ, created_at | **+ nickname UQ** (M5, NULL 허용) |
| posts | id, user_id FK, title, content, created_at | **+ view_count** ≥0 기본 0 (M2), **+ category_id FK** SET NULL (M3) |
| comments | id, post_id FK, user_id FK, content, created_at | **+ is_deleted** 기본 false, 부분 인덱스 (M4) |
| likes | — | **신규** (M1): id, user_id FK, post_id FK, created_at, UQ(user_id, post_id) |
| categories | — | **신규** (M3): id, name UQ, created_at · 기본 4개 |

## 3. 마이그레이션 이력

```text
0001_base ─┬─ m1_likes ───────┐
           ├─ m2_view_count ──┤
           ├─ m3_categories ──┼── merge_m1_m5 (head)
           ├─ m4_soft_delete ─┤
           └─ m5_nickname ────┘
```

head 5개 → `alembic merge --rev-id merge_m1_m5 heads` 로 해결. git 충돌 20건과 해결 과정은 [merge_log.md](merge_log.md).
실제 DB 확인: `m5_nickname` 상태 DB 에서 main 을 받아 `alembic upgrade head` → `merge_m1_m5`, 테이블 6개, 시드 FINGERPRINT 동일.

## 4. 복구 기록 요약 (상세: [backup_restore_report.md](backup_restore_report.md))

| | 1차 · M5 닉네임 | 2차 · M1 좋아요 |
|---|---|---|
| 사고 SQL | `DELETE FROM users WHERE nickname IS NULL;` (16:39:34) | `DROP TABLE likes;` (16:48:25) |
| 피해 | users 7 · posts 21 · comments 51 (CASCADE) | likes 33건 + 테이블 구조 |
| 발견 | GET /users 3명, snapshot 건수·md5 변화 · 2분 17초 | 좋아요 API 500 · 1초 이내 |
| 사용한 백업 | `community_db_20261204_163911.dump` | `community_db_20261204_164815.dump` |
| 잃은 데이터 | 백업 후 닉네임 3건 → 사고 원본에서 회수, **손실 0** | 백업 후 좋아요 3건 (id 32~34) **영구 손실** |
| 복구 시간 | pg_restore 0.54초 · RTO 약 2분 29초 | pg_restore 0.41초 · RTO 약 13초 |

재발 방지: 슈퍼유저 접속 금지, 삭제 전 같은 조건으로 count, soft delete / FK RESTRICT, 백업 주기 단축과 PITR, alembic_version 과 실제 스키마 비교, compare 도구 보강.
