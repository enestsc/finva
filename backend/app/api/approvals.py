"""
Approval endpoints.

Phase 2 icin write akislarini kontrollu hale getirir.
"""

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.middleware.rls import get_current_user_id, set_rls_context
from app.services import ledger

router = APIRouter()


class ApprovalCreateRequest(BaseModel):
    action: Literal["UPDATE", "DELETE"]
    table_id: str
    row_id: str
    change_data: Dict[str, Any] = Field(default_factory=dict)
    explanation: str


class ApprovalRespondRequest(BaseModel):
    approved: bool


async def verify_table(table_id: str, user_id: str, db: AsyncSession) -> Dict[str, Any]:
    result = await db.execute(
        text(
            """
            SELECT id, workspace_id, display_name
            FROM user_tables
            WHERE id = :tid AND user_id = :uid
            LIMIT 1
            """
        ),
        {"tid": table_id, "uid": user_id},
    )
    row = result.fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tablo bulunamadi.")
    return {"id": str(row[0]), "workspace_id": str(row[1]), "display_name": row[2]}


async def get_row_preview(table_id: str, row_id: str, user_id: str, db: AsyncSession) -> Dict[str, Any]:
    result = await db.execute(
        text(
            """
            SELECT data
            FROM user_rows
            WHERE id = :rid AND table_id = :tid AND user_id = :uid AND is_deleted = FALSE
            LIMIT 1
            """
        ),
        {"rid": row_id, "tid": table_id, "uid": user_id},
    )
    row = result.fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Satir bulunamadi.")
    return row[0] if isinstance(row[0], dict) else json.loads(row[0])


@router.get("")
async def list_approvals(
    status_filter: Optional[str] = None,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    await set_rls_context(user_id, db)
    params: Dict[str, Any] = {"uid": user_id}
    where_extra = ""
    if status_filter:
        where_extra = "AND ar.status = :status"
        params["status"] = status_filter

    result = await db.execute(
        text(
            f"""
            SELECT ar.id, ar.action, ar.table_id, ar.row_id, ar.change_data, ar.explanation,
                   ar.status, ar.created_at, ar.responded_at, ut.display_name
            FROM approval_requests ar
            LEFT JOIN user_tables ut ON ut.id = ar.table_id
            WHERE ar.user_id = :uid
            {where_extra}
            ORDER BY ar.created_at DESC
            """
        ),
        params,
    )
    approvals = []
    for row in result.fetchall():
        approvals.append(
            {
                "id": str(row[0]),
                "action": row[1],
                "table_id": str(row[2]) if row[2] else None,
                "row_id": str(row[3]) if row[3] else None,
                "change_data": row[4] if isinstance(row[4], dict) else json.loads(row[4]),
                "explanation": row[5],
                "status": row[6],
                "created_at": row[7].isoformat() if row[7] else "",
                "responded_at": row[8].isoformat() if row[8] else None,
                "table_display_name": row[9],
            }
        )
    return {"approvals": approvals}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_approval(
    req: ApprovalCreateRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    await set_rls_context(user_id, db)
    table = await verify_table(req.table_id, user_id, db)
    row_preview = await get_row_preview(req.table_id, req.row_id, user_id, db)

    result = await db.execute(
        text(
            """
            INSERT INTO approval_requests
            (user_id, workspace_id, session_id, action, table_id, row_id, change_data, explanation, status)
            VALUES
            (:uid, :ws_id, :session_id, :action, :table_id, :row_id, cast(:change_data as jsonb), :explanation, 'pending')
            RETURNING id, created_at
            """
        ),
        {
            "uid": user_id,
            "ws_id": table["workspace_id"],
            "session_id": str(uuid.uuid4()),
            "action": req.action,
            "table_id": req.table_id,
            "row_id": req.row_id,
            "change_data": json.dumps(req.change_data),
            "explanation": req.explanation,
        },
    )
    row = result.fetchone()
    await db.commit()
    return {
        "approval_id": str(row[0]),
        "status": "pending",
        "created_at": row[1].isoformat() if row[1] else "",
        "row_preview": row_preview,
        "change_data": req.change_data,
        "table_display_name": table["display_name"],
        "explanation": req.explanation,
    }


@router.post("/{approval_id}/respond")
async def respond_approval(
    approval_id: str,
    req: ApprovalRespondRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    await set_rls_context(user_id, db)
    approval_result = await db.execute(
        text(
            """
            SELECT id, action, table_id, row_id, change_data, explanation, status
            FROM approval_requests
            WHERE id = :aid AND user_id = :uid
            LIMIT 1
            FOR UPDATE
            """
        ),
        {"aid": approval_id, "uid": user_id},
    )
    approval = approval_result.fetchone()
    if not approval:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Onay kaydi bulunamadi.")
    if approval[6] != "pending":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Bu onay daha once cevaplanmis.")

    if req.approved:
        previous = None
        table_row = (
            await db.execute(
                text("SELECT name, workspace_id FROM user_tables WHERE id = :tid AND user_id = :uid"),
                {"tid": str(approval[2]), "uid": user_id},
            )
        ).fetchone()
        table_name = table_row[0] if table_row else None
        if table_name == ledger.MOVEMENT_TABLE:
            previous = await ledger.locked_row(str(approval[3]), str(approval[2]), user_id, db)
        change = approval[4] if isinstance(approval[4], dict) else json.loads(approval[4])
        change = ledger.public_data(change)
        reposted = False
        if previous is not None:
            if approval[1] == "UPDATE":
                change, reposted = await ledger.repost(previous, change, str(table_row[1]), user_id, db)
            else:
                await ledger.revert(previous, user_id, db)
        if approval[1] == "UPDATE":
            row_result = await db.execute(
                text(
                    """
                    UPDATE user_rows
                    SET data = (CASE WHEN CAST(:reposted AS boolean) THEN data - '_islendi' ELSE data END) || cast(:patch as jsonb), updated_at = NOW()
                    WHERE id = :rid AND table_id = :tid AND user_id = :uid AND is_deleted = FALSE
                    RETURNING id
                    """
                ),
                {
                    "rid": str(approval[3]),
                    "tid": str(approval[2]),
                    "uid": user_id,
                    "patch": json.dumps(change),
                    "reposted": reposted,
                },
            )
            if not row_result.fetchone():
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guncellenecek satir bulunamadi.")
        elif approval[1] == "DELETE":
            delete_result = await db.execute(
                text(
                    """
                    UPDATE user_rows
                    SET is_deleted = TRUE, updated_at = NOW()
                    WHERE id = :rid AND table_id = :tid AND user_id = :uid AND is_deleted = FALSE
                    """
                ),
                {"rid": str(approval[3]), "tid": str(approval[2]), "uid": user_id},
            )
            if delete_result.rowcount == 0:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Silinecek satir bulunamadi.")

    await db.execute(
        text(
            """
            UPDATE approval_requests
            SET status = :status, responded_at = :responded_at
            WHERE id = :aid AND user_id = :uid
            """
        ),
        {
            "status": "approved" if req.approved else "rejected",
            "responded_at": datetime.now(timezone.utc),
            "aid": approval_id,
            "uid": user_id,
        },
    )
    await db.commit()

    return {
        "approval_id": approval_id,
        "approved": req.approved,
        "status": "approved" if req.approved else "rejected",
        "message": "Islem uygulandi." if req.approved else "Islem iptal edildi.",
    }
