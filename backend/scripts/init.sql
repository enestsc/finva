-- backend/scripts/init.sql
-- Docker ilk başladığında çalışır, extensions ve temel fonksiyon kurulumu

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- pg_cron extension (bildirimler için - production'da gerekli)
-- CREATE EXTENSION IF NOT EXISTS "pg_cron";

-- RLS context function: her DB session'da user_id ayarlar
CREATE OR REPLACE FUNCTION set_user_context(p_user_id UUID)
RETURNS VOID AS $$
BEGIN
    PERFORM set_config('app.current_user_id', p_user_id::text, TRUE);
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;
