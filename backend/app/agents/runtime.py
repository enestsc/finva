"""
Phase 3 runtime wrapper.

Gercek orchestrator mantigi LangGraph graph'inde calisir.
Bu modul websocket katmani icin stabil bir giris yuzeyi sunar.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.graph import run_agent_graph
from app.agents.types import AgentResult


async def generate_agent_reply(
    message: str,
    workspace_id: str,
    user_id: str,
    db: AsyncSession,
    history: Optional[List[Dict[str, Any]]] = None,
) -> AgentResult:
    return await run_agent_graph(
        message=message,
        workspace_id=workspace_id,
        user_id=user_id,
        db=db,
        history=history or [],
    )
