"""
Phase 3 ilk dilim WebSocket agent endpoint'i.
"""

from __future__ import annotations

import json
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import text

from app.agents.runtime import generate_agent_reply
from app.core.database import AsyncSessionLocal
from app.security.auth import verify_token

router = APIRouter()

SESSION_HISTORY: dict[str, list[dict[str, Any]]] = defaultdict(list)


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
        await db.execute(
            text("SELECT set_user_context(:user_id)"),
            {"user_id": user_id},
        )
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
        await db.execute(text("SELECT set_user_context(:user_id)"), {"user_id": user_id})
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
    await websocket.accept()
    sent = await safe_send_json(
        websocket,
        {
            "type": "connected",
            "session_id": session_id,
            "history": SESSION_HISTORY.get(session_id, []),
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

            user_event = {
                "id": str(uuid.uuid4()),
                "role": "user",
                "content": content,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            SESSION_HISTORY[session_id].append(user_event)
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
                result = await generate_agent_reply(
                    content,
                    workspace_id,
                    user_id,
                    db,
                    history=SESSION_HISTORY.get(session_id, []),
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
            SESSION_HISTORY[session_id].append(assistant_event)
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
