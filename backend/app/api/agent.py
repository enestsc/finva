"""
Phase 3 ilk dilim WebSocket agent endpoint'i.
"""

from __future__ import annotations

import json
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from urllib.parse import parse_qs

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import text

from app.agents.runtime import generate_agent_reply
from app.core.database import AsyncSessionLocal, set_rls_context
from app.middleware.rate_limit import RateLimitMiddleware, get_redis
from app.security.auth import verify_token

router = APIRouter()

SESSION_HISTORY: dict[str, list[dict[str, Any]]] = defaultdict(list)


def forget_user(user_id: str) -> None:
    """Hesap silinince bellekteki sohbet gecmisi de silinir."""
    for key in [k for k in SESSION_HISTORY if k.startswith(f"{user_id}:")]:
        SESSION_HISTORY.pop(key, None)


def extract_cookie_token(cookie_header: Optional[str]) -> Optional[str]:
    if not cookie_header:
        return None
    cookies = {}
    for chunk in cookie_header.split(";"):
        if "=" not in chunk:
            continue
        key, value = chunk.strip().split("=", 1)
        cookies[key] = value
    return cookies.get("access_token")


def extract_query_param(websocket: WebSocket, key: str) -> Optional[str]:
    query = parse_qs(websocket.scope.get("query_string", b"").decode())
    values = query.get(key)
    return values[0] if values else None


async def safe_send_json(websocket: WebSocket, payload: Dict[str, Any]) -> bool:
    try:
        await websocket.send_json(payload)
        return True
    except WebSocketDisconnect:
        return False


async def log_agent_event(
    user_id: str,
    workspace_id: str,
    session_id: str,
    role: str,
    content: str,
    tool_name: Optional[str] = None,
    tool_output: Optional[Dict[str, Any]] = None,
) -> None:
    async with AsyncSessionLocal() as db:
        await set_rls_context(user_id, db)
        await db.execute(
            text(
                """
                INSERT INTO agent_logs
                (user_id, workspace_id, session_id, role, content, tool_name, tool_output, created_at)
                VALUES
                (:user_id, :workspace_id, :session_id, :role, :content, :tool_name, cast(:tool_output as jsonb), :created_at)
                """
            ),
            {
                "user_id": user_id,
                "workspace_id": workspace_id,
                "session_id": session_id,
                "role": role,
                "content": content,
                "tool_name": tool_name,
                "tool_output": json.dumps(tool_output or {}),
                "created_at": datetime.now(timezone.utc),
            },
        )
        await db.commit()


async def validate_workspace(workspace_id: str, user_id: str) -> bool:
    async with AsyncSessionLocal() as db:
        await set_rls_context(user_id, db)
        result = await db.execute(
            text(
                """
                SELECT id
                FROM workspaces
                WHERE id = :workspace_id AND user_id = :user_id
                LIMIT 1
                """
            ),
            {"workspace_id": workspace_id, "user_id": user_id},
        )
        return result.fetchone() is not None


async def allow_agent_query(user_id: str) -> bool:
    """HTTP middleware WebSocket'i gormez; sinir burada uygulanir."""
    try:
        redis = await get_redis()
        key = f"rl:agent:user:{user_id}"
        count = await redis.incr(key)
        if count == 1:
            await redis.expire(key, RateLimitMiddleware.WINDOW)
        return count <= RateLimitMiddleware.AGENT_LIMIT
    except Exception:  # Redis yoksa sohbet calismaya devam eder
        return True


@router.websocket("/agent/{workspace_id}")
async def agent_socket(websocket: WebSocket, workspace_id: str) -> None:
    token = extract_query_param(websocket, "token") or extract_cookie_token(websocket.headers.get("cookie"))
    if not token:
        await websocket.close(code=4401, reason="Unauthorized")
        return

    try:
        payload = verify_token(token)
        user_id = payload["sub"]
    except Exception:
        await websocket.close(code=4401, reason="Unauthorized")
        return

    if not await validate_workspace(workspace_id, user_id):
        await websocket.close(code=4403, reason="Workspace access denied")
        return

    session_id = extract_query_param(websocket, "session_id") or str(uuid.uuid4())
    history_key = f"{user_id}:{session_id}"  # oturum kimligi tek basina yetki degil
    await websocket.accept()
    sent = await safe_send_json(
        websocket,
        {
            "type": "connected",
            "session_id": session_id,
            "history": SESSION_HISTORY.get(history_key, []),
        },
    )
    if not sent:
        return

    try:
        while True:
            payload = await websocket.receive_json()
            message_type = payload.get("type")
            if message_type == "ping":
                sent = await safe_send_json(websocket, {"type": "pong"})
                if not sent:
                    return
                continue

            if message_type != "query":
                sent = await safe_send_json(websocket, {"type": "error", "message": "Bilinmeyen mesaj tipi."})
                if not sent:
                    return
                continue

            content = str(payload.get("content", "") or "").strip()
            if not content:
                continue
            if not await allow_agent_query(user_id):
                await safe_send_json(websocket, {"type": "error", "message": "Cok fazla soru gonderildi. Bir dakika bekleyin."})
                continue

            user_event = {
                "id": str(uuid.uuid4()),
                "role": "user",
                "content": content,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            SESSION_HISTORY[history_key].append(user_event)
            await log_agent_event(user_id, workspace_id, session_id, "user", content)

            sent = await safe_send_json(
                websocket,
                {
                    "type": "tool_status",
                    "tool_name": "orchestrator",
                    "message": "Soru analiz ediliyor...",
                },
            )
            if not sent:
                return

            async with AsyncSessionLocal() as db:
                await set_rls_context(user_id, db)
                result = await generate_agent_reply(
                    content,
                    workspace_id,
                    user_id,
                    db,
                    history=SESSION_HISTORY.get(history_key, []),
                )

            assistant_event = {
                "id": str(uuid.uuid4()),
                "role": "assistant",
                "content": result.content,
                "tool_name": result.tool_name,
                "sources": result.sources,
                "metadata": result.metadata,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            SESSION_HISTORY[history_key].append(assistant_event)
            await log_agent_event(
                user_id,
                workspace_id,
                session_id,
                "assistant",
                result.content,
                result.tool_name,
                {"sources": result.sources, "metadata": result.metadata},
            )
            sent = await safe_send_json(websocket, {"type": "assistant_message", **assistant_event})
            if not sent:
                return
    except WebSocketDisconnect:
        return
