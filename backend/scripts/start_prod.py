"""Start the API on a host without pre-deploy hooks or a shell (Render free).

Needs DATABASE_DIRECT_URL (owner) and APP_DB_PASSWORD. Runs the migrations, prepares the
restricted `finva_app` role, then replaces itself with uvicorn, which never sees the owner URL.
"""

import asyncio
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote, urlsplit, urlunsplit

import asyncpg

sys.path.insert(0, str(Path(__file__).parent))
from ensure_app_role import ROLE, main as ensure_app_role  # noqa: E402


def app_url(owner_url: str, password: str) -> str:
    """Owner URL -> finva_app URL. Poolers (Supabase) use `role.project` usernames."""
    parts = urlsplit(owner_url.strip())
    user = parts.username or ""
    role = f"{ROLE}.{user.split('.', 1)[1]}" if "." in user else ROLE
    host = parts.netloc.rsplit("@", 1)[-1]
    netloc = f"{role}:{quote(password, safe='')}@{host}"
    return urlunsplit(("postgresql+asyncpg", netloc, parts.path, parts.query, ""))


async def can_login(url: str) -> bool:
    try:
        conn = await asyncpg.connect(url.replace("+asyncpg", ""), statement_cache_size=0)
    except (asyncpg.PostgresError, OSError):
        return False
    await conn.close()
    return True


async def at_head(owner_url: str) -> bool:
    """Sema guncelse alembic'i hic baslatma: kucuk islemcide acilisi belirgin uzatiyor."""
    versions = Path(__file__).parent.parent / "alembic" / "versions"
    head = max(path.name.split("_", 1)[0] for path in versions.glob("[0-9]*.py"))
    conn = await asyncpg.connect(owner_url.replace("+asyncpg", ""), statement_cache_size=0)
    try:
        return await conn.fetchval("SELECT version_num FROM alembic_version") == head
    except asyncpg.UndefinedTableError:
        return False
    finally:
        await conn.close()


def main() -> None:
    owner = os.environ.get("DATABASE_DIRECT_URL", "")
    password = os.environ.get("APP_DB_PASSWORD", "")
    if not owner or not password:
        sys.exit("DATABASE_DIRECT_URL and APP_DB_PASSWORD are required")
    url = app_url(owner, password)

    if not asyncio.run(at_head(owner)):
        subprocess.run(["alembic", "upgrade", "head"], check=True)
    # Parolayi her uyanista degistirmek havuzlayicinin girisini bozabilir.
    asyncio.run(ensure_app_role(set_password=not asyncio.run(can_login(url))))

    env = {k: v for k, v in os.environ.items() if k not in ("DATABASE_DIRECT_URL", "APP_DB_PASSWORD")}
    env["DATABASE_URL"] = url
    port = env.get("PORT", "8000")
    os.execvpe("uvicorn", ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", port], env)


if __name__ == "__main__":
    main()
