# Finva — Teknoloji Bağlamı (Tech Context)

---

## Teknoloji Yığını (Tech Stack)

### Frontend
| Teknoloji | Versiyon | Kullanım Amacı |
|-----------|----------|----------------|
| **Next.js** | 14.x (App Router) | Ana frontend framework |
| **TypeScript** | 5.x | Tip güvenliği |
| **Tailwind CSS** | 3.x | Stil sistemi |
| **shadcn/ui** | Latest | UI komponent kütüphanesi |
| **Recharts** | 2.x | Grafik ve veri görselleştirme |
| **Zustand** | 4.x | Client-side state yönetimi |
| **TanStack Query** | 5.x | Server state, caching, mutations |
| **React Hook Form** | 7.x | Form yönetimi |
| **Zod** | 3.x | Schema validasyonu |
| **Socket.io Client** | 4.x | Gerçek zamanlı ajan mesajları |
| **Framer Motion** | 11.x | Animasyonlar |

### Backend
| Teknoloji | Versiyon | Kullanım Amacı |
|-----------|----------|----------------|
| **FastAPI** | 0.111.x | Ana REST API + WebSocket |
| **Python** | 3.12 | Backend dili |
| **SQLAlchemy** | 2.x | ORM (async) |
| **Alembic** | Latest | DB migration |
| **Pydantic** | 2.x | Data validation |
| **Celery** | 5.x | Async görevler (bildirimler, zamanlı ajan kontrolleri) |
| **celery-redbeat** | 2.x | Redis tabanlı Beat scheduler — Django gerektirmez, Upstash ile uyumlu |
| **Redis** | 7.x | Cache, Celery broker, ajan context geçici hafızası |
| **Uvicorn** | Latest | ASGI server |

### Veritabanı
| Teknoloji | Kullanım |
|-----------|---------|
| **PostgreSQL 16** | Ana veritabanı |
| **Row-Level Security (RLS)** | Kullanıcı izolasyonu — ajan da dahil tüm sorgular |
| **JSONB kolonlar** | Dinamik tablo satır verisi |
| **pg_cron** | Zamanlanmış bildirim trigger'ları |

### Ajan Orchestrasyon
| Bileşen | Teknoloji | Açıklama |
|---------|-----------|---------|
| **Orkestratör LLM** | Google Gemini 2.0 Flash | Ana konuşma modeli, tool calling yapan |
| **SQL Sub-Agent LLM** | Gemini 1.5 Flash / Llama3-8B (Ollama) | Hızlı, düşük maliyetli SQL çevirici |
| **Portfolio Analyst LLM** | GPT-4o-mini (OpenRouter) | Karmaşık portföy analizi |
| **Report Generator LLM** | Gemini 1.5 Flash | Rapor ve özet üretimi |
| **Math Tools** | Pure Python | LLM kullanmaz — deterministik hesaplama |
| **Orchestrasyon Framework** | LangGraph 0.2.x | Ajan state machine ve workflow |
| **langgraph-checkpoint-redis** | 0.0.6+ | LangGraph RedisSaver — oturum devam ettirme (ayrı paket) |
| **Embedding** | text-embedding-004 (Gemini) | Şema vektör arama (gelecek faz) |

### AI API Erişimi
```
Google AI Studio (Gemini):
  - API Key: GEMINI_API_KEY
  - Model: gemini-2.0-flash-exp (orchestrator)
  - Model: gemini-1.5-flash (sub-agents, embeddings)

OpenRouter:
  - API Key: OPENROUTER_API_KEY
  - Base URL: https://openrouter.ai/api/v1
  - Model: openai/gpt-4o-mini (portfolio analyst)
  - Model: meta-llama/llama-3.1-8b-instruct (local fallback via OR)

Ollama (Opsiyonel — Local):
  - Base URL: http://localhost:11434
  - Model: llama3.2:3b (SQL agent — ultra hızlı)
  - Model: mistral:7b (genel amaçlı sub-agent)
```

### Auth
| Teknoloji | Kullanım |
|-----------|---------|
| **Supabase Auth** | Email/şifre, sosyal login (Google) |
| **JWT (RS256)** | Stateless auth token |
| **HTTP-Only Cookie** | Token storage (XSS koruması) |
| **PKCE Flow** | OAuth güvenliği |

### DevOps / Deployment
| Teknoloji | Kullanım |
|-----------|---------|
| **Docker** | Tüm servisler containerize |
| **Docker Compose** | Local geliştirme orchestrasyon |
| **Vercel** | Frontend deploy (Next.js) |
| **Railway / Fly.io** | Backend + PostgreSQL deploy |
| **GitHub Actions** | CI/CD |

---

## Proje Dizin Yapısı

```
finva/
├── frontend/                    # Next.js App
│   ├── app/
│   │   ├── (auth)/
│   │   │   ├── login/
│   │   │   └── register/
│   │   ├── (dashboard)/
│   │   │   ├── layout.tsx       # Sol panel + sağ chat panel
│   │   │   ├── bireysel/
│   │   │   │   ├── borclar/     # Kredi & borç sayfaları
│   │   │   │   ├── yatirim/     # Portföy sayfaları
│   │   │   │   └── butce/       # Bütçe sayfaları
│   │   │   ├── sirket/
│   │   │   │   ├── faturalar/
│   │   │   │   ├── nakit-akisi/
│   │   │   │   ├── personel/
│   │   │   │   └── analitik/
│   │   │   ├── tablolar/        # Dinamik tablo yönetimi
│   │   │   └── ayarlar/
│   │   └── onboarding/          # Şablon seçimi
│   ├── components/
│   │   ├── ui/                  # shadcn bileşenler
│   │   ├── tables/              # Dinamik tablo bileşeni
│   │   ├── charts/              # Recharts wrapper'ları
│   │   ├── agent/               # Chat panel bileşeni
│   │   └── layout/
│   └── lib/
│       ├── api.ts               # TanStack Query hooks
│       └── store.ts             # Zustand stores
│
├── backend/                     # FastAPI
│   ├── app/
│   │   ├── api/
│   │   │   ├── auth.py
│   │   │   ├── tables.py        # Dinamik tablo CRUD
│   │   │   ├── agent.py         # Ajan WebSocket endpoint
│   │   │   ├── notifications.py
│   │   │   └── dashboard.py
│   │   ├── agents/
│   │   │   ├── orchestrator.py  # Gemini orkestratör
│   │   │   ├── sql_agent.py
│   │   │   ├── math_agent.py
│   │   │   ├── portfolio_analyst.py
│   │   │   ├── debt_optimizer.py
│   │   │   ├── business_analyst.py
│   │   │   └── schema_agent.py
│   │   ├── tools/               # Python deterministik araçlar
│   │   │   ├── amortization.py
│   │   │   ├── cashflow.py
│   │   │   ├── portfolio_math.py
│   │   │   └── risk_calculator.py
│   │   ├── models/              # SQLAlchemy modeller
│   │   ├── security/
│   │   │   ├── auth.py
│   │   │   └── rls.py           # Row-Level Security middleware
│   │   └── tasks/               # Celery görevleri
│   │       └── notifications.py
│   └── alembic/                 # DB migrations
│
├── memory-bank/                 # Bu dizin — AI ajan belleği
│
└── docker-compose.yml
```

---

## Ortam Değişkenleri (.env)

```bash
# Database
DATABASE_URL=postgresql+asyncpg://finva:password@localhost:5432/finva_db
REDIS_URL=redis://localhost:6379
REDBEAT_REDIS_URL=redis://localhost:6379/1  # celery-redbeat için ayrı DB

# Auth
JWT_SECRET_KEY=<rs256-private-key>
JWT_PUBLIC_KEY=<rs256-public-key>
SUPABASE_URL=https://xxx.supabase.co
SUPABASE_ANON_KEY=xxx

# AI APIs
GEMINI_API_KEY=xxx
OPENROUTER_API_KEY=xxx
OLLAMA_BASE_URL=http://localhost:11434  # Opsiyonel

# App
ENVIRONMENT=development  # development | production
CORS_ORIGINS=["http://localhost:3000"]
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
```

---

## LangGraph Ajan Workflow Genel Yapısı

```python
# Gemini orkestratör state makinesi
from langgraph.graph import StateGraph, END

class FinvaAgentState(TypedDict):
    user_id: str
    workspace_id: str
    category: str          # "bireysel" | "sirket"
    user_schema: dict      # Kullanıcının tüm tabloları ve kolonları
    messages: list
    pending_action: dict   # Human-in-the-loop için bekleyen eylem
    tool_results: list

# Node'lar:
# 1. orchestrator_node    → Gemini — soruyu analiz eder, tool seçer
# 2. sql_node             → Güvenli SQL çalıştırır (READ only)
# 3. math_node            → Python araçlarıyla hesap yapar
# 4. portfolio_node       → OpenRouter GPT-4o-mini portföy analizi
# 5. business_node        → KOBİ analizi
# 6. human_approval_node  → WRITE işlemi için pause + kullanıcı onayı bekler
# 7. response_node        → Formatlanmış cevap üretir
```

---

## Kritik Teknik Kararlar

### Neden Gemini Orkestratör?
- Native tool calling desteği (Function Calling API)
- Gemini 2.0 Flash: düşük gecikme, yüksek bağlam penceresi (1M token)
- Türkçe dil desteği güçlü
- Google ekosistemiyle entegrasyon avantajı (hackathon sponsoru)

### Neden OpenRouter Sub-Agents?
- Tek API üzerinden GPT-4o, Claude, Llama, Mistral erişimi
- Maliyet optimizasyonu: basit görevler ucuz model, karmaşık analiz pahalı model
- Fallback stratejisi: bir model çöküp giderse diğerine geç

### Neden JSONB Dinamik Satır Verisi?
- Kullanıcı her kolonu önceden bilinmeyen bir şema oluşturabilir
- JSONB: PostgreSQL native JSON operatörleri, indeksleme desteği
- Alternatif (EAV pattern) çok daha karmaşık sorgular gerektirir

### Neden Row-Level Security?
- Ajan dahil tüm DB erişimi otomatik user_id filtreli
- Uygulama katmanı bypass edilse bile DB seviyesinde korunma
- PostgreSQL native özellik — uygulama kodu değil, DB politikası
