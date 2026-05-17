"""
RLS İzolasyon Testi
--------------------
2 farklı kullanıcı oluşturur, her biri ayrı workspace ve satır ekler.
Her kullanıcı yalnızca kendi verisini görüyorsa test geçer.

Çalıştırma:
    docker-compose exec backend python scripts/test_rls.py
"""

import asyncio
import uuid
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import text
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app.core.config import settings


async def create_test_user(db: AsyncSession, email: str, name: str) -> uuid.UUID:
    """Test kullanıcısı ekle (RLS bypass ile — SECURITY DEFINER)."""
    result = await db.execute(
        text("""
            INSERT INTO users (email, full_name)
            VALUES (:email, :name)
            RETURNING id
        """),
        {"email": email, "name": name}
    )
    return result.scalar_one()


async def create_workspace(db: AsyncSession, user_id: uuid.UUID, category: str) -> uuid.UUID:
    result = await db.execute(
        text("""
            INSERT INTO workspaces (user_id, name, category)
            VALUES (:user_id, :name, :category)
            RETURNING id
        """),
        {"user_id": str(user_id), "name": f"{category} çalışma alanı", "category": category}
    )
    return result.scalar_one()


async def run_test():
    engine = create_async_engine(
        settings.database_url_async,
        echo=False,
        connect_args={
            "prepared_statement_cache_size": 0,
            "statement_cache_size": 0,
            "prepared_statement_name_func": lambda: f"__asyncpg_{uuid.uuid4().hex}__",
        }
    )
    SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    print("\n🔒 RLS İzolasyon Testi Başlıyor...\n")

    async with SessionLocal() as db:
        # ── Kullanıcılar oluştur ──────────────────────────────────────────────
        user_a_id = await create_test_user(db, f"test_a_{uuid.uuid4().hex[:6]}@test.com", "Test Kullanıcı A")
        user_b_id = await create_test_user(db, f"test_b_{uuid.uuid4().hex[:6]}@test.com", "Test Kullanıcı B")
        await db.commit()
        print(f"✅ Kullanıcı A: {user_a_id}")
        print(f"✅ Kullanıcı B: {user_b_id}")

        # ── Workspace'ler oluştur ─────────────────────────────────────────────
        ws_a_id = await create_workspace(db, user_a_id, "bireysel")
        ws_b_id = await create_workspace(db, user_b_id, "sirket")
        await db.commit()
        print(f"✅ Workspace A: {ws_a_id}")
        print(f"✅ Workspace B: {ws_b_id}")

        # ── Test: A kullanıcısı context'iyle workspaces sorgula ──────────────
        await db.execute(text("SET ROLE authenticated"))
        await db.execute(text("SELECT set_user_context(:uid)"), {"uid": str(user_a_id)})
        current_user = await db.scalar(text("SHOW app.current_user_id"))
        print(f"DEBUG: SHOW app.current_user_id = {current_user}")
        result_a = await db.execute(text("SELECT id FROM workspaces"))
        rows_a = result_a.fetchall()
        print(f"\n🔍 User A context'inde workspace sayısı: {len(rows_a)}")
        assert len(rows_a) == 1, f"❌ HATA! User A {len(rows_a)} workspace görüyor (1 olmalı)"
        assert str(rows_a[0][0]) == str(ws_a_id), "❌ HATA! Yanlış workspace görüyor"
        print("✅ User A yalnızca kendi workspace'ini görüyor")

        # ── Test: B kullanıcısı context'iyle workspaces sorgula ──────────────
        await db.execute(text("SELECT set_user_context(:uid)"), {"uid": str(user_b_id)})
        result_b = await db.execute(text("SELECT id FROM workspaces"))
        rows_b = result_b.fetchall()
        print(f"\n🔍 User B context'inde workspace sayısı: {len(rows_b)}")
        assert len(rows_b) == 1, f"❌ HATA! User B {len(rows_b)} workspace görüyor (1 olmalı)"
        assert str(rows_b[0][0]) == str(ws_b_id), "❌ HATA! Yanlış workspace görüyor"
        print("✅ User B yalnızca kendi workspace'ini görüyor")

        # ── Temizlik: test kullanıcılarını sil ───────────────────────────────
        # RLS bypass için superuser context (test ortamı)
        await db.execute(text("RESET ROLE"))
        await db.execute(text("RESET app.current_user_id"))
        await db.execute(text("DELETE FROM workspaces WHERE id IN (:a, :b)"), {"a": str(ws_a_id), "b": str(ws_b_id)})
        await db.execute(text("DELETE FROM users WHERE id IN (:a, :b)"), {"a": str(user_a_id), "b": str(user_b_id)})
        await db.commit()
        print("\n🧹 Test verileri temizlendi")

    await engine.dispose()
    print("\n✅ RLS İzolasyon Testi BAŞARILI!\n")


if __name__ == "__main__":
    asyncio.run(run_test())
