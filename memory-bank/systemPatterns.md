# Finva — Sistem Mimarisi ve Tasarım Desenleri

---

## Genel Mimari

```
┌─────────────────────────────────────────────────────────┐
│                    KULLANICI TARAYICI                    │
│  ┌─────────────────────┐  ┌──────────────────────────┐  │
│  │   Sol Panel          │  │   Sağ Panel              │  │
│  │   (Veri Yönetimi)   │  │   (Ajan Chat)            │  │
│  │                     │  │                          │  │
│  │  • Tablo listesi    │  │  • Sohbet geçmişi        │  │
│  │  • Dinamik grid     │  │  • Ajan yanıtları        │  │
│  │  • Grafikler        │  │  • Onay butonları        │  │
│  │  • Dashboard        │  │  • Kaynak referansları   │  │
│  └─────────────────────┘  └──────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
           │ HTTP/REST                    │ WebSocket
           ▼                             ▼
┌─────────────────────────────────────────────────────────┐
│                    FastAPI BACKEND                       │
│  ┌──────────┐  ┌──────────┐  ┌────────────────────────┐│
│  │ Auth API │  │ Table API│  │    Agent WebSocket     ││
│  │ /auth/*  │  │ /tables/ │  │    /ws/agent/{uid}    ││
│  └──────────┘  └──────────┘  └────────────────────────┘│
│                                        │                 │
│              ┌─────────────────────────┘                 │
│              ▼                                           │
│  ┌───────────────────────────────────────────────────┐  │
│  │              LangGraph Agent Graph                 │  │
│  │                                                   │  │
│  │  [Orchestrator] ──tool_call──▶ [SQL Agent]        │  │
│  │       │ Gemini 2.0 Flash        Llama3/Gemini     │  │
│  │       │                                           │  │
│  │       ├──tool_call──▶ [Math Agent] (Python only)  │  │
│  │       │                                           │  │
│  │       ├──tool_call──▶ [Portfolio Analyst]         │  │
│  │       │                GPT-4o-mini (OpenRouter)   │  │
│  │       │                                           │  │
│  │       ├──tool_call──▶ [Business Analyst]          │  │
│  │       │                Gemini 1.5 Flash           │  │
│  │       │                                           │  │
│  │       └──needs_approval──▶ [Human-in-Loop]        │  │
│  │                              WebSocket pause       │  │
│  └───────────────────────────────────────────────────┘  │
│              │                                           │
│              ▼                                           │
│  ┌──────────────────────────┐  ┌───────────────────────┐│
│  │  RLS Middleware           │  │ Schema Injector       ││
│  │  (user_id her sorguda)   │  │ (yeni tablo→prompt)  ││
│  └──────────────────────────┘  └───────────────────────┘│
└─────────────────────────────────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────────────────────┐
│                  PostgreSQL 16                           │
│                                                         │
│  • Row-Level Security aktif (tüm tablolarda)            │
│  • JSONB dinamik satır verisi                           │
│  • pg_cron zamanlanmış kontroller                       │
│                                                         │
│  + Redis (cache, Celery broker, ajan geçici bağlam)     │
└─────────────────────────────────────────────────────────┘
```

---

## Kritik Tasarım Desenleri

### 1. Dinamik Tablo Motoru (NocoBase Mantığı)

```
Kullanıcı "Yeni Tablo Ekle" der
         │
         ▼
  user_tables tablosuna kayıt eklenir
  (tablo_adı, workspace_id, icon, renk)
         │
         ▼
  user_columns tablosuna kolonlar eklenir
  (tablo_id, kolon_adı, tip, zorunlu mu, varsayılan değer)
         │
         ▼
  Schema Injector tetiklenir
         │
         ▼
  Ajan system promptu Redis'te güncellenir:
  "Kullanıcının tabloları: [tablo1: kolon1, kolon2], [tablo2: ...]"
         │
         ▼
  Bir sonraki ajan sorusundan itibaren yeni tablo bilinir
```

**Veri Saklama:** Satır verisi `user_rows` tablosunda JSONB olarak:
```json
{
  "row_id": "uuid",
  "table_id": "uuid",
  "workspace_id": "uuid",
  "user_id": "uuid",
  "data": {
    "banka": "Garanti",
    "anapara": 500000,
    "faiz_orani": 2.89,
    "kalan_taksit": 84
  },
  "created_at": "2026-05-01T00:00:00Z"
}
```

---

### 2. Row-Level Security (RLS) Katmanı

Her tabloda PostgreSQL RLS politikası:

```sql
-- Örnek: user_rows tablosu
ALTER TABLE user_rows ENABLE ROW LEVEL SECURITY;

CREATE POLICY "users_own_rows" ON user_rows
  FOR ALL
  USING (user_id = current_setting('app.current_user_id')::uuid);
```

FastAPI middleware her isteğe:
```python
async def set_rls_context(db: AsyncSession, user_id: str):
    await db.execute(
        text("SELECT set_config('app.current_user_id', :uid, TRUE)"),
        {"uid": user_id}
    )
```

**Ajan güvenliği:** Ajan çalıştırdığı SQL'de `WHERE user_id = :uid` olsa bile olmasa da, RLS otomatik filtreler. Çift güvenlik katmanı.

---

### 3. Human-in-the-Loop (HitL) Mekanizması

```
Kullanıcı: "Garanti kredimi ödendi olarak işaretle"
                    │
                    ▼
          Orkestratör: Bu bir WRITE işlemi
                    │
                    ▼
          HitL Node: İşlemi askıya al
          WebSocket'ten kullanıcıya gönder:
          {
            "type": "approval_required",
            "action": "UPDATE",
            "table": "krediler",
            "row": {"id": "xxx", "banka": "Garanti"},
            "change": {"durum": "ödendi"},
            "message": "Garanti Bankası kredinizi 'Ödendi' olarak işaretlemek istiyorum. Onaylıyor musunuz?"
          }
                    │
                    ▼
          Kullanıcı Onayla/Reddet butonuna basar
                    │
          ┌─────────┴─────────┐
       Onayladı            Reddetti
          │                   │
          ▼                   ▼
    SQL çalışır         İşlem iptal
    Log'a yaz          Bildir
```

---

### 4. Schema Injection Döngüsü

Her ajan çağrısı başında:

```python
async def build_agent_system_prompt(user_id: str, workspace_id: str) -> str:
    # Redis'te cache var mı?
    cached = await redis.get(f"schema:{workspace_id}")
    if cached:
        schema_context = cached
    else:
        # DB'den çek
        tables = await get_user_tables(workspace_id)
        schema_context = format_schema_for_prompt(tables)
        await redis.setex(f"schema:{workspace_id}", 3600, schema_context)
    
    return f"""
Sen Finva'nın finansal danışman ajanısın.
Kullanıcı ID: {user_id}
Kategori: {workspace.category}  # bireysel | sirket

KULLANICININ VERİTABANI ŞEMASI:
{schema_context}

ÖRNÉK ŞEMA:
- Tablo: krediler | Kolonlar: id, banka(text), anapara(numeric), faiz_orani(numeric), 
  vade_ay(int), kalan_taksit(int), aylik_taksit(numeric), olusturma_tarihi(date), durum(text)
- Tablo: yatirimlar | Kolonlar: id, varlik_turu(text), sembol(text), adet(numeric), 
  alis_fiyati(numeric), alis_tarihi(date), guncel_fiyat(numeric)

KURALAR:
- Veri sorgulamak için sql_query_tool kullan
- Hesaplamalar için financial_math_tool kullan  
- Veri değiştirmek için request_approval_tool kullan (kullanıcı onayı gerekir)
- Başka kullanıcının verisine ASLA erişme
- Finansal tavsiye ver ama kesin yatırım kararı verme
"""
```

---

### 5. Çok Katmanlı LLM Stratejisi (Maliyet Optimizasyonu)

```
Kullanıcı sorusu gelir
        │
        ▼
Orchestrator (Gemini 2.0 Flash) — karmaşıklık analizi
        │
        ├── Basit soru (bakiye sorgulama, tablo okuma)
        │         │
        │         ▼
        │   SQL Agent (Llama3-8B via Ollama veya Gemini Flash)
        │   Maliyet: ~$0.0001 / istek
        │
        ├── Matematik gereken soru (faiz hesabı, amortisman)
        │         │
        │         ▼
        │   Math Agent (Pure Python — LLM yok)
        │   Maliyet: $0.00 / istek
        │
        ├── Karmaşık portföy analizi
        │         │
        │         ▼
        │   Portfolio Analyst (GPT-4o-mini via OpenRouter)
        │   Maliyet: ~$0.0003 / istek
        │
        └── KOBİ nakit akışı analizi
                  │
                  ▼
            Business Analyst (Gemini 1.5 Flash)
            Maliyet: ~$0.0001 / istek
```

---

### 6. Onboarding State Machine

```
Kayıt Ol
   │
   ▼
Kategori Seç: [Bireysel] [Şirket]
   │
   ├── Bireysel seçildi
   │      │
   │      ▼
   │   Alt modül seç (multi-select):
   │   ☑ Borç & Kredi Takibi
   │   ☑ Yatırım Portföyü
   │   ☑ Kişisel Bütçe
   │      │
   │      ▼
   │   Seçimlere göre tablolar oluşturulur
   │   Demo veriler eklenir (isteğe bağlı)
   │      │
   │      ▼
   │   Dashboard'a yönlendir
   │
   └── Şirket seçildi
          │
          ▼
       Şirket bilgileri (isteğe bağlı):
       - Şirket adı
       - Sektör
       - Çalışan sayısı
          │
          ▼
       Alt modül seç:
       ☑ Fatura & Tahsilat
       ☑ Nakit Akışı
       ☑ Personel Maaş
       ☑ Sabit Giderler
          │
          ▼
       Tablolar + demo veriler oluşturulur
          │
          ▼
       Dashboard'a yönlendir
```
