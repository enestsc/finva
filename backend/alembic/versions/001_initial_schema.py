"""Initial schema: users, workspaces, user_tables, user_columns, user_rows

Revision ID: 001
Revises: 
Create Date: 2026-05-17
"""

revision = '001'
down_revision = None
branch_labels = None
depends_on = None

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY


def upgrade() -> None:
    # ─── Extensions ───────────────────────────────────────────────────────────
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')
    op.execute('CREATE EXTENSION IF NOT EXISTS "pgcrypto"')

    # ─── USERS ────────────────────────────────────────────────────────────────
    op.create_table(
        'users',
        sa.Column('id', UUID, primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('email', sa.Text, nullable=False, unique=True),
        sa.Column('full_name', sa.Text),
        sa.Column('avatar_url', sa.Text),
        sa.Column('hashed_password', sa.Text),
        sa.Column('plan', sa.Text, server_default='free'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('last_login_at', sa.TIMESTAMP(timezone=True)),
        sa.Column('is_active', sa.Boolean, server_default='TRUE'),
    )

    # ─── WORKSPACES ───────────────────────────────────────────────────────────
    op.create_table(
        'workspaces',
        sa.Column('id', UUID, primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('user_id', UUID, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.Text, nullable=False, server_default='Ana Çalışma Alanı'),
        sa.Column('category', sa.Text, nullable=False),
        sa.Column('active_modules', ARRAY(sa.Text), server_default='{}'),
        sa.Column('company_name', sa.Text),
        sa.Column('company_sector', sa.Text),
        sa.Column('settings', JSONB, server_default='{}'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
    )
    op.create_check_constraint(
        'chk_workspace_category', 'workspaces',
        "category IN ('bireysel', 'sirket')"
    )

    # ─── USER_TABLES ──────────────────────────────────────────────────────────
    op.create_table(
        'user_tables',
        sa.Column('id', UUID, primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('workspace_id', UUID, sa.ForeignKey('workspaces.id', ondelete='CASCADE'), nullable=False),
        sa.Column('user_id', UUID, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.Text, nullable=False),
        sa.Column('display_name', sa.Text, nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('icon', sa.Text, server_default='📊'),
        sa.Column('color', sa.Text, server_default='#1A56DB'),
        sa.Column('category', sa.Text),
        sa.Column('is_system', sa.Boolean, server_default='FALSE'),
        sa.Column('row_count', sa.Integer, server_default='0'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
    )
    op.create_unique_constraint('uq_table_workspace_name', 'user_tables', ['workspace_id', 'name'])

    # ─── USER_COLUMNS ─────────────────────────────────────────────────────────
    op.create_table(
        'user_columns',
        sa.Column('id', UUID, primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('table_id', UUID, sa.ForeignKey('user_tables.id', ondelete='CASCADE'), nullable=False),
        sa.Column('workspace_id', UUID, sa.ForeignKey('workspaces.id', ondelete='CASCADE'), nullable=False),
        sa.Column('user_id', UUID, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.Text, nullable=False),
        sa.Column('display_name', sa.Text, nullable=False),
        sa.Column('data_type', sa.Text, nullable=False),
        sa.Column('is_required', sa.Boolean, server_default='FALSE'),
        sa.Column('is_primary', sa.Boolean, server_default='FALSE'),
        sa.Column('default_value', sa.Text),
        sa.Column('options', JSONB),
        sa.Column('relation_table', UUID, sa.ForeignKey('user_tables.id')),
        sa.Column('position', sa.Integer, server_default='0'),
        sa.Column('is_hidden', sa.Boolean, server_default='FALSE'),
        sa.Column('format_options', JSONB, server_default='{}'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
    )

    # ─── USER_ROWS ────────────────────────────────────────────────────────────
    op.create_table(
        'user_rows',
        sa.Column('id', UUID, primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('table_id', UUID, sa.ForeignKey('user_tables.id', ondelete='CASCADE'), nullable=False),
        sa.Column('workspace_id', UUID, sa.ForeignKey('workspaces.id', ondelete='CASCADE'), nullable=False),
        sa.Column('user_id', UUID, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('data', JSONB, nullable=False, server_default='{}'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('is_deleted', sa.Boolean, server_default='FALSE'),
    )

    # ─── AGENT_LOGS ───────────────────────────────────────────────────────────
    op.create_table(
        'agent_logs',
        sa.Column('id', UUID, primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('user_id', UUID, sa.ForeignKey('users.id'), nullable=False),
        sa.Column('workspace_id', UUID, sa.ForeignKey('workspaces.id'), nullable=False),
        sa.Column('session_id', UUID, nullable=False),
        sa.Column('role', sa.Text, nullable=False),
        sa.Column('content', sa.Text, nullable=False),
        sa.Column('tool_name', sa.Text),
        sa.Column('tool_input', JSONB),
        sa.Column('tool_output', JSONB),
        sa.Column('model_used', sa.Text),
        sa.Column('tokens_used', sa.Integer),
        sa.Column('latency_ms', sa.Integer),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
    )

    # ─── APPROVAL_REQUESTS ────────────────────────────────────────────────────
    op.create_table(
        'approval_requests',
        sa.Column('id', UUID, primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('user_id', UUID, sa.ForeignKey('users.id'), nullable=False),
        sa.Column('workspace_id', UUID, sa.ForeignKey('workspaces.id'), nullable=False),
        sa.Column('session_id', UUID, nullable=False),
        sa.Column('action', sa.Text, nullable=False),
        sa.Column('table_id', UUID, sa.ForeignKey('user_tables.id')),
        sa.Column('row_id', UUID),
        sa.Column('change_data', JSONB, nullable=False),
        sa.Column('explanation', sa.Text, nullable=False),
        sa.Column('status', sa.Text, server_default='pending'),
        sa.Column('responded_at', sa.TIMESTAMP(timezone=True)),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
    )

    # ─── NOTIFICATIONS ────────────────────────────────────────────────────────
    op.create_table(
        'notifications',
        sa.Column('id', UUID, primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('user_id', UUID, sa.ForeignKey('users.id'), nullable=False),
        sa.Column('workspace_id', UUID, sa.ForeignKey('workspaces.id'), nullable=False),
        sa.Column('type', sa.Text, nullable=False),
        sa.Column('title', sa.Text, nullable=False),
        sa.Column('body', sa.Text, nullable=False),
        sa.Column('priority', sa.Text, server_default='normal'),
        sa.Column('is_read', sa.Boolean, server_default='FALSE'),
        sa.Column('action_url', sa.Text),
        sa.Column('metadata', JSONB, server_default='{}'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('read_at', sa.TIMESTAMP(timezone=True)),
    )

    # ─── ONBOARDING_TEMPLATES ─────────────────────────────────────────────────
    op.create_table(
        'onboarding_templates',
        sa.Column('id', UUID, primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('category', sa.Text, nullable=False),
        sa.Column('module', sa.Text, nullable=False),
        sa.Column('display_name', sa.Text, nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('tables_config', JSONB, nullable=False),
        sa.Column('demo_data', JSONB),
        sa.Column('is_active', sa.Boolean, server_default='TRUE'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
    )


def downgrade() -> None:
    op.drop_table('onboarding_templates')
    op.drop_table('notifications')
    op.drop_table('approval_requests')
    op.drop_table('agent_logs')
    op.drop_table('user_rows')
    op.drop_table('user_columns')
    op.drop_table('user_tables')
    op.drop_table('workspaces')
    op.drop_table('users')
