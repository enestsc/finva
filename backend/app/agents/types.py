from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class AgentResult:
    content: str
    sources: List[str]
    tool_name: str
    metadata: Dict[str, Any] = field(default_factory=dict)
