# Finva — Kimlik Doğrulama ve Güvenlik Mimarisi

---

## Auth Akışı

```
1. KAYIT (Registration)
────────────────────────
Kullanıcı formu doldurur (email + şifre + isim)
         │
         ▼
Frontend → POST /api/auth/register
         │
         ▼
Backend: Email format kontrolü + şifre güç kontrolü
         │
         ▼
Supabase Auth → şifreyi bcrypt ile hash'ler
         │
         ▼
users tablosuna profil eklenir
         │
         ▼
Doğrulama emaili gönderilir (Supabase)
         │
         ▼
Kullanıcı linke tıklar → email doğrulanır
         │
         ▼
Onboarding sayfasına yönlendirilir


2. GİRİŞ (Login)
──────────────────
Email + şifre girilir
         │
         ▼
POST /api/auth/login
         │
         ▼
Supabase Auth → kimlik doğrular
         │
         ▼
JWT (RS256) üretilir:
{
  "sub": "user_uuid",
  "email": "user@example.com",
  "workspace_id": "workspace_uuid",
  "category": "bireysel",
  "exp": <1 saat>
}
         │
         ▼
Access Token → HTTP-Only Cookie (15 dakika)
Refresh Token → HTTP-Only Cookie (7 gün)
         │
         ▼
Dashboard'a yönlendirilir


3. TOKEN YENİLEME (Refresh)
────────────────────────────
Access token süresi dolarsa:
         │
         ▼
POST /api/auth/refresh (Refresh token cookie ile)
         │
         ▼
Yeni access token üretilir
         │
         ▼
İstek tekrar denenır (TanStack Query otomatik)


4. ÇIKIŞ (Logout)
──────────────────
POST /api/auth/logout
         │
         ▼
Sunucu tarafında refresh token geçersizleştirilir
         │
         ▼
Cookie'ler temizlenir
         │
         ▼
Supabase oturumu kapatılır
         │
         ▼
Login sayfasına yönlendirilir
```

---

## JWT Yapısı

```python
# backend/security/auth.py

from jose import jwt, JWTError
from datetime import datetime, timedelta

ALGORITHM = "RS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 7

def create_access_token(user: User, workspace: Workspace) -> str:
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "workspace_id": str(workspace.id),
        "category": workspace.category,
        "active_modules": workspace.active_modules,
        "iat": datetime.utcnow(),
        "exp": datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
        "type": "access"
    }
    return jwt.encode(payload, PRIVATE_KEY, algorithm=ALGORITHM)

def create_refresh_token(user_id: str) -> str:
    payload = {
        "sub": user_id,
        "exp": datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
        "type": "refresh",
        "jti": str(uuid4())  # Unique ID — revokation için
    }
    return jwt.encode(payload, PRIVATE_KEY, algorithm=ALGORITHM)
```

---

## FastAPI Middleware Zinciri

```python
# Her istekte çalışan güvenlik katmanları (sırasıyla):

Request
   │
   ▼
1. CORS Middleware
   - İzinli origin'ler: ['https://finva.app', 'http://localhost:3000']
   - Methods: ['GET', 'POST', 'PUT', 'DELETE', 'PATCH']
   - Credentials: True (cookie için gerekli)
   │
   ▼
2. Rate Limit Middleware (Redis tabanlı)
   - Auth endpoints: 10 istek / dakika / IP
   - API endpoints: 100 istek / dakika / kullanıcı
   - Agent endpoints: 20 istek / dakika / kullanıcı
   │
   ▼
3. JWT Auth Dependency
   - Cookie'den token okunur
   - Doğrulanır, süresi kontrol edilir
   - User context oluşturulur
   │
   ▼
4. RLS Context Middleware
   - PostgreSQL'e: SET app.current_user_id = '{user_id}'
   - Tüm DB sorgular artık otomatik filtrelenir
   │
   ▼
5. Request Handler (Actual endpoint)
   │
   ▼
Response
```

---

## Şifre Gereksinimleri

```python
PASSWORD_REQUIREMENTS = {
    "min_length": 8,
    "require_uppercase": True,
    "require_lowercase": True,
    "require_digit": True,
    "require_special": True,       # !@#$%^&*
    "forbidden_patterns": [
        "password", "123456", "qwerty", "finva"
    ]
}
```

---

## Ajan Güvenliği — Katmanlar

```
Kullanıcı sorusu
      │
      ▼
1. WebSocket Auth Kontrolü
   - WS bağlantısında JWT doğrulanır
   - Token geçersizse bağlantı reddedilir
      │
      ▼
2. Workspace İzolasyonu
   - Ajanın erişebildiği workspace_id JWT'den alınır
   - Kullanıcı başka workspace_id isteyemez
      │
      ▼
3. RLS Context (Her DB işlemde)
   - set_config('app.current_user_id', user_id)
   - PostgreSQL politikaları otomatik filtreler
      │
      ▼
4. SQL Validation (SQL Agent'ta)
   - SELECT dışı komutlar reddedilir
   - SQL injection pattern tespiti
   - workspace_id filtresi inject edilir
      │
      ▼
5. Human-in-the-Loop (Write işlemleri)
   - INSERT/UPDATE/DELETE için kullanıcı onayı
   - Onay gelmeden işlem yapılmaz
   - Her eylem agent_logs'a yazılır
      │
      ▼
6. Output Sanitization
   - Hassas bilgiler (tam kart no, TC kimlik) maskelenir
   - Başka kullanıcıya ait referanslar temizlenir
```

---

## Güvenlik Başlıkları (HTTP Headers)

```python
# FastAPI middleware
from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware

security_headers = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "X-XSS-Protection": "1; mode=block",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Content-Security-Policy": (
        "default-src 'self'; "
        "connect-src 'self' wss://finva.app https://generativelanguage.googleapis.com; "
        "img-src 'self' data: https:; "
        "script-src 'self' 'nonce-{nonce}';"
    ),
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()"
}
```

---

## Audit Log (Tüm Kritik İşlemler)

```sql
-- Her veri değişikliği agent_logs'a yazılır
-- Ayrıca kritik işlemler için ayrı audit tablosu:

CREATE TABLE audit_log (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID NOT NULL,
    action      TEXT NOT NULL,   -- 'LOGIN', 'DATA_CHANGE', 'AGENT_ACCESS'
    resource    TEXT,
    details     JSONB,
    ip_address  INET,
    user_agent  TEXT,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);
-- NOT: audit_log'da RLS YOK — admin erişimi gerekir
```

---

## Google OAuth (Sosyal Giriş)

```
Kullanıcı "Google ile Giriş" butonuna basar
         │
         ▼
PKCE flow başlatılır (state parametresi üretilir)
         │
         ▼
Google OAuth consent ekranı açılır
         │
         ▼
Kullanıcı onaylar → Google redirect_uri'ye döner
         │
         ▼
Authorization code backend'e gönderilir
         │
         ▼
Backend: code → access_token (Google API)
         │
         ▼
Google profile bilgileri alınır (email, name, picture)
         │
         ▼
Kullanıcı yoksa yeni users kaydı oluşturulur
         │
         ▼
JWT üretilir → Cookie set edilir
         │
         ▼
Dashboard'a yönlendirilir
```
