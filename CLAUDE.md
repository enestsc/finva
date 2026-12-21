# CLAUDE.md — Finva Projesi Claude Code Talimatları

> Bu dosya Claude Code'un her yeni oturumda ilk okuması gereken dosyadır.
> Proje hakkında her şey `memory-bank/` klasöründe detaylıca açıklanmıştır.

---

## Projeyi Anlamak İçin Okuma Sırası

```
1. memory-bank/projectbrief.md        ← Ne yapıyoruz (2 dk)
2. memory-bank/productContext.md      ← Neden yapıyoruz (2 dk)
3. memory-bank/activeContext.md       ← Şu an nerede, ne yapılıyor (1 dk)
4. memory-bank/progress.md           ← Tamamlanan / bekleyen işler (1 dk)
5. memory-bank/techContext.md        ← Tech stack (referans)
6. memory-bank/systemPatterns.md     ← Mimari kararlar (referans)
```

Görevle ilgili dosyayı da oku:
- Ajan yazıyorsan → `memory-bank/agents/*.md`
- Frontend yazıyorsan → `memory-bank/features/*.md` + `memory-bank/ui/*.md`
- DB yazıyorsan → `memory-bank/database/*.md`
- Güvenlik yazıyorsan → `memory-bank/security/auth-security.md`
- API yazıyorsan → `memory-bank/api/endpoints.md`

---

## Proje Tek Cümlede

**Finva**, kullanıcıların finansal verilerini NocoBase mantığıyla dinamik tablolarda tuttuğu,
Gemini 2.0 Flash destekli ajan mimarisiyle bu veriler üzerinde doğal dil sorgulama,
senaryo analizi ve proaktif tavsiye alabileceği, Bireysel ve Şirket olmak üzere
iki ana kategoride çalışan, PostgreSQL Row-Level Security korumalı finansal platformdur.

---

## Dizin Yapısı

```
finva/
├── CLAUDE.md                          ← Buradasın
├── memory-bank/                       ← Tüm proje belleği
│   ├── projectbrief.md
│   ├── productContext.md
│   ├── activeContext.md
│   ├── progress.md
│   ├── techContext.md
│   ├── systemPatterns.md
│   ├── agents/                        ← Her ajanın tam spec'i
│   │   ├── orchestrator.md
│   │   ├── sql-agent.md
│   │   ├── math-agent.md
│   │   ├── debt-optimizer.md
│   │   ├── portfolio-analyst.md
│   │   ├── business-analyst.md
│   │   ├── scenario-simulator.md
│   │   ├── notification-agent.md
│   │   ├── report-agent.md
│   │   └── schema-agent.md
│   ├── features/                      ← Özellik detayları
│   │   ├── platform.md
│   │   ├── bireysel.md
│   │   ├── sirket.md
│   │   └── onboarding.md
│   ├── database/                      ← DB şeması ve veriler
│   │   ├── schema.md
│   │   ├── migrations.md
│   │   └── demo-data.md
│   ├── api/
│   │   └── endpoints.md              ← Tüm REST API referansı
│   ├── security/
│   │   └── auth-security.md
│   ├── ui/
│   │   ├── user-flows.md
│   │   └── components.md
│   ├── docker/
│   │   └── docker-compose.md
│   ├── git/
│   │   └── workflow.md   ← Branch ve commit kuralları
│   └── phases/
│       ├── phase-0.md
│       ├── phase-1.md
│       ├── phase-2.md
│       ├── phase-3.md
│       └── phase-4.md
├── frontend/                          ← Next.js uygulaması
│   ├── app/
│   ├── components/
│   └── lib/
└── backend/                           ← FastAPI uygulaması
    ├── app/
    │   ├── api/
    │   ├── agents/
    │   ├── tools/
    │   ├── models/
    │   ├── security/
    │   └── tasks/
    └── alembic/
```

---

## Kritik Kurallar (Her Zaman Uygula)

> RLS: uygulama kisitli `finva_app` rolu ile baglanir; migration'lar yetkili rolle `migrate` servisinde calisir.
> Yeni bir tablo eklersen politika + `scripts/ensure_app_role.py` yetkisi gerekir.

### Güvenlik
- Her DB sorgusunda `workspace_id` ve `user_id` filtresi ZORUNLU
- RLS zaten korur ama SQL Agent'ta da keyword blacklist uygula
- WRITE işlemleri için her zaman `request_approval_tool` çağır
- JWT token HTTP-Only cookie'de tutulur, localStorage'a yazma

### Ajan
- Finansal matematik için her zaman `tools/` klasöründeki Python fonksiyonlarını kullan
- LLM asla kafasından hesap yapmaz
- Ajan yanıtlarında hangi tablodan veri çekildiği belirtilir
- Schema değiştiğinde `update_schema_cache()` çağrılır

### Frontend
- Para değerleri: `₺12.420,50` formatı (binlik nokta, ondalık virgül)
- Yüzdeler: `%2,89` formatı
- Tarihler: `15 Haz 2026` (Türkçe kısa ay adı)
- Negatif değerler kırmızı (`text-red-600`), pozitif yeşil (`text-green-600`)
- Responsive: min 768px tablet destekli, ana hedef 1280px+ desktop

### Kod Stili
- TypeScript strict mode
- Python type hints her fonksiyonda zorunlu
- Async/await (callback yok)
- Her API endpoint'i Pydantic schema ile validate edilir

---

## Geliştirme Ortamı Kurulumu

```bash
# 1. Repo'yu klonla
git clone https://github.com/enestsc/finva.git
cd finva

# 2. Ortam değişkenlerini ayarla
./scripts/setup-env.sh
# GEMINI_API_KEY'i .env içine yaz (memory-bank/techContext.md'e bak)

# 3. Docker Compose ile başlat
docker compose up --build

# 4. DB migration'ları çalıştır
docker compose run --rm migrate   # `up` zaten calistirir

# Demo veri: onboarding ekranında demo veri seçeneğini işaretle

# Erişim:
# Frontend: http://localhost:3000
# Backend:  http://localhost:8000
# API Docs: http://localhost:8000/docs
# DB Admin: http://localhost:8001 (Adminer)
```

---

## Sık Karşılaşılan Sorunlar

| Sorun | Çözüm |
|-------|-------|
| RLS hatası (permission denied) | `set_user_context(user_id)` middleware'in her DB sesyonunda çalıştığını kontrol et |
| Ajan şemayı tanımıyor | `update_schema_cache(workspace_id)` çağrıldığını ve Redis'in ayakta olduğunu kontrol et |
| WebSocket bağlantı kopuyor | Frontend'de reconnect logic var mı? `ws.onclose` → 5 saniye sonra yeniden bağlan |
| Math hesabı yanlış | Python `Decimal` kullanıldığından emin ol, `float` değil |
| CORS hatası | FastAPI CORS middleware'de origin listesini kontrol et |

---

## İletişim / Referans

- PRD (tam detay): `Finva_PRD_v3.0_Tam.docx`
- Memory Bank: `memory-bank/` klasörü
- Aktif görevler: `memory-bank/activeContext.md`
- İlerleme: `memory-bank/progress.md`

---

## Git Workflow (Her Commit Öncesi)

> Detay için: `memory-bank/git/workflow.md`

```bash
# Aktif branch kontrol et (doğru fazda mı?)
git branch

# Anlamlı her iş birimi tamamlanınca commit at
git add -A
git commit -m "feat(auth): JWT RS256 token creation"  # Conventional Commits formatı

# Remote'a push et
git push origin feat/phase-0-infrastructure

# Faz bitince main'e merge
git checkout main && git merge feat/phase-0-infrastructure --no-ff
```

**Branch → Faz eşleşmesi:**
- `feat/phase-0-infrastructure` → Phase 0
- `feat/phase-1-bireysel-mvp` → Phase 1
- `feat/phase-2-sirket-mvp` → Phase 2
- `feat/phase-3-agent-intelligence` → Phase 3
- `feat/phase-4-demo-polish` → Phase 4
