"""Gelir/gider kayitlarini banka bakiyesine ve kart borcuna isler."""

import json
from typing import Any, Dict, List

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.tools.finance_calc import balance_effect, money_changed, same_target_effect

APPLIED = "_islendi"
MOVEMENT_TABLE = "gelir_gider"


def public_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """Istemcinin ic alanlari ("_...") yazmasini engeller."""
    return {k: v for k, v in data.items() if not k.startswith("_")}


async def _rows(table: str, workspace_id: str, user_id: str, db: AsyncSession) -> List[Dict[str, Any]]:
    result = await db.execute(
        text(
            """
            SELECT r.id, r.data FROM user_rows r JOIN user_tables t ON t.id = r.table_id
            WHERE t.name = :name AND t.workspace_id = :ws AND r.workspace_id = :ws
              AND r.user_id = :uid AND r.is_deleted = FALSE
            """
        ),
        {"name": table, "ws": workspace_id, "uid": user_id},
    )
    return [{**data, "id": str(row_id)} for row_id, data in result.fetchall()]


async def adjust(row_id: str, field: str, delta: float, user_id: str, db: AsyncSession) -> bool:
    """False: hedef kayit yok (silinmis)."""
    # Tek UPDATE ile oku-yaz: eszamanli kayitlar birbirinin uzerine yazmaz.
    result = await db.execute(
        text(
            """
            UPDATE user_rows
            SET data = jsonb_set(data, ARRAY[CAST(:field AS text)],
                    to_jsonb(round(COALESCE(NULLIF(data->>CAST(:field AS text), '')::numeric, 0)
                        + CAST(:delta AS numeric), 2))),
                updated_at = NOW()
            WHERE id = :rid AND user_id = :uid AND is_deleted = FALSE
            """
        ),
        {"field": field, "delta": str(delta), "rid": row_id, "uid": user_id},
    )
    return result.rowcount > 0


async def apply(data: Dict[str, Any], workspace_id: str, user_id: str, db: AsyncSession) -> Dict[str, Any]:
    """Etkiyi bakiyeye isler ve geri alinabilmesi icin kayda not eder."""
    clean = public_data(data)
    effect = balance_effect(
        clean,
        await _rows("kredi_kartlari", workspace_id, user_id, db),
        await _rows("banka_hesaplari", workspace_id, user_id, db),
    )
    if not effect or not await adjust(effect["row"], effect["field"], effect["delta"], user_id, db):
        return clean
    return {**clean, APPLIED: effect}


async def revert(data: Dict[str, Any], user_id: str, db: AsyncSession) -> None:
    effect = data.get(APPLIED)
    if effect:
        await adjust(effect["row"], effect["field"], -effect["delta"], user_id, db)


async def repost(
    previous: Dict[str, Any], patch: Dict[str, Any], workspace_id: str, user_id: str, db: AsyncSession
) -> tuple[Dict[str, Any], bool]:
    """Duzenlemeyi bakiyelere yansitir. (yazilacak veri, eski islem notu silinsin mi) doner."""
    if not money_changed(previous, patch):
        return patch, False
    await revert(previous, user_id, db)
    updated = {**public_data(previous), **patch}
    effect = same_target_effect(previous, updated)
    if effect:
        # Hedef silinmisse adjust hicbir sey yapmaz; not yine saklanir.
        await adjust(effect["row"], effect["field"], effect["delta"], user_id, db)
        return {**updated, APPLIED: effect}, True
    return await apply(updated, workspace_id, user_id, db), True


async def locked_row(row_id: str, table_id: str, user_id: str, db: AsyncSession) -> Dict[str, Any] | None:
    result = await db.execute(
        text(
            """
            SELECT data FROM user_rows
            WHERE id = :rid AND table_id = :tid AND user_id = :uid AND is_deleted = FALSE
            FOR UPDATE
            """
        ),
        {"rid": row_id, "tid": table_id, "uid": user_id},
    )
    row = result.fetchone()
    if not row:
        return None
    return row[0] if isinstance(row[0], dict) else json.loads(row[0])
