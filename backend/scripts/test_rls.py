"""
Row-Level Security gercekten uygulaniyor mu?

Uygulama roluyle (DATABASE_URL = finva_app) user_id filtresi OLMADAN sorgu atar.
Onceden smoke_test calistirilmis (en az iki kullanicili) bir veritabani ister.

    docker compose exec backend python scripts/test_rls.py
"""

import asyncio
import os
import sys

from sqlalchemy import text

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app.core.database import AsyncSessionLocal, engine, set_rls_context

failures = 0


def check(name: str, ok: bool) -> None:
    global failures
    failures += not ok
    print(("PASS " if ok else "FAIL ") + name)


async def main() -> None:
    async with AsyncSessionLocal() as db:
        role = await db.execute(text("SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname = current_user"))
        check("app role cannot bypass RLS", role.scalar() is False)
        check("no user context -> no rows", (await db.execute(text("SELECT count(*) FROM user_rows"))).scalar() == 0)
        users = (await db.execute(text("SELECT user_id FROM list_workspaces_for_jobs() LIMIT 2"))).fetchall()
    if len(users) < 2:
        sys.exit("need two users; run scripts/smoke_test.py first")
    a, b = str(users[0][0]), str(users[1][0])

    async with AsyncSessionLocal() as db:
        await set_rls_context(b, db)
        row = (await db.execute(text("SELECT id, table_id, workspace_id FROM user_rows LIMIT 1"))).fetchone()
        await db.rollback()

    async with AsyncSessionLocal() as db:
        await set_rls_context(a, db)
        owners = (await db.execute(text("SELECT DISTINCT user_id FROM user_rows"))).fetchall()
        check("context A sees only A", [str(o[0]) for o in owners] in ([a], []))
        if row:
            changed = await db.execute(text("UPDATE user_rows SET is_deleted = TRUE WHERE id = :id"), {"id": row[0]})
            check("A cannot modify B's row", changed.rowcount == 0)
        await db.commit()
        visible = (await db.execute(text("SELECT count(DISTINCT user_id) FROM workspaces"))).scalar()
        check("context survives a commit", visible == 1)
        if row:
            try:
                await db.execute(
                    text("INSERT INTO user_rows (table_id, workspace_id, user_id, data) VALUES (:t, :w, :u, '{}')"),
                    {"t": row[1], "w": row[2], "u": b},
                )
                check("A cannot insert a row as B", False)
            except Exception as error:
                check("A cannot insert a row as B", "row-level security" in str(error))
            await db.rollback()

    async with AsyncSessionLocal() as db:
        check("context does not leak to a new session", (await db.execute(text("SELECT count(*) FROM workspaces"))).scalar() == 0)
    await engine.dispose()
    sys.exit(1 if failures else 0)


asyncio.run(main())
