"""
Workspace schema cache helpers.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


@dataclass
class WorkspaceContext:
    category: str
    active_modules: List[str]
    tables: List[str]


_WORKSPACE_CONTEXT_CACHE: dict[tuple[str, str], WorkspaceContext] = {}
_WORKSPACE_SCHEMA_CACHE: dict[tuple[str, str], dict[str, Any]] = {}


async def set_rls_context(user_id: str, db: AsyncSession) -> None:
    await db.execute(text("SELECT set_user_context(:user_id)"), {"user_id": user_id})


async def build_workspace_context(workspace_id: str, user_id: str, db: AsyncSession) -> WorkspaceContext:
    workspace_result = await db.execute(
        text(
            """
            SELECT category, active_modules
            FROM workspaces
            WHERE id = :workspace_id
              AND user_id = :user_id
            LIMIT 1
            """
        ),
        {"workspace_id": workspace_id, "user_id": user_id},
    )
    workspace_row = workspace_result.fetchone()
    if workspace_row is None:
        return WorkspaceContext(category="unknown", active_modules=[], tables=[])

    tables_result = await db.execute(
        text(
            """
            SELECT name
            FROM user_tables
            WHERE workspace_id = :workspace_id
              AND user_id = :user_id
            ORDER BY created_at ASC
            """
        ),
        {"workspace_id": workspace_id, "user_id": user_id},
    )
    return WorkspaceContext(
        category=str(workspace_row[0] or "unknown"),
        active_modules=list(workspace_row[1] or []),
        tables=[str(row[0]) for row in tables_result.fetchall()],
    )


async def build_workspace_schema(workspace_id: str, user_id: str, db: AsyncSession) -> dict[str, Any]:
    result = await db.execute(
        text(
            """
            SELECT ut.id,
                   ut.name,
                   ut.display_name,
                   uc.name,
                   uc.display_name,
                   uc.data_type,
                   uc.is_required,
                   uc.is_hidden,
                   uc.position
            FROM user_tables ut
            LEFT JOIN user_columns uc ON uc.table_id = ut.id AND uc.user_id = :user_id
            WHERE ut.workspace_id = :workspace_id
              AND ut.user_id = :user_id
            ORDER BY ut.created_at ASC, uc.position ASC
            """
        ),
        {"workspace_id": workspace_id, "user_id": user_id},
    )

    schema: dict[str, Any] = {}
    for row in result.fetchall():
        table_name = str(row[1])
        if table_name not in schema:
            schema[table_name] = {
                "table_id": str(row[0]),
                "display_name": row[2],
                "columns": [],
            }
        if row[3]:
            schema[table_name]["columns"].append(
                {
                    "name": row[3],
                    "display_name": row[4],
                    "data_type": row[5],
                    "is_required": bool(row[6]),
                    "is_hidden": bool(row[7]),
                    "position": int(row[8] or 0),
                }
            )
    return schema


async def get_workspace_context_cached(workspace_id: str, user_id: str, db: AsyncSession) -> WorkspaceContext:
    key = (workspace_id, user_id)
    if key not in _WORKSPACE_CONTEXT_CACHE:
        _WORKSPACE_CONTEXT_CACHE[key] = await build_workspace_context(workspace_id, user_id, db)
    return _WORKSPACE_CONTEXT_CACHE[key]


async def get_workspace_schema_cached(workspace_id: str, user_id: str, db: AsyncSession) -> dict[str, Any]:
    key = (workspace_id, user_id)
    if key not in _WORKSPACE_SCHEMA_CACHE:
        _WORKSPACE_SCHEMA_CACHE[key] = await build_workspace_schema(workspace_id, user_id, db)
    return _WORKSPACE_SCHEMA_CACHE[key]


async def update_schema_cache(workspace_id: str, user_id: str, db: AsyncSession) -> dict[str, Any]:
    key = (workspace_id, user_id)
    _WORKSPACE_CONTEXT_CACHE[key] = await build_workspace_context(workspace_id, user_id, db)
    _WORKSPACE_SCHEMA_CACHE[key] = await build_workspace_schema(workspace_id, user_id, db)
    return _WORKSPACE_SCHEMA_CACHE[key]


def invalidate_schema_cache(workspace_id: str, user_id: str) -> None:
    key = (workspace_id, user_id)
    _WORKSPACE_CONTEXT_CACHE.pop(key, None)
    _WORKSPACE_SCHEMA_CACHE.pop(key, None)
