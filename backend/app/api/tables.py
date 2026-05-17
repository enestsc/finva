"""
Dinamik Tablo API Endpoint'leri
--------------------------------
GET    /api/tables                          → Workspace tablolarını listele
POST   /api/tables                          → Yeni tablo oluştur
PATCH  /api/tables/{table_id}               → Tablo güncelle
DELETE /api/tables/{table_id}               → Tablo sil
POST   /api/tables/{table_id}/columns       → Kolon ekle
PATCH  /api/tables/{table_id}/columns/{col_id} → Kolon güncelle
DELETE /api/tables/{table_id}/columns/{col_id} → Kolon sil
GET    /api/tables/{table_id}/rows          → Satırları listele
POST   /api/tables/{table_id}/rows          → Satır ekle
PATCH  /api/tables/{table_id}/rows/{row_id} → Satır güncelle
DELETE /api/tables/{table_id}/rows/{row_id} → Satır sil
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from pydantic import BaseModel
from typing import Any, Dict, List, Optional
import uuid
import json

from app.core.database import get_db
from app.middleware.rls import get_current_user_id, set_rls_context

router = APIRouter()


# ─── Pydantic Şemaları ────────────────────────────────────────────────────────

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


class TableResponse(BaseModel):
    id: str
    name: str
    display_name: str
    icon: str
    color: str
    row_count: int
    is_system: bool
    columns: List[ColumnResponse] = []

    class Config:
        from_attributes = True


class CreateTableRequest(BaseModel):
    name: str
    display_name: str
    icon: str = "📊"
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


# ─── Yardımcı Fonksiyonlar ────────────────────────────────────────────────────

async def get_workspace_id(user_id: str, db: AsyncSession) -> str:
    """Kullanıcının workspace_id'sini döner."""
    result = await db.execute(
        text("SELECT id FROM workspaces WHERE user_id = :uid LIMIT 1"),
        {"uid": user_id}
    )
    row = result.fetchone()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Çalışma alanı bulunamadı. Lütfen önce onboarding'i tamamlayın."
        )
    return str(row[0])


async def verify_table_ownership(table_id: str, user_id: str, db: AsyncSession) -> dict:
    """Tablonun bu kullanıcıya ait olduğunu doğrular."""
    result = await db.execute(
        text("SELECT id, name, display_name, icon, color, row_count, is_system, workspace_id "
             "FROM user_tables WHERE id = :tid AND user_id = :uid"),
        {"tid": table_id, "uid": user_id}
    )
    row = result.fetchone()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tablo bulunamadı."
        )
    return {"id": str(row[0]), "name": row[1], "display_name": row[2],
            "icon": row[3], "color": row[4], "row_count": row[5],
            "is_system": row[6], "workspace_id": str(row[7])}


# ─── Tablo Endpoint'leri ──────────────────────────────────────────────────────

@router.get("", response_model=Dict[str, Any])
async def list_tables(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Workspace'deki tüm tabloları kolonlarıyla birlikte listeler."""
    await set_rls_context(user_id, db)

    # Tabloları getir
    tables_result = await db.execute(
        text("""
            SELECT id, name, display_name, icon, color, row_count, is_system
            FROM user_tables
            WHERE user_id = :uid
            ORDER BY created_at ASC
        """),
        {"uid": user_id}
    )
    tables = tables_result.fetchall()

    result = []
    for t in tables:
        table_id = str(t[0])

        # Kolonları getir
        cols_result = await db.execute(
            text("""
                SELECT id, name, display_name, data_type, is_required, is_primary,
                       position, options, is_hidden
                FROM user_columns
                WHERE table_id = :tid AND user_id = :uid
                ORDER BY position ASC
            """),
            {"tid": table_id, "uid": user_id}
        )
        cols = cols_result.fetchall()
        columns = [
            {
                "id": str(c[0]),
                "name": c[1],
                "display_name": c[2],
                "data_type": c[3],
                "is_required": c[4],
                "is_primary": c[5],
                "position": c[6],
                # asyncpg jsonb'yi zaten list'e çeviriyor, json.loads() gerekmez
                "options": c[7] if isinstance(c[7], (list, dict)) else (
                    json.loads(c[7]) if c[7] and isinstance(c[7], str) else None
                ),
                "is_hidden": c[8],
            }
            for c in cols
        ]

        result.append({
            "id": table_id,
            "name": t[1],
            "display_name": t[2],
            "icon": t[3],
            "color": t[4],
            "row_count": t[5],
            "is_system": t[6],
            "columns": columns,
        })

    return {"tables": result}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_table(
    req: CreateTableRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Yeni tablo oluşturur."""
    await set_rls_context(user_id, db)
    workspace_id = await get_workspace_id(user_id, db)

    result = await db.execute(
        text("""
            INSERT INTO user_tables (workspace_id, user_id, name, display_name, icon, color, is_system)
            VALUES (:ws_id, :uid, :name, :display_name, :icon, :color, FALSE)
            RETURNING id, name, display_name, icon, color, row_count, is_system
        """),
        {
            "ws_id": workspace_id,
            "uid": user_id,
            "name": req.name,
            "display_name": req.display_name,
            "icon": req.icon,
            "color": req.color,
        }
    )
    row = result.fetchone()
    await db.commit()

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
    """Tablo meta verilerini günceller."""
    await set_rls_context(user_id, db)
    table = await verify_table_ownership(table_id, user_id, db)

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
            params
        )
        await db.commit()

    return {"message": "Tablo güncellendi."}


@router.delete("/{table_id}")
async def delete_table(
    table_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Tabloyu ve tüm verilerini siler."""
    await set_rls_context(user_id, db)
    table = await verify_table_ownership(table_id, user_id, db)

    if table["is_system"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sistem tabloları silinemez."
        )

    # Satır sayısını al
    count_result = await db.execute(
        text("SELECT COUNT(*) FROM user_rows WHERE table_id = :tid"),
        {"tid": table_id}
    )
    deleted_rows = count_result.scalar()

    await db.execute(
        text("DELETE FROM user_tables WHERE id = :tid AND user_id = :uid"),
        {"tid": table_id, "uid": user_id}
    )
    await db.commit()

    return {"message": "Tablo silindi.", "deleted_rows": deleted_rows}


# ─── Kolon Endpoint'leri ─────────────────────────────────────────────────────

@router.post("/{table_id}/columns", status_code=status.HTTP_201_CREATED)
async def add_column(
    table_id: str,
    req: CreateColumnRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Tabloya yeni kolon ekler."""
    await set_rls_context(user_id, db)
    table = await verify_table_ownership(table_id, user_id, db)

    # Mevcut maksimum pozisyon
    pos_result = await db.execute(
        text("SELECT COALESCE(MAX(position), -1) FROM user_columns WHERE table_id = :tid"),
        {"tid": table_id}
    )
    next_pos = pos_result.scalar() + 1

    result = await db.execute(
        text("""
            INSERT INTO user_columns
            (table_id, workspace_id, user_id, name, display_name, data_type,
             is_required, is_primary, options, position, default_value)
            VALUES
            (:table_id, :ws_id, :uid, :name, :display_name, :data_type,
             :is_required, FALSE, :options, :position, :default_value)
            RETURNING id, name, display_name, data_type, is_required, is_primary, position, options, is_hidden
        """),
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
        }
    )
    row = result.fetchone()
    await db.commit()

    return {
        "id": str(row[0]),
        "name": row[1],
        "display_name": row[2],
        "data_type": row[3],
        "is_required": row[4],
        "is_primary": row[5],
        "position": row[6],
        "options": row[7] if isinstance(row[7], (list, dict)) else (
            json.loads(row[7]) if row[7] and isinstance(row[7], str) else None
        ),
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
    """Kolon meta verilerini günceller."""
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
            params
        )
        await db.commit()

    return {"message": "Kolon güncellendi."}


@router.delete("/{table_id}/columns/{col_id}")
async def delete_column(
    table_id: str,
    col_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Kolonu siler (ilgili satır verisini JSONB'dan da temizler)."""
    await set_rls_context(user_id, db)
    await verify_table_ownership(table_id, user_id, db)

    # Kolon adını bul
    col_result = await db.execute(
        text("SELECT name FROM user_columns WHERE id = :cid AND user_id = :uid"),
        {"cid": col_id, "uid": user_id}
    )
    col = col_result.fetchone()
    if not col:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kolon bulunamadı.")

    col_name = col[0]

    # Satır verilerinden bu kolonu sil
    await db.execute(
        text("UPDATE user_rows SET data = data - :col_name WHERE table_id = :tid"),
        {"col_name": col_name, "tid": table_id}
    )

    # Kolonu sil
    await db.execute(
        text("DELETE FROM user_columns WHERE id = :cid AND user_id = :uid"),
        {"cid": col_id, "uid": user_id}
    )
    await db.commit()

    return {"message": "Kolon silindi."}


# ─── Satır Endpoint'leri ─────────────────────────────────────────────────────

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
    """Tablonun satırlarını sayfalı olarak döner."""
    await set_rls_context(user_id, db)
    await verify_table_ownership(table_id, user_id, db)

    offset = (page - 1) * limit

    # Toplam satır sayısı
    count_result = await db.execute(
        text("SELECT COUNT(*) FROM user_rows WHERE table_id = :tid AND is_deleted = FALSE"),
        {"tid": table_id}
    )
    total = count_result.scalar()

    # Sıralama
    if sort:
        order_clause = f"data->>'{sort}' {order.upper()}"
    else:
        order_clause = f"created_at {order.upper()}"

    # Arama
    where_extra = ""
    params: Dict[str, Any] = {"tid": table_id, "limit": limit, "offset": offset}
    if search:
        where_extra = "AND data::text ILIKE :search"
        params["search"] = f"%{search}%"

    rows_result = await db.execute(
        text(f"""
            SELECT id, data, created_at, updated_at
            FROM user_rows
            WHERE table_id = :tid AND is_deleted = FALSE
            {where_extra}
            ORDER BY {order_clause}
            LIMIT :limit OFFSET :offset
        """),
        params
    )
    rows = rows_result.fetchall()

    return RowsListResponse(
        rows=[
            RowResponse(
                id=str(r[0]),
                data=r[1] if isinstance(r[1], dict) else json.loads(r[1]),
                created_at=r[2].isoformat() if r[2] else "",
                updated_at=r[3].isoformat() if r[3] else "",
            )
            for r in rows
        ],
        total=total,
        page=page,
        pages=max(1, -(-total // limit)),  # ceiling division
    )


@router.post("/{table_id}/rows", status_code=status.HTTP_201_CREATED)
async def create_row(
    table_id: str,
    req: CreateRowRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Tabloya yeni satır ekler."""
    await set_rls_context(user_id, db)
    table = await verify_table_ownership(table_id, user_id, db)

    result = await db.execute(
        text("""
            INSERT INTO user_rows (table_id, workspace_id, user_id, data, created_by)
            VALUES (:tid, :ws_id, :uid, cast(:data as jsonb), :uid)
            RETURNING id, data, created_at, updated_at
        """),
        {
            "tid": table_id,
            "ws_id": table["workspace_id"],
            "uid": user_id,
            "data": json.dumps(req.data),
        }
    )
    row = result.fetchone()
    await db.commit()

    return RowResponse(
        id=str(row[0]),
        data=row[1] if isinstance(row[1], dict) else json.loads(row[1]),
        created_at=row[2].isoformat(),
        updated_at=row[3].isoformat(),
    )


@router.patch("/{table_id}/rows/{row_id}")
async def update_row(
    table_id: str,
    row_id: str,
    req: UpdateRowRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Satır verisini günceller (patch — sadece gönderilen alanlar)."""
    await set_rls_context(user_id, db)
    await verify_table_ownership(table_id, user_id, db)

    result = await db.execute(
        text("""
            UPDATE user_rows
            SET data = data || cast(:patch as jsonb), updated_at = NOW()
            WHERE id = :rid AND table_id = :tid AND user_id = :uid AND is_deleted = FALSE
            RETURNING id, data, created_at, updated_at
        """),
        {
            "rid": row_id,
            "tid": table_id,
            "uid": user_id,
            "patch": json.dumps(req.data),
        }
    )
    row = result.fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Satır bulunamadı.")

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
    """Satırı soft-delete yapar."""
    await set_rls_context(user_id, db)
    await verify_table_ownership(table_id, user_id, db)

    result = await db.execute(
        text("""
            UPDATE user_rows SET is_deleted = TRUE, updated_at = NOW()
            WHERE id = :rid AND table_id = :tid AND user_id = :uid
        """),
        {"rid": row_id, "tid": table_id, "uid": user_id}
    )
    if result.rowcount == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Satır bulunamadı.")

    await db.commit()
    return {"message": "Satır silindi."}
