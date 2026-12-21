"""
Dinamik tablo API endpoint'leri.

GET    /api/tables
POST   /api/tables
PATCH  /api/tables/{table_id}
DELETE /api/tables/{table_id}
POST   /api/tables/{table_id}/columns
PATCH  /api/tables/{table_id}/columns/{col_id}
DELETE /api/tables/{table_id}/columns/{col_id}
GET    /api/tables/{table_id}/rows
GET    /api/tables/by-name/{table_name}/rows
POST   /api/tables/{table_id}/rows
PATCH  /api/tables/{table_id}/rows/{row_id}
DELETE /api/tables/{table_id}/rows/{row_id}
"""

import json
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.agents.schema_cache import update_schema_cache
from app.middleware.rls import get_current_user_id, set_rls_context
from app.services import ledger

router = APIRouter()


class ColumnResponse(BaseModel):
    id: str
    name: str
    display_name: str
    data_type: str
    is_required: bool
    is_primary: bool
    position: int
    options: Optional[List[str]] = None
    is_hidden: bool = False

    class Config:
        from_attributes = True


class CreateTableRequest(BaseModel):
    name: str
    display_name: str
    icon: str = "chart"
    color: str = "#1A56DB"


class UpdateTableRequest(BaseModel):
    display_name: Optional[str] = None
    icon: Optional[str] = None
    color: Optional[str] = None


class CreateColumnRequest(BaseModel):
    name: str
    display_name: str
    data_type: str
    is_required: bool = False
    default_value: Optional[str] = None
    options: Optional[List[str]] = None


class UpdateColumnRequest(BaseModel):
    display_name: Optional[str] = None
    position: Optional[int] = None
    is_required: Optional[bool] = None
    is_hidden: Optional[bool] = None


class CreateRowRequest(BaseModel):
    data: Dict[str, Any]


class UpdateRowRequest(BaseModel):
    data: Dict[str, Any]


class RowResponse(BaseModel):
    id: str
    data: Dict[str, Any]
    created_at: str
    updated_at: str


class RowsListResponse(BaseModel):
    rows: List[RowResponse]
    total: int
    page: int
    pages: int


async def get_workspace_id(user_id: str, db: AsyncSession) -> str:
    result = await db.execute(
        text("SELECT id FROM workspaces WHERE user_id = :uid LIMIT 1"),
        {"uid": user_id},
    )
    row = result.fetchone()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Calisma alani bulunamadi. Once onboarding tamamlanmali.",
        )
    return str(row[0])


async def verify_table_ownership(table_id: str, user_id: str, db: AsyncSession) -> Dict[str, Any]:
    result = await db.execute(
        text(
            """
            SELECT id, name, display_name, icon, color, row_count, is_system, workspace_id
            FROM user_tables
            WHERE id = :tid AND user_id = :uid
            """
        ),
        {"tid": table_id, "uid": user_id},
    )
    row = result.fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tablo bulunamadi.")
    return {
        "id": str(row[0]),
        "name": row[1],
        "display_name": row[2],
        "icon": row[3],
        "color": row[4],
        "row_count": row[5],
        "is_system": row[6],
        "workspace_id": str(row[7]),
    }


async def get_table_by_name(table_name: str, user_id: str, db: AsyncSession) -> Dict[str, Any]:
    workspace_id = await get_workspace_id(user_id, db)
    result = await db.execute(
        text(
            """
            SELECT id, name, display_name, icon, color, row_count, is_system, workspace_id
            FROM user_tables
            WHERE workspace_id = :ws_id AND user_id = :uid AND name = :name
            LIMIT 1
            """
        ),
        {"ws_id": workspace_id, "uid": user_id, "name": table_name},
    )
    row = result.fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tablo bulunamadi.")
    return {
        "id": str(row[0]),
        "name": row[1],
        "display_name": row[2],
        "icon": row[3],
        "color": row[4],
        "row_count": row[5],
        "is_system": row[6],
        "workspace_id": str(row[7]),
    }


def normalize_jsonb(value: Any) -> Any:
    if isinstance(value, (list, dict)):
        return value
    if isinstance(value, str) and value:
        return json.loads(value)
    return None


async def fetch_rows_response(
    table_id: str,
    page: int,
    limit: int,
    sort: Optional[str],
    order: str,
    search: Optional[str],
    db: AsyncSession,
) -> RowsListResponse:
    offset = (page - 1) * limit
    params: Dict[str, Any] = {"tid": table_id, "limit": limit, "offset": offset}
    where_extra = ""
    if search:
        where_extra = "AND data::text ILIKE :search"
        params["search"] = f"%{search}%"

    count_result = await db.execute(
        text(
            f"""
            SELECT COUNT(*)
            FROM user_rows
            WHERE table_id = :tid AND is_deleted = FALSE
            {where_extra}
            """
        ),
        params,
    )
    total = int(count_result.scalar() or 0)

    # The sort key is user input: never format it into SQL. Only known column
    # names are accepted, and the value is passed as a bound parameter.
    if sort:
        known = await db.execute(
            text("SELECT 1 FROM user_columns WHERE table_id = :tid AND name = :name"),
            {"tid": table_id, "name": sort},
        )
        if not known.first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Gecersiz siralama kolonu.",
            )
        params["sort_key"] = sort
    direction = "ASC" if order == "asc" else "DESC"
    order_clause = (
        f"data->>CAST(:sort_key AS text) {direction}" if sort else f"created_at {direction}"
    )
    rows_result = await db.execute(
        text(
            f"""
            SELECT id, data, created_at, updated_at
            FROM user_rows
            WHERE table_id = :tid AND is_deleted = FALSE
            {where_extra}
            ORDER BY {order_clause}
            LIMIT :limit OFFSET :offset
            """
        ),
        params,
    )
    rows = rows_result.fetchall()

    return RowsListResponse(
        rows=[
            RowResponse(
                id=str(row[0]),
                data=row[1] if isinstance(row[1], dict) else json.loads(row[1]),
                created_at=row[2].isoformat() if row[2] else "",
                updated_at=row[3].isoformat() if row[3] else "",
            )
            for row in rows
        ],
        total=total,
        page=page,
        pages=max(1, -(-total // limit)),
    )


@router.get("", response_model=Dict[str, Any])
async def list_tables(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    await set_rls_context(user_id, db)
    tables_result = await db.execute(
        text(
            """
            SELECT id, name, display_name, icon, color, row_count, is_system
            FROM user_tables
            WHERE user_id = :uid
            ORDER BY created_at ASC
            """
        ),
        {"uid": user_id},
    )
    tables = tables_result.fetchall()

    result = []
    for table in tables:
        table_id = str(table[0])
        cols_result = await db.execute(
            text(
                """
                SELECT id, name, display_name, data_type, is_required, is_primary,
                       position, options, is_hidden
                FROM user_columns
                WHERE table_id = :tid AND user_id = :uid
                ORDER BY position ASC
                """
            ),
            {"tid": table_id, "uid": user_id},
        )
        cols = cols_result.fetchall()
        result.append(
            {
                "id": table_id,
                "name": table[1],
                "display_name": table[2],
                "icon": table[3],
                "color": table[4],
                "row_count": table[5],
                "is_system": table[6],
                "columns": [
                    {
                        "id": str(col[0]),
                        "name": col[1],
                        "display_name": col[2],
                        "data_type": col[3],
                        "is_required": col[4],
                        "is_primary": col[5],
                        "position": col[6],
                        "options": normalize_jsonb(col[7]),
                        "is_hidden": col[8],
                    }
                    for col in cols
                ],
            }
        )

    return {"tables": result}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_table(
    req: CreateTableRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    await set_rls_context(user_id, db)
    workspace_id = await get_workspace_id(user_id, db)
    result = await db.execute(
        text(
            """
            INSERT INTO user_tables (workspace_id, user_id, name, display_name, icon, color, is_system)
            VALUES (:ws_id, :uid, :name, :display_name, :icon, :color, FALSE)
            RETURNING id, name, display_name, icon, color, row_count, is_system
            """
        ),
        {
            "ws_id": workspace_id,
            "uid": user_id,
            "name": req.name,
            "display_name": req.display_name,
            "icon": req.icon,
            "color": req.color,
        },
    )
    row = result.fetchone()
    await db.commit()
    await update_schema_cache(workspace_id, user_id, db)
    return {
        "id": str(row[0]),
        "name": row[1],
        "display_name": row[2],
        "icon": row[3],
        "color": row[4],
        "row_count": row[5],
        "is_system": row[6],
        "columns": [],
    }


@router.patch("/{table_id}")
async def update_table(
    table_id: str,
    req: UpdateTableRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    await set_rls_context(user_id, db)
    await verify_table_ownership(table_id, user_id, db)

    updates = []
    params: Dict[str, Any] = {"tid": table_id}
    if req.display_name is not None:
        updates.append("display_name = :display_name")
        params["display_name"] = req.display_name
    if req.icon is not None:
        updates.append("icon = :icon")
        params["icon"] = req.icon
    if req.color is not None:
        updates.append("color = :color")
        params["color"] = req.color

    if updates:
        await db.execute(
            text(f"UPDATE user_tables SET {', '.join(updates)}, updated_at = NOW() WHERE id = :tid"),
            params,
        )
        await db.commit()
        await update_schema_cache((await verify_table_ownership(table_id, user_id, db))["workspace_id"], user_id, db)

    return {"message": "Tablo guncellendi."}


@router.delete("/{table_id}")
async def delete_table(
    table_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    await set_rls_context(user_id, db)
    table = await verify_table_ownership(table_id, user_id, db)
    if table["is_system"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sistem tablolari silinemez.",
        )

    count_result = await db.execute(
        text("SELECT COUNT(*) FROM user_rows WHERE table_id = :tid"),
        {"tid": table_id},
    )
    deleted_rows = int(count_result.scalar() or 0)
    await db.execute(
        text("DELETE FROM user_tables WHERE id = :tid AND user_id = :uid"),
        {"tid": table_id, "uid": user_id},
    )
    await db.commit()
    await update_schema_cache(table["workspace_id"], user_id, db)
    return {"message": "Tablo silindi.", "deleted_rows": deleted_rows}


@router.post("/{table_id}/columns", status_code=status.HTTP_201_CREATED)
async def add_column(
    table_id: str,
    req: CreateColumnRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    await set_rls_context(user_id, db)
    table = await verify_table_ownership(table_id, user_id, db)
    pos_result = await db.execute(
        text("SELECT COALESCE(MAX(position), -1) FROM user_columns WHERE table_id = :tid"),
        {"tid": table_id},
    )
    next_pos = int(pos_result.scalar() or -1) + 1

    result = await db.execute(
        text(
            """
            INSERT INTO user_columns
            (table_id, workspace_id, user_id, name, display_name, data_type,
             is_required, is_primary, options, position, default_value)
            VALUES
            (:table_id, :ws_id, :uid, :name, :display_name, :data_type,
             :is_required, FALSE, :options, :position, :default_value)
            RETURNING id, name, display_name, data_type, is_required, is_primary, position, options, is_hidden
            """
        ),
        {
            "table_id": table_id,
            "ws_id": table["workspace_id"],
            "uid": user_id,
            "name": req.name,
            "display_name": req.display_name,
            "data_type": req.data_type,
            "is_required": req.is_required,
            "options": json.dumps(req.options) if req.options else None,
            "position": next_pos,
            "default_value": req.default_value,
        },
    )
    row = result.fetchone()
    await db.commit()
    await update_schema_cache(table["workspace_id"], user_id, db)
    return {
        "id": str(row[0]),
        "name": row[1],
        "display_name": row[2],
        "data_type": row[3],
        "is_required": row[4],
        "is_primary": row[5],
        "position": row[6],
        "options": normalize_jsonb(row[7]),
        "is_hidden": row[8],
    }


@router.patch("/{table_id}/columns/{col_id}")
async def update_column(
    table_id: str,
    col_id: str,
    req: UpdateColumnRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    await set_rls_context(user_id, db)
    await verify_table_ownership(table_id, user_id, db)

    updates = []
    params: Dict[str, Any] = {"cid": col_id, "uid": user_id}
    if req.display_name is not None:
        updates.append("display_name = :display_name")
        params["display_name"] = req.display_name
    if req.position is not None:
        updates.append("position = :position")
        params["position"] = req.position
    if req.is_required is not None:
        updates.append("is_required = :is_required")
        params["is_required"] = req.is_required
    if req.is_hidden is not None:
        updates.append("is_hidden = :is_hidden")
        params["is_hidden"] = req.is_hidden

    if updates:
        await db.execute(
            text(f"UPDATE user_columns SET {', '.join(updates)} WHERE id = :cid AND user_id = :uid"),
            params,
        )
        await db.commit()
        await update_schema_cache((await verify_table_ownership(table_id, user_id, db))["workspace_id"], user_id, db)

    return {"message": "Kolon guncellendi."}


@router.delete("/{table_id}/columns/{col_id}")
async def delete_column(
    table_id: str,
    col_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    await set_rls_context(user_id, db)
    await verify_table_ownership(table_id, user_id, db)

    col_result = await db.execute(
        text("SELECT name FROM user_columns WHERE id = :cid AND user_id = :uid"),
        {"cid": col_id, "uid": user_id},
    )
    col = col_result.fetchone()
    if not col:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kolon bulunamadi.")

    await db.execute(
        text("UPDATE user_rows SET data = data - :col_name WHERE table_id = :tid"),
        {"col_name": col[0], "tid": table_id},
    )
    await db.execute(
        text("DELETE FROM user_columns WHERE id = :cid AND user_id = :uid"),
        {"cid": col_id, "uid": user_id},
    )
    await db.commit()
    await update_schema_cache((await verify_table_ownership(table_id, user_id, db))["workspace_id"], user_id, db)
    return {"message": "Kolon silindi."}


@router.get("/{table_id}/rows", response_model=RowsListResponse)
async def list_rows(
    table_id: str,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    sort: Optional[str] = None,
    order: str = Query("desc", pattern="^(asc|desc)$"),
    search: Optional[str] = None,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    await set_rls_context(user_id, db)
    await verify_table_ownership(table_id, user_id, db)
    return await fetch_rows_response(table_id, page, limit, sort, order, search, db)


@router.get("/by-name/{table_name}/rows", response_model=RowsListResponse)
async def list_rows_by_name(
    table_name: str,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    sort: Optional[str] = None,
    order: str = Query("desc", pattern="^(asc|desc)$"),
    search: Optional[str] = None,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    await set_rls_context(user_id, db)
    table = await get_table_by_name(table_name, user_id, db)
    return await fetch_rows_response(table["id"], page, limit, sort, order, search, db)


@router.post("/{table_id}/rows", status_code=status.HTTP_201_CREATED, response_model=RowResponse)
async def create_row(
    table_id: str,
    req: CreateRowRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    await set_rls_context(user_id, db)
    table = await verify_table_ownership(table_id, user_id, db)
    data = ledger.public_data(req.data)
    if table["name"] == ledger.MOVEMENT_TABLE:
        data = await ledger.apply(data, str(table["workspace_id"]), user_id, db)
    result = await db.execute(
        text(
            """
            INSERT INTO user_rows (table_id, workspace_id, user_id, data)
            VALUES (:tid, :ws_id, :uid, cast(:data as jsonb))
            RETURNING id, data, created_at, updated_at
            """
        ),
        {
            "tid": table_id,
            "ws_id": table["workspace_id"],
            "uid": user_id,
            "data": json.dumps(data),
        },
    )
    row = result.fetchone()
    await db.commit()
    return RowResponse(
        id=str(row[0]),
        data=row[1] if isinstance(row[1], dict) else json.loads(row[1]),
        created_at=row[2].isoformat(),
        updated_at=row[3].isoformat(),
    )


@router.patch("/{table_id}/rows/{row_id}", response_model=RowResponse)
async def update_row(
    table_id: str,
    row_id: str,
    req: UpdateRowRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    await set_rls_context(user_id, db)
    table = await verify_table_ownership(table_id, user_id, db)
    patch = ledger.public_data(req.data)
    reposted = False
    if table["name"] == ledger.MOVEMENT_TABLE:
        previous = await ledger.locked_row(row_id, table_id, user_id, db)
        if previous is not None:
            patch, reposted = await ledger.repost(previous, patch, str(table["workspace_id"]), user_id, db)
    result = await db.execute(
        text(
            """
            UPDATE user_rows
            SET data = (CASE WHEN CAST(:reposted AS boolean) THEN data - '_islendi' ELSE data END) || cast(:patch as jsonb), updated_at = NOW()
            WHERE id = :rid AND table_id = :tid AND user_id = :uid AND is_deleted = FALSE
            RETURNING id, data, created_at, updated_at
            """
        ),
        {
            "rid": row_id,
            "tid": table_id,
            "uid": user_id,
            "patch": json.dumps(patch),
            "reposted": reposted,
        },
    )
    row = result.fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Satir bulunamadi.")
    await db.commit()
    return RowResponse(
        id=str(row[0]),
        data=row[1] if isinstance(row[1], dict) else json.loads(row[1]),
        created_at=row[2].isoformat(),
        updated_at=row[3].isoformat(),
    )


@router.delete("/{table_id}/rows/{row_id}")
async def delete_row(
    table_id: str,
    row_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    await set_rls_context(user_id, db)
    table = await verify_table_ownership(table_id, user_id, db)
    if table["name"] == ledger.MOVEMENT_TABLE:
        previous = await ledger.locked_row(row_id, table_id, user_id, db)
        if previous is not None:
            await ledger.revert(previous, user_id, db)
    result = await db.execute(
        text(
            """
            UPDATE user_rows
            SET is_deleted = TRUE, updated_at = NOW()
            WHERE id = :rid AND table_id = :tid AND user_id = :uid AND is_deleted = FALSE
            """
        ),
        {"rid": row_id, "tid": table_id, "uid": user_id},
    )
    if result.rowcount == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Satir bulunamadi.")
    await db.commit()
    return {"message": "Satir silindi."}
