"""RLS policies safe for a non-superuser app role

Revision ID: 004
Revises: 003
"""

from alembic import op

revision = "004"
down_revision = "003"
branch_labels = None
depends_on = None

TABLES = [
    "workspaces",
    "user_tables",
    "user_columns",
    "user_rows",
    "agent_logs",
    "approval_requests",
    "notifications",
]

# Havuzdaki baglantida transaction-local ayar '' olarak kalir; ''::uuid hata verir.
CURRENT_USER_ID = "NULLIF(current_setting('app.current_user_id', TRUE), '')::uuid"


def _policies(expression: str) -> None:
    for table in TABLES:
        op.execute(f'DROP POLICY IF EXISTS "{table}_owner_policy" ON {table}')
        op.execute(
            f'CREATE POLICY "{table}_owner_policy" ON {table} FOR ALL USING (user_id = {expression})'
        )


def upgrade() -> None:
    _policies(CURRENT_USER_ID)
    # Zamanlanmis gorevler tum calisma alanlarini listelemek zorunda (yalniz kimlikler).
    op.execute(
        """
        CREATE OR REPLACE FUNCTION list_workspaces_for_jobs()
        RETURNS TABLE (id uuid, user_id uuid, category text)
        LANGUAGE sql SECURITY DEFINER SET search_path = public AS
        $$ SELECT w.id, w.user_id, w.category::text FROM workspaces w ORDER BY w.created_at $$;
        """
    )


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS list_workspaces_for_jobs()")
    _policies("current_setting('app.current_user_id', TRUE)::uuid")
