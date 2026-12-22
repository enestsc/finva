"""Create/refresh the restricted database role the app connects as.

Run with an owner/superuser connection after `alembic upgrade head`:

    DATABASE_DIRECT_URL=... APP_DB_PASSWORD=... python scripts/ensure_app_role.py

Idempotent. Then point DATABASE_URL at the `finva_app` role.
"""

import asyncio
import os
import sys

import asyncpg

ROLE = "finva_app"


async def main(set_password: bool = True) -> None:
    url = os.environ.get("DATABASE_DIRECT_URL", "").replace("+asyncpg", "")
    password = os.environ.get("APP_DB_PASSWORD", "")
    if not url or not password:
        sys.exit("DATABASE_DIRECT_URL and APP_DB_PASSWORD are required")

    conn = await asyncpg.connect(url, statement_cache_size=0)
    try:
        async with conn.transaction():
            if not await conn.fetchval("SELECT 1 FROM pg_roles WHERE rolname = $1", ROLE):
                await conn.execute(f"CREATE ROLE {ROLE}")
            if set_password:
                # format(%L) quotes the password; DDL cannot take bind parameters.
                await conn.execute(
                    await conn.fetchval(
                        f"SELECT format('ALTER ROLE {ROLE} LOGIN PASSWORD %L', $1::text)",
                        password,
                    )
                )
            # NOSUPERUSER yazmak yonetilen Postgres'te yetki ister; bunun yerine dogrula.
            if await conn.fetchval("SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname = $1", ROLE):
                sys.exit(f"{ROLE} bypasses RLS; remove SUPERUSER/BYPASSRLS from it")
            for statement in (
                f"GRANT USAGE ON SCHEMA public TO {ROLE}",
                f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {ROLE}",
                f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {ROLE}",
                f"REVOKE ALL ON alembic_version FROM {ROLE}",
                "REVOKE ALL ON FUNCTION list_workspaces_for_jobs() FROM PUBLIC",
                f"GRANT EXECUTE ON FUNCTION list_workspaces_for_jobs() TO {ROLE}",
            ):
                await conn.execute(statement)
            # Supabase public semasini kendi REST API'sine acar; Finva onu kullanmaz.
            for api_role in ("anon", "authenticated"):
                if await conn.fetchval("SELECT 1 FROM pg_roles WHERE rolname = $1", api_role):
                    for kind in ("TABLES", "SEQUENCES", "FUNCTIONS"):
                        await conn.execute(f"REVOKE ALL ON ALL {kind} IN SCHEMA public FROM {api_role}")
                        await conn.execute(f"ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON {kind} FROM {api_role}")
    finally:
        await conn.close()
    print(f"role {ROLE} is ready")


if __name__ == "__main__":
    asyncio.run(main())
