"""
SQLAlchemy Workspace modeli
"""

import uuid
from sqlalchemy import Boolean, Text, Integer, TIMESTAMP, ForeignKey, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.sql import text
from app.core.database import Base
from datetime import datetime
from typing import Optional, List


class Workspace(Base):
    __tablename__ = "workspaces"
    __table_args__ = (
        CheckConstraint("category IN ('bireysel', 'sirket')", name="chk_workspace_category"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("uuid_generate_v4()"),
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(Text, nullable=False, server_default="Ana Çalışma Alanı")
    category: Mapped[str] = mapped_column(Text, nullable=False)
    active_modules: Mapped[List[str]] = mapped_column(ARRAY(Text), server_default="{}")
    company_name: Mapped[Optional[str]] = mapped_column(Text)
    company_sector: Mapped[Optional[str]] = mapped_column(Text)
    settings: Mapped[dict] = mapped_column(JSONB, server_default="{}")
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), server_default=text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), server_default=text("NOW()")
    )
