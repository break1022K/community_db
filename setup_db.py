"""
setup_db.py — 1단계: DB 생성 + 스키마 맞추기 (팀원 전원 같은 구조)

팀 규칙: 테이블은 Alembic 으로만 만든다 (create_all / 수동 CREATE TABLE 금지)
  → 이 스크립트는 ① DB 가 없으면 만들고 ② alembic upgrade head 를 실행하고
    ③ 현재 마이그레이션 버전과 테이블 구조를 출력한다.

사용법 (PowerShell, 프로젝트 루트에서):
  python -m venv venv; .\\venv\\Scripts\\Activate.ps1
  pip install -r requirements.txt
  Copy-Item .env.example .env        # .env 에 본인 postgres 비밀번호 입력

  python setup_db.py           # DB 생성(없으면) + upgrade head  — 여러 번 실행해도 안전
  python setup_db.py --reset   # DB 를 통째로 지우고 처음부터 다시 (데이터 전부 삭제, 확인 질문 있음)

다음 단계:
  python seed.py               # 시드 데이터 입력 → 건수/FINGERPRINT 팀원과 비교
"""

import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database import DATABASE_URL  # .env 의 DATABASE_URL 을 그대로 사용

ROOT = Path(__file__).resolve().parent


def create_database(reset: bool):
    url = make_url(DATABASE_URL)
    db_name = url.database
    # CREATE/DROP DATABASE 는 트랜잭션 밖에서, 기본 DB(postgres)에 접속해서 실행해야 한다
    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")

    with admin.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": db_name}
        ).scalar()

        if exists and reset:
            conn.execute(
                text("SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                     "WHERE datname = :n AND pid <> pg_backend_pid()"),
                {"n": db_name},
            )
            conn.execute(text(f'DROP DATABASE "{db_name}"'))
            print(f"[DB] 삭제: {db_name}")
            exists = False

        if exists:
            print(f"[DB] 이미 있음: {db_name}")
        else:
            conn.execute(text(f'CREATE DATABASE "{db_name}" ENCODING \'UTF8\' TEMPLATE template0'))
            print(f"[DB] 생성: {db_name}")
    admin.dispose()


def upgrade_head():
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "alembic"))
    print("[Alembic] upgrade head 실행")
    # 브랜치를 합쳐서 head 가 여러 개면 여기서 "Multiple head revisions" 에러가 난다
    #   → alembic heads 로 확인 후 alembic merge -m "merge heads" <rev1> <rev2> ...
    command.upgrade(cfg, "head")


def print_schema():
    engine = create_engine(DATABASE_URL)
    with engine.connect() as conn:
        versions = conn.execute(text("SELECT version_num FROM alembic_version ORDER BY 1")).scalars().all()
        rows = conn.execute(text("""
            SELECT table_name, column_name, data_type, is_nullable, column_default
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name <> 'alembic_version'
            ORDER BY table_name, ordinal_position
        """)).all()
    engine.dispose()

    print(f"\n=== 현재 마이그레이션 버전: {', '.join(versions)} ===")
    current = None
    for table, col, dtype, nullable, default in rows:
        if table != current:
            print(f"\n[{table}]")
            current = table
        null = "" if nullable == "YES" else " NOT NULL"
        dflt = f" DEFAULT {default}" if default and not default.startswith("nextval") else ""
        print(f"  {col:<12} {dtype}{null}{dflt}")
    print("\n→ 팀원끼리 위 출력이 같으면 DB 구조 일치. 다음 단계: python seed.py")


def main():
    reset = "--reset" in sys.argv
    if reset and input("DB 를 통째로 삭제하고 새로 만듭니다. 계속할까요? (y/N) ").strip().lower() != "y":
        print("취소했습니다.")
        return
    try:
        create_database(reset)
    except UnicodeDecodeError:
        # 한글 Windows 에서 접속 실패(대부분 비밀번호 오류) 메시지가 CP949 라 psycopg2 가 깨져서 내는 에러
        sys.exit("[오류] PostgreSQL 접속 실패 - .env 의 DATABASE_URL 비밀번호/포트를 확인하세요.")
    upgrade_head()
    print_schema()


if __name__ == "__main__":
    main()
