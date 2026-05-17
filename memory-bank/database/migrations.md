# Finva — Alembic Migration Sistemi

---

## Alembic Kurulumu

```
backend/
└── alembic/
    ├── env.py              ← SQLAlchemy bağlantısı burada
    ├── script.py.mako      ← Migration şablonu
    └── versions/
        ├── 001_initial_schema.py
        ├── 002_rls_policies.py
        ├── 003_onboarding_templates.py
        └── 004_indexes.py
```

---

## Migration 001 — Initial Schema

```python
# alembic/versions/001_initial_schema.py
"""Initial schema: users, workspaces, user_tables, user_columns, user_rows"""

revision = '001'
down_revision = None

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY

def upgrade():
    # EXTENSIONS
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')
    op.execute('CREATE EXTENSION IF NOT EXISTS "pgcrypto"')

    # USERS
    op.create_table('users',
        sa.Column('id', UUID, primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('email', sa.Text, nullable=False, unique=True),
        sa.Column('full_name', sa.Text),
        sa.Column('avatar_url', sa.Text),
        sa.Column('plan', sa.Text, server_default='free'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('last_login_at', sa.TIMESTAMP(timezone=True)),
        sa.Column('is_active', sa.Boolean, server_default='TRUE'),
    )

    # WORKSPACES
    op.create_table('workspaces',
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
    op.create_check_constraint('chk_workspace_category', 'workspaces',
        "category IN ('bireysel', 'sirket')")

    # USER_TABLES
    op.create_table('user_tables',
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

    # USER_COLUMNS
    op.create_table('user_columns',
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

    # USER_ROWS
    op.create_table('user_rows',
        sa.Column('id', UUID, primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('table_id', UUID, sa.ForeignKey('user_tables.id', ondelete='CASCADE'), nullable=False),
        sa.Column('workspace_id', UUID, sa.ForeignKey('workspaces.id', ondelete='CASCADE'), nullable=False),
        sa.Column('user_id', UUID, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('data', JSONB, nullable=False, server_default='{}'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('is_deleted', sa.Boolean, server_default='FALSE'),
    )

    # AGENT_LOGS
    op.create_table('agent_logs',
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

    # APPROVAL_REQUESTS
    op.create_table('approval_requests',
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

    # NOTIFICATIONS
    op.create_table('notifications',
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

    # ONBOARDING_TEMPLATES
    op.create_table('onboarding_templates',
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

def downgrade():
    op.drop_table('onboarding_templates')
    op.drop_table('notifications')
    op.drop_table('approval_requests')
    op.drop_table('agent_logs')
    op.drop_table('user_rows')
    op.drop_table('user_columns')
    op.drop_table('user_tables')
    op.drop_table('workspaces')
    op.drop_table('users')
```

---

## Migration 002 — RLS Policies

```python
# alembic/versions/002_rls_policies.py
"""Enable RLS on all user tables"""

revision = '002'
down_revision = '001'

from alembic import op

TABLES = ['workspaces', 'user_tables', 'user_columns', 'user_rows',
          'agent_logs', 'approval_requests', 'notifications']

def upgrade():
    # Context setter function
    op.execute("""
        CREATE OR REPLACE FUNCTION set_user_context(p_user_id UUID)
        RETURNS VOID AS $$
        BEGIN
            PERFORM set_config('app.current_user_id', p_user_id::text, TRUE);
        END;
        $$ LANGUAGE plpgsql SECURITY DEFINER;
    """)

    for table in TABLES:
        op.execute(f'ALTER TABLE {table} ENABLE ROW LEVEL SECURITY')
        op.execute(f"""
            CREATE POLICY "{table}_owner_policy" ON {table}
            FOR ALL
            USING (user_id = current_setting('app.current_user_id', TRUE)::uuid)
        """)

    # Trigger: updated_at otomatik güncelle
    op.execute("""
        CREATE OR REPLACE FUNCTION update_updated_at()
        RETURNS TRIGGER AS $$
        BEGIN NEW.updated_at = NOW(); RETURN NEW; END;
        $$ LANGUAGE plpgsql;
    """)

    for table in ['workspaces', 'user_tables', 'user_rows']:
        op.execute(f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON {table}
            FOR EACH ROW EXECUTE FUNCTION update_updated_at();
        """)

    # Trigger: row_count cache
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

def downgrade():
    for table in TABLES:
        op.execute(f'DROP POLICY IF EXISTS "{table}_owner_policy" ON {table}')
        op.execute(f'ALTER TABLE {table} DISABLE ROW LEVEL SECURITY')
```

---

## Migration 003 — Indexes

```python
# alembic/versions/003_indexes.py
"""Performance indexes"""

revision = '003'
down_revision = '002'

from alembic import op

def upgrade():
    # user_rows: JSONB GIN index (full data search)
    op.execute('CREATE INDEX CONCURRENTLY idx_user_rows_data ON user_rows USING gin(data)')
    op.execute('CREATE INDEX idx_user_rows_table ON user_rows(table_id)')
    op.execute('CREATE INDEX idx_user_rows_workspace ON user_rows(workspace_id)')
    op.execute('CREATE INDEX idx_user_rows_user ON user_rows(user_id)')
    op.execute('CREATE INDEX idx_user_rows_created ON user_rows(created_at DESC)')
    op.execute('CREATE INDEX idx_user_rows_not_deleted ON user_rows(table_id) WHERE is_deleted = FALSE')

    # user_tables
    op.execute('CREATE INDEX idx_user_tables_workspace ON user_tables(workspace_id)')

    # agent_logs
    op.execute('CREATE INDEX idx_agent_logs_session ON agent_logs(session_id)')
    op.execute('CREATE INDEX idx_agent_logs_user ON agent_logs(user_id, created_at DESC)')

    # notifications
    op.execute('CREATE INDEX idx_notifications_unread ON notifications(user_id) WHERE is_read = FALSE')
    op.execute('CREATE INDEX idx_notifications_created ON notifications(created_at DESC)')

    # approval_requests
    op.execute('CREATE INDEX idx_approvals_pending ON approval_requests(user_id) WHERE status = \'pending\'')

def downgrade():
    op.execute('DROP INDEX IF EXISTS idx_user_rows_data')
    op.execute('DROP INDEX IF EXISTS idx_user_rows_table')
    # ... diğerleri
```

---

## Çalıştırma Komutları

```bash
# Tüm migration'ları uygula
alembic upgrade head

# Belirli bir versiyona git
alembic upgrade 002

# Bir adım geri al
alembic downgrade -1

# Mevcut versiyon
alembic current

# Migration geçmişi
alembic history

# Yeni migration oluştur
alembic revision --autogenerate -m "add portfolio_snapshots table"

# SQL'e bak (uygulamadan)
alembic upgrade head --sql
```
