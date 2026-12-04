"""
backup_tool.py — 4단계: pg_dump 백업 → (사고) → 새 DB 에 복원 → 원본/복원본 비교

  python backup_tool.py snapshot                      # 현재 DB 의 테이블별 건수/지문 (사고 전 기록용)
  python backup_tool.py backup                        # backups/community_db_YYYYMMDD_HHMMSS.dump 생성
  python backup_tool.py restore <dump> [새DB이름]      # 새 DB(기본 community_db_restore) 를 만들고 복원 + 소요시간 출력
  python backup_tool.py compare <DB_A> <DB_B>          # 두 DB 의 건수/지문/없어진 id 비교 → "잃은 데이터" 산출

접속 정보는 .env 의 DATABASE_URL 을 쓴다 (비밀번호는 PGPASSWORD 로만 넘기고 출력하지 않음).
pg_dump / pg_restore 는 PATH 또는 C:\\Program Files\\PostgreSQL\\<버전>\\bin 에서 찾는다.

보고서 양식: docs/backup_restore_report.md
"""

import glob
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database import DATABASE_URL

ROOT = Path(__file__).resolve().parent
BACKUP_DIR = ROOT / "backups"
URL = make_url(DATABASE_URL)


def pg_tool(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    candidates = sorted(glob.glob(rf"C:\Program Files\PostgreSQL\*\bin\{name}.exe"), reverse=True)
    if candidates:
        return candidates[0]
    sys.exit(f"[오류] {name} 를 찾을 수 없습니다. PostgreSQL bin 폴더를 PATH 에 추가하세요.")


def pg_env() -> dict:
    env = os.environ.copy()
    if URL.password:
        env["PGPASSWORD"] = URL.password
    return env


def conn_args(db: str) -> list[str]:
    return ["-h", URL.host or "localhost", "-p", str(URL.port or 5432), "-U", URL.username or "postgres", "-d", db]


def engine_for(db: str):
    return create_engine(URL.set(database=db))


# ---------------------------------------------------------------------------
def table_stats(db: str) -> dict:
    """테이블별 {count, md5, ids} — 행 전체를 text 로 만든 md5 라 컬럼 하나만 바뀌어도 달라진다."""
    eng = engine_for(db)
    out = {}
    with eng.connect() as conn:
        tables = conn.execute(text(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema='public' AND table_type='BASE TABLE' ORDER BY 1"
        )).scalars().all()
        for t in tables:
            if t == "alembic_version":
                out[t] = {"versions": conn.execute(text("SELECT version_num FROM alembic_version ORDER BY 1")).scalars().all()}
                continue
            cnt = conn.execute(text(f'SELECT count(*) FROM "{t}"')).scalar()
            md5 = conn.execute(text(f'SELECT md5(coalesce(string_agg(x::text, \',\' ORDER BY x.id), \'\')) FROM "{t}" x')).scalar()
            ids = set(conn.execute(text(f'SELECT id FROM "{t}"')).scalars().all())
            out[t] = {"count": cnt, "md5": md5, "ids": ids}
    eng.dispose()
    return out


def cmd_snapshot(db: str | None = None):
    db = db or URL.database
    stats = table_stats(db)
    print(f"=== snapshot: {db}  ({datetime.now():%Y-%m-%d %H:%M:%S}) ===")
    for t, s in stats.items():
        if t == "alembic_version":
            print(f"  alembic_version  {', '.join(s['versions'])}")
        else:
            print(f"  {t:<15} {s['count']:>5} 건  md5 {s['md5']}")


def cmd_backup():
    BACKUP_DIR.mkdir(exist_ok=True)
    path = BACKUP_DIR / f"{URL.database}_{datetime.now():%Y%m%d_%H%M%S}.dump"
    t0 = time.perf_counter()
    subprocess.run([pg_tool("pg_dump"), *conn_args(URL.database), "-Fc", "-f", str(path)], env=pg_env(), check=True)
    sec = time.perf_counter() - t0
    print(f"[백업] {path}  ({path.stat().st_size:,} bytes, {sec:.2f}s, {datetime.now():%Y-%m-%d %H:%M:%S})")
    cmd_snapshot()


def cmd_restore(dump: str, new_db: str = f"{URL.database}_restore"):
    if new_db == URL.database:
        sys.exit("[오류] 원본 DB 이름으로는 복원하지 않습니다. 새 DB 이름을 쓰세요.")
    admin = create_engine(URL.set(database="postgres"), isolation_level="AUTOCOMMIT")
    t0 = time.perf_counter()
    with admin.connect() as conn:
        if conn.execute(text("SELECT 1 FROM pg_database WHERE datname=:n"), {"n": new_db}).scalar():
            if input(f"{new_db} 가 이미 있습니다. 지우고 다시 만들까요? (y/N) ").strip().lower() != "y":
                return
            conn.execute(text(f'DROP DATABASE "{new_db}" WITH (FORCE)'))
        conn.execute(text(f'CREATE DATABASE "{new_db}" ENCODING \'UTF8\' TEMPLATE template0'))
    admin.dispose()
    subprocess.run([pg_tool("pg_restore"), *conn_args(new_db), "--no-owner", "--exit-on-error", dump],
                   env=pg_env(), check=True)
    sec = time.perf_counter() - t0
    print(f"[복원] {dump} → {new_db}  소요 {sec:.2f}s  (완료 {datetime.now():%Y-%m-%d %H:%M:%S})")
    cmd_snapshot(new_db)


def cmd_compare(db_a: str, db_b: str):
    a, b = table_stats(db_a), table_stats(db_b)
    print(f"=== compare  A={db_a}  B={db_b} ===")
    same = True
    for t in sorted(set(a) | set(b)):
        if t == "alembic_version":
            va, vb = a.get(t, {}).get("versions"), b.get(t, {}).get("versions")
            print(f"  alembic_version  A={va}  B={vb}  {'같음' if va == vb else '다름'}")
            same &= va == vb
            continue
        if t not in a or t not in b:
            print(f"  {t:<15} {'A 에만 있음' if t in a else 'B 에만 있음'}  ← 테이블 자체가 없음")
            same = False
            continue
        sa_, sb = a[t], b[t]
        ok = sa_["md5"] == sb["md5"]
        same &= ok
        line = f"  {t:<15} A {sa_['count']:>5}  B {sb['count']:>5}  {'같음' if ok else '다름'}"
        only_a, only_b = sorted(sa_["ids"] - sb["ids"]), sorted(sb["ids"] - sa_["ids"])
        if only_a:
            line += f"  | B 에 없는 id {len(only_a)}개: {only_a[:15]}{' ...' if len(only_a) > 15 else ''}"
        if only_b:
            line += f"  | A 에 없는 id {len(only_b)}개: {only_b[:15]}{' ...' if len(only_b) > 15 else ''}"
        if not ok and not only_a and not only_b:
            line += "  | id 는 같고 값이 바뀜 (UPDATE 사고)"
        print(line)
    print("\n→ 전부 같음" if same else
          "\n→ 차이 있음 (A=사고 후 원본, B=복원본 일 때)\n"
          "   'A 에 없는 id' = 사고로 지워졌다가 복원으로 되찾은 데이터\n"
          "   'B 에 없는 id' = 백업 이후에 생겨 덤프에 없는 데이터 = 잃은 데이터")


def main():
    args = sys.argv[1:]
    try:
        if args[:1] == ["snapshot"]:
            cmd_snapshot(args[1] if len(args) > 1 else None)
        elif args[:1] == ["backup"]:
            cmd_backup()
        elif args[:1] == ["restore"] and len(args) >= 2:
            cmd_restore(*args[1:3])
        elif args[:1] == ["compare"] and len(args) == 3:
            cmd_compare(args[1], args[2])
        else:
            print(__doc__)
    except UnicodeDecodeError:
        sys.exit("[오류] PostgreSQL 접속 실패 - .env 의 DATABASE_URL 비밀번호/포트를 확인하세요.")


if __name__ == "__main__":
    main()
