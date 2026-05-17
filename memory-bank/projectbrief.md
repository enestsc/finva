# Finva — Project Brief

> **Bu dosya Memory Bank'ın ana giriş noktasıdır.**
> Her yeni ajan oturumunda ilk okunan dosyadır.
> Hangi AI agent kullanılırsa kullanılsın (Claude Code, Cursor, Gemini, GPT) buradan başlanır.

---

## Proje Kimliği

| Alan | Değer |
|------|-------|
| **Proje Adı** | Finva |
| **Tagline** | Ajan Destekli Finansal No-Code Çalışma Alanı |
| **Versiyon** | v1.0 (Hackathon MVP) |
| **Yarışma** | BTK Akademi × Google × Girişimcilik Vakfı — Hackathon 2026 |
| **Kategori** | Finans |
| **Durum** | Planlama tamamlandı — Phase 0 bekliyor |

---

## Vizyon

Finva, bireylerin ve şirketlerin finansal verilerini **kod yazmadan** yönetebilecekleri; Gemini 2.0 Flash destekli AI ajan mimarisiyle bu veriler üzerinde **doğal Türkçe** ile senaryo analizi, borç optimizasyonu, nakit akışı projeksiyonu ve proaktif finansal tavsiye alabilecekleri platformdur.

---

## İki Ana Kullanıcı Kategorisi

### 🧑 Bireysel
Borç/kredi yönetimi **ve** yatırım portföyü tek çatıda. Kullanıcı onboarding'de hangi modülleri istediğini seçer.

**Modüller:** Borç & Kredi Takibi | Yatırım Portföyü | Kişisel Bütçe

### 🏢 Şirket
KOBİ ve girişimler için iş finansı yönetimi.

**Modüller:** Fatura & Tahsilat | Nakit Akışı Projeksiyonu | Personel & Maaş | Sabit Giderler

---

## Kritik Teknik Kararlar

| Karar | Seçim | Neden |
|-------|-------|-------|
| Ana LLM | Gemini 2.0 Flash | Türkçe güçlü, tool calling native, hackathon sponsoru |
| Sub-agent'lar | OpenRouter (GPT-4o-mini, Llama3) | Maliyet optimizasyonu, fallback esnekliği |
| Finansal matematik | Saf Python (LLM YOK) | Hallucination riski sıfır, deterministik |
| Veri saklama | PostgreSQL 16 + JSONB | Dinamik şema desteği, GIN index |
| Güvenlik | PostgreSQL Row-Level Security | Kullanıcı izolasyonu DB seviyesinde |
| Ajan güvenliği | Human-in-the-Loop (LangGraph) | WRITE işlemleri kullanıcı onayı gerektirir |
| Ajan şema | Redis Schema Injection | Yeni tablo → ajan anında tanır |
| Deployment | Vercel + Railway + Supabase + Upstash | ~₺200/ay hackathon maliyeti |

---

## Memory Bank Dosya Haritası

> Tüm dosyalar `memory-bank/` altındadır. Aşağıdaki sırayla okuyun.

### Çekirdek (her oturumda okunmalı)
| Dosya | İçerik | Öncelik |
|-------|--------|---------|
| `projectbrief.md` | Bu dosya — genel bakış | 1 |
| `productContext.md` | Neden var, gelir modeli, başarı kriterleri | 2 |
| `activeContext.md` | Şu an ne yapılıyor, öncelikli görevler | 3 |
| `progress.md` | Tamamlanan / bekleyen / riskler | 4 |

### Mimari (geliştirme başında okunmalı)
| Dosya | İçerik |
|-------|--------|
| `systemPatterns.md` | Sistem mimarisi, RLS, HitL, schema injection |
| `techContext.md` | Tech stack, dizin yapısı, ortam değişkenleri |

### Ajanlar (ajan kodu yazarken)
| Dosya | Ajan |
|-------|------|
| `agents/orchestrator.md` | Gemini 2.0 Flash — ana ajan, system prompt, tool tanımları |
| `agents/sql-agent.md` | Llama3/Gemini Flash — güvenli SQL, keyword blacklist |
| `agents/math-agent.md` | Saf Python — amortisman, portföy, nakit akışı araçları |
| `agents/debt-optimizer.md` | Borç optimizasyonu — Avalanche/Snowball stratejisi |
| `agents/portfolio-analyst.md` | GPT-4o-mini (OpenRouter) — portföy analizi |
| `agents/business-analyst.md` | Gemini 1.5 Flash — KOBİ nakit akışı |
| `agents/scenario-simulator.md` | Saf Python — what-if senaryo analizi |
| `agents/notification-agent.md` | Celery Beat — proaktif bildirimler |
| `agents/report-agent.md` | Gemini Flash — aylık özet rapor |
| `agents/schema-agent.md` | Python + Redis — şema cache yönetimi |

### Özellikler (frontend/backend geliştirirken)
| Dosya | İçerik |
|-------|--------|
| `features/platform.md` | Dinamik tablo motoru, HitL formatları, bildirim sistemi |
| `features/bireysel.md` | Bireysel sayfa yapısı, bileşenler, API çağrıları |
| `features/sirket.md` | Şirket sayfa yapısı, gecikme hesabı, personel |
| `features/onboarding.md` | 4 onboarding ekranı, backend setup endpoint |

### Veritabanı
| Dosya | İçerik |
|-------|--------|
| `database/schema.md` | Tam PostgreSQL şeması — tüm tablolar |
| `database/migrations.md` | Alembic migration 001-003 (tam SQL kodu) |
| `database/demo-data.md` | Ahmet (bireysel) + Fatma (şirket) demo verileri |

### API
| Dosya | İçerik |
|-------|--------|
| `api/endpoints.md` | Tüm REST endpoint'leri + WebSocket mesaj formatları |

### Güvenlik
| Dosya | İçerik |
|-------|--------|
| `security/auth-security.md` | JWT akışı, middleware zinciri, şifre kuralları |

### UI/UX
| Dosya | İçerik |
|-------|--------|
| `ui/user-flows.md` | Layout, onboarding, dashboard ASCII wireframe |
| `ui/components.md` | Bileşen props, davranış, renk sistemi |

### Altyapı
| Dosya | İçerik |
|-------|--------|
| `git/workflow.md` | Branch stratejisi, commit formatı, otomatik push kuralları |
| `docker/docker-compose.md` | docker-compose.yml, Dockerfile'lar, bağımlılıklar |

### Geliştirme Fazları
| Dosya | İçerik |
|-------|--------|
| `phases/phase-0.md` | Temel altyapı — Docker, DB, Auth, Onboarding |
| `phases/phase-1.md` | Bireysel MVP — tablolar, dashboard, grafikler |
| `phases/phase-2.md` | Şirket MVP — fatura, nakit akışı, personel |
| `phases/phase-3.md` | Ajan zekası — WebSocket, LangGraph, tüm ajanlar |
| `phases/phase-4.md` | Demo & polish — senaryo, UI, jüri hazırlığı |
