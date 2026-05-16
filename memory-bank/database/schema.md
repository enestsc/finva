# Finva — Veritabanı Şeması (PostgreSQL 16)

---

## Şema Diyagramı

```
users ──────────────── workspaces ──────────────── user_tables
  │                        │                           │
  │                        │                    user_columns
  │                        │                           │
  │                        └──────────────────── user_rows (JSONB)
  │
  ├── agent_logs
  ├── notifications
  └── approval_requests
```

---

## Tam SQL Şeması

```sql
-- ============================================================
-- EXTENSIONS
-- ============================================================
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "pg_cron";

-- ============================================================
-- USERS (Auth yönetimi Supabase'de, burada profile)
-- ============================================================
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email           TEXT UNIQUE NOT NULL,
    full_name       TEXT,
    avatar_url      TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    last_login_at   TIMESTAMPTZ,
    is_active       BOOLEAN DEFAULT TRUE,
    plan            TEXT DEFAULT 'free'  -- 'free' | 'pro' | 'business'
);

-- ============================================================
-- WORKSPACES (Kullanıcının çalışma alanı)
-- Her kullanıcının en az 1 workspace'i olur.
-- ============================================================
CREATE TABLE workspaces (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name            TEXT NOT NULL DEFAULT 'Ana Çalışma Alanı',
    category        TEXT NOT NULL CHECK (category IN ('bireysel', 'sirket')),
    active_modules  TEXT[] DEFAULT '{}',  -- ['borc_takibi', 'yatirim', ...]
    company_name    TEXT,                  -- Şirket kategorisi için
    company_sector  TEXT,
    settings        JSONB DEFAULT '{}',
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

-- İndeks: kullanıcı başına workspace araması
CREATE INDEX idx_workspaces_user_id ON workspaces(user_id);

-- ============================================================
-- USER_TABLES (Dinamik tablo tanımları)
-- NocoBase mantığı: kullanıcı istediği tabloyu oluşturur
-- ============================================================
CREATE TABLE user_tables (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workspace_id    UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name            TEXT NOT NULL,           -- "krediler", "faturalar"
    display_name    TEXT NOT NULL,           -- "Kredilerim", "Faturalar"
    description     TEXT,
    icon            TEXT DEFAULT '📊',
    color           TEXT DEFAULT '#1A56DB',
    category        TEXT,                    -- hangi modüle ait
    is_system       BOOLEAN DEFAULT FALSE,   -- sistem şablonu mu yoksa kullanıcı mı oluşturdu
    row_count       INT DEFAULT 0,           -- cache
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(workspace_id, name)
);

CREATE INDEX idx_user_tables_workspace ON user_tables(workspace_id);
CREATE INDEX idx_user_tables_user ON user_tables(user_id);

-- ============================================================
-- USER_COLUMNS (Dinamik kolon tanımları)
-- ============================================================
CREATE TABLE user_columns (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    table_id        UUID NOT NULL REFERENCES user_tables(id) ON DELETE CASCADE,
    workspace_id    UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name            TEXT NOT NULL,           -- "faiz_orani"
    display_name    TEXT NOT NULL,           -- "Faiz Oranı (%)"
    data_type       TEXT NOT NULL CHECK (data_type IN (
                        'text', 'numeric', 'integer', 'boolean', 
                        'date', 'datetime', 'currency', 'percentage',
                        'select', 'multi_select', 'relation', 'url', 'email'
                    )),
    is_required     BOOLEAN DEFAULT FALSE,
    is_primary      BOOLEAN DEFAULT FALSE,   -- Başlık kolonu mu?
    default_value   TEXT,
    options         JSONB,                   -- select/multi_select için seçenekler
    relation_table  UUID REFERENCES user_tables(id),  -- relation tipi için
    position        INT DEFAULT 0,           -- Kolon sıralama
    is_hidden       BOOLEAN DEFAULT FALSE,
    format_options  JSONB DEFAULT '{}',      -- Para birimi, ondalık vb.
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_user_columns_table ON user_columns(table_id);

-- ============================================================
-- USER_ROWS (Dinamik satır verisi — JSONB)
-- ============================================================
CREATE TABLE user_rows (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    table_id        UUID NOT NULL REFERENCES user_tables(id) ON DELETE CASCADE,
    workspace_id    UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    data            JSONB NOT NULL DEFAULT '{}',
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    created_by      UUID REFERENCES users(id),
    is_deleted      BOOLEAN DEFAULT FALSE    -- Soft delete
);

-- İndeksler
CREATE INDEX idx_user_rows_table ON user_rows(table_id);
CREATE INDEX idx_user_rows_workspace ON user_rows(workspace_id);
CREATE INDEX idx_user_rows_user ON user_rows(user_id);
CREATE INDEX idx_user_rows_data ON user_rows USING gin(data);  -- JSONB full-text
CREATE INDEX idx_user_rows_created ON user_rows(created_at);

-- ============================================================
-- ROW-LEVEL SECURITY
-- ============================================================
ALTER TABLE workspaces ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_tables ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_columns ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_rows ENABLE ROW LEVEL SECURITY;

-- Kullanıcı sadece kendi workspace'ini görebilir
CREATE POLICY "workspace_owner_policy" ON workspaces
    FOR ALL USING (user_id = current_setting('app.current_user_id')::uuid);

CREATE POLICY "table_owner_policy" ON user_tables
    FOR ALL USING (user_id = current_setting('app.current_user_id')::uuid);

CREATE POLICY "column_owner_policy" ON user_columns
    FOR ALL USING (user_id = current_setting('app.current_user_id')::uuid);

CREATE POLICY "row_owner_policy" ON user_rows
    FOR ALL USING (user_id = current_setting('app.current_user_id')::uuid);

-- ============================================================
-- AGENT_LOGS (Her ajan etkileşimi loglanır)
-- ============================================================
CREATE TABLE agent_logs (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id),
    workspace_id    UUID NOT NULL REFERENCES workspaces(id),
    session_id      UUID NOT NULL,
    role            TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'tool')),
    content         TEXT NOT NULL,
    tool_name       TEXT,                    -- Hangi araç kullanıldı
    tool_input      JSONB,
    tool_output     JSONB,
    model_used      TEXT,                    -- Hangi LLM
    tokens_used     INT,
    latency_ms      INT,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

ALTER TABLE agent_logs ENABLE ROW LEVEL SECURITY;
CREATE POLICY "log_owner_policy" ON agent_logs
    FOR ALL USING (user_id = current_setting('app.current_user_id')::uuid);

CREATE INDEX idx_agent_logs_session ON agent_logs(session_id);
CREATE INDEX idx_agent_logs_user ON agent_logs(user_id);

-- ============================================================
-- APPROVAL_REQUESTS (Human-in-the-Loop)
-- ============================================================
CREATE TABLE approval_requests (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id),
    workspace_id    UUID NOT NULL REFERENCES workspaces(id),
    session_id      UUID NOT NULL,
    action          TEXT NOT NULL CHECK (action IN ('INSERT', 'UPDATE', 'DELETE')),
    table_id        UUID REFERENCES user_tables(id),
    row_id          UUID,
    change_data     JSONB NOT NULL,
    explanation     TEXT NOT NULL,
    status          TEXT DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
    responded_at    TIMESTAMPTZ,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

ALTER TABLE approval_requests ENABLE ROW LEVEL SECURITY;
CREATE POLICY "approval_owner_policy" ON approval_requests
    FOR ALL USING (user_id = current_setting('app.current_user_id')::uuid);

-- ============================================================
-- NOTIFICATIONS
-- ============================================================
CREATE TABLE notifications (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id),
    workspace_id    UUID NOT NULL REFERENCES workspaces(id),
    type            TEXT NOT NULL,           -- 'due_date', 'risk_alert', 'summary'
    title           TEXT NOT NULL,
    body            TEXT NOT NULL,
    priority        TEXT DEFAULT 'normal' CHECK (priority IN ('low', 'normal', 'high', 'critical')),
    is_read         BOOLEAN DEFAULT FALSE,
    action_url      TEXT,
    metadata        JSONB DEFAULT '{}',
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    read_at         TIMESTAMPTZ
);

ALTER TABLE notifications ENABLE ROW LEVEL SECURITY;
CREATE POLICY "notification_owner_policy" ON notifications
    FOR ALL USING (user_id = current_setting('app.current_user_id')::uuid);

CREATE INDEX idx_notifications_user_unread ON notifications(user_id) WHERE is_read = FALSE;

-- ============================================================
-- ONBOARDING_TEMPLATES (Şablon tanımları)
-- ============================================================
CREATE TABLE onboarding_templates (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    category        TEXT NOT NULL,           -- 'bireysel' | 'sirket'
    module          TEXT NOT NULL,           -- 'borc_takibi' | 'yatirim' | vb.
    display_name    TEXT NOT NULL,
    description     TEXT,
    tables_config   JSONB NOT NULL,          -- Oluşturulacak tabloların şeması
    demo_data       JSONB,                   -- Örnek veriler
    is_active       BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- YARDIMCI FONKSİYONLAR
-- ============================================================

-- RLS Context setter (tüm API çağrılarında kullanılır)
CREATE OR REPLACE FUNCTION set_user_context(p_user_id UUID)
RETURNS VOID AS $$
BEGIN
    PERFORM set_config('app.current_user_id', p_user_id::text, TRUE);
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- user_rows güncelleme timestamp trigger
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_user_rows_updated_at
    BEFORE UPDATE ON user_rows
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Satır sayısı cache güncelleyici
CREATE OR REPLACE FUNCTION update_table_row_count()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        UPDATE user_tables SET row_count = row_count + 1 WHERE id = NEW.table_id;
    ELSIF TG_OP = 'DELETE' THEN
        UPDATE user_tables SET row_count = row_count - 1 WHERE id = OLD.table_id;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_row_count
    AFTER INSERT OR DELETE ON user_rows
    FOR EACH ROW EXECUTE FUNCTION update_table_row_count();

-- ============================================================
-- pg_cron: Günlük bildirim kontrolü
-- ============================================================
-- Her sabah 08:00'de vadesi yaklaşan ödemeleri kontrol et
SELECT cron.schedule('daily-notification-check', '0 8 * * *', 
    $$SELECT trigger_notification_check()$$);
```

---

## Onboarding Şablon Yapısı (JSONB)

```json
{
  "category": "bireysel",
  "module": "borc_takibi",
  "tables_config": [
    {
      "name": "krediler",
      "display_name": "Kredilerim",
      "icon": "🏦",
      "color": "#1A56DB",
      "columns": [
        {"name": "banka", "display_name": "Banka", "type": "text", "required": true, "primary": true},
        {"name": "kredi_turu", "display_name": "Kredi Türü", "type": "select", 
         "options": ["Konut", "Taşıt", "İhtiyaç", "Esnaf"]},
        {"name": "anapara", "display_name": "Anapara (₺)", "type": "currency", "required": true},
        {"name": "aylik_faiz_orani", "display_name": "Aylık Faiz (%)", "type": "percentage", "required": true},
        {"name": "vade_ay", "display_name": "Vade (Ay)", "type": "integer"},
        {"name": "kalan_taksit", "display_name": "Kalan Taksit", "type": "integer"},
        {"name": "aylik_taksit", "display_name": "Aylık Taksit (₺)", "type": "currency"},
        {"name": "kalan_bakiye", "display_name": "Kalan Bakiye (₺)", "type": "currency"},
        {"name": "olusturma_tarihi", "display_name": "Kredi Tarihi", "type": "date"},
        {"name": "durum", "display_name": "Durum", "type": "select",
         "options": ["Aktif", "Ödendi", "Gecikmiş"]}
      ]
    },
    {
      "name": "kredi_kartlari",
      "display_name": "Kredi Kartlarım",
      "icon": "💳",
      "color": "#7C3AED",
      "columns": [
        {"name": "kart_adi", "display_name": "Kart Adı", "type": "text", "required": true, "primary": true},
        {"name": "banka", "display_name": "Banka", "type": "text"},
        {"name": "limit", "display_name": "Limit (₺)", "type": "currency"},
        {"name": "guncel_borc", "display_name": "Güncel Borç (₺)", "type": "currency"},
        {"name": "ekstre_tarihi", "display_name": "Ekstre Günü", "type": "integer"},
        {"name": "son_odeme_tarihi", "display_name": "Son Ödeme Tarihi", "type": "date"},
        {"name": "asgari_odeme", "display_name": "Asgari Ödeme (₺)", "type": "currency"}
      ]
    }
  ]
}
```
