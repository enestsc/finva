"""Enable RLS on all user tables + triggers

Revision ID: 002
Revises: 001
Create Date: 2026-05-17
"""

revision = '002'
down_revision = '001'
branch_labels = None
depends_on = None

from alembic import op

# RLS uygulanacak tablolar (user_id kolonuna sahip)
TABLES = [
    'workspaces',
    'user_tables',
    'user_columns',
    'user_rows',
    'agent_logs',
    'approval_requests',
    'notifications',
]


def upgrade() -> None:
    # ─── RLS Context Setter Function ──────────────────────────────────────────
    op.execute("""
        CREATE OR REPLACE FUNCTION set_user_context(p_user_id UUID)
        RETURNS VOID AS $$
        BEGIN
            PERFORM set_config('app.current_user_id', p_user_id::text, TRUE);
        END;
        $$ LANGUAGE plpgsql SECURITY DEFINER;
    """)

    # ─── RLS Enable + Policy ──────────────────────────────────────────────────
    for table in TABLES:
        op.execute(f'ALTER TABLE {table} ENABLE ROW LEVEL SECURITY')
        op.execute(f'ALTER TABLE {table} FORCE ROW LEVEL SECURITY')
        op.execute(f"""
            CREATE POLICY "{table}_owner_policy" ON {table}
            FOR ALL
            USING (user_id = current_setting('app.current_user_id', TRUE)::uuid)
        """)

    # ─── updated_at Trigger Function ──────────────────────────────────────────
    op.execute("""
        CREATE OR REPLACE FUNCTION update_updated_at()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = NOW();
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)

    for table in ['workspaces', 'user_tables', 'user_rows']:
        op.execute(f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON {table}
            FOR EACH ROW EXECUTE FUNCTION update_updated_at();
        """)

    # ─── row_count Cache Trigger ──────────────────────────────────────────────
    op.execute("""
        CREATE OR REPLACE FUNCTION update_row_count()
        RETURNS TRIGGER AS $$
        BEGIN
            IF TG_OP = 'INSERT' THEN
                UPDATE user_tables SET row_count = row_count + 1 WHERE id = NEW.table_id;
            ELSIF TG_OP = 'DELETE' THEN
                UPDATE user_tables SET row_count = row_count - 1 WHERE id = OLD.table_id;
            END IF;
            RETURN NULL;
        END;
        $$ LANGUAGE plpgsql SECURITY DEFINER;
    """)

    op.execute("""
        CREATE TRIGGER trg_user_rows_count
        AFTER INSERT OR DELETE ON user_rows
        FOR EACH ROW EXECUTE FUNCTION update_row_count();
    """)


def downgrade() -> None:
    op.execute('DROP TRIGGER IF EXISTS trg_user_rows_count ON user_rows')
    op.execute('DROP FUNCTION IF EXISTS update_row_count()')

    for table in ['workspaces', 'user_tables', 'user_rows']:
        op.execute(f'DROP TRIGGER IF EXISTS trg_{table}_updated_at ON {table}')
    op.execute('DROP FUNCTION IF EXISTS update_updated_at()')

    for table in TABLES:
        op.execute(f'DROP POLICY IF EXISTS "{table}_owner_policy" ON {table}')
        op.execute(f'ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY')
        op.execute(f'ALTER TABLE {table} DISABLE ROW LEVEL SECURITY')

    op.execute('DROP FUNCTION IF EXISTS set_user_context(UUID)')
