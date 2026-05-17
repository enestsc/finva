"""Performance indexes for all tables

Revision ID: 003
Revises: 002
Create Date: 2026-05-17
"""

revision = '003'
down_revision = '002'
branch_labels = None
depends_on = None

from alembic import op


def upgrade() -> None:
    # ─── user_rows (en çok sorgulanan tablo) ─────────────────────────────────
    op.execute('CREATE INDEX idx_user_rows_data ON user_rows USING gin(data)')
    op.execute('CREATE INDEX idx_user_rows_table ON user_rows(table_id)')
    op.execute('CREATE INDEX idx_user_rows_workspace ON user_rows(workspace_id)')
    op.execute('CREATE INDEX idx_user_rows_user ON user_rows(user_id)')
    op.execute('CREATE INDEX idx_user_rows_created ON user_rows(created_at DESC)')
    op.execute('CREATE INDEX idx_user_rows_not_deleted ON user_rows(table_id) WHERE is_deleted = FALSE')

    # ─── user_tables ──────────────────────────────────────────────────────────
    op.execute('CREATE INDEX idx_user_tables_workspace ON user_tables(workspace_id)')
    op.execute('CREATE INDEX idx_user_tables_user ON user_tables(user_id)')

    # ─── user_columns ─────────────────────────────────────────────────────────
    op.execute('CREATE INDEX idx_user_columns_table ON user_columns(table_id)')

    # ─── agent_logs ───────────────────────────────────────────────────────────
    op.execute('CREATE INDEX idx_agent_logs_session ON agent_logs(session_id)')
    op.execute('CREATE INDEX idx_agent_logs_user ON agent_logs(user_id, created_at DESC)')

    # ─── notifications ────────────────────────────────────────────────────────
    op.execute('CREATE INDEX idx_notifications_unread ON notifications(user_id) WHERE is_read = FALSE')
    op.execute('CREATE INDEX idx_notifications_created ON notifications(created_at DESC)')

    # ─── approval_requests ────────────────────────────────────────────────────
    op.execute("CREATE INDEX idx_approvals_pending ON approval_requests(user_id) WHERE status = 'pending'")

    # ─── workspaces ───────────────────────────────────────────────────────────
    op.execute('CREATE INDEX idx_workspaces_user ON workspaces(user_id)')


def downgrade() -> None:
    op.execute('DROP INDEX IF EXISTS idx_user_rows_data')
    op.execute('DROP INDEX IF EXISTS idx_user_rows_table')
    op.execute('DROP INDEX IF EXISTS idx_user_rows_workspace')
    op.execute('DROP INDEX IF EXISTS idx_user_rows_user')
    op.execute('DROP INDEX IF EXISTS idx_user_rows_created')
    op.execute('DROP INDEX IF EXISTS idx_user_rows_not_deleted')
    op.execute('DROP INDEX IF EXISTS idx_user_tables_workspace')
    op.execute('DROP INDEX IF EXISTS idx_user_tables_user')
    op.execute('DROP INDEX IF EXISTS idx_user_columns_table')
    op.execute('DROP INDEX IF EXISTS idx_agent_logs_session')
    op.execute('DROP INDEX IF EXISTS idx_agent_logs_user')
    op.execute('DROP INDEX IF EXISTS idx_notifications_unread')
    op.execute('DROP INDEX IF EXISTS idx_notifications_created')
    op.execute('DROP INDEX IF EXISTS idx_approvals_pending')
    op.execute('DROP INDEX IF EXISTS idx_workspaces_user')
