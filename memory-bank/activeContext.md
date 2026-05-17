# Finva — Aktif Bağlam (Active Context)

> Bu dosya her ajan oturumunda projectbrief'ten sonra okunur. Şu an neyin yapıldığını içerir.
> **Her phase tamamlandığında bu dosya güncellenir.**

---

## Şu Anki Durum

| Alan | Değer |
|------|-------|
| **Aktif Faz** | Phase 0 — Temel Altyapı |
| **Durum** | Başlanmadı (planlama tamamlandı) |
| **Son Güncelleme** | Mayıs 2026 |
| **Sonraki Adım** | Docker Compose kurulumu |

---

## Phase 0 — Öncelikli Görevler (Sırasıyla)

1. **Docker Compose** — `memory-bank/docker/docker-compose.md` dosyasına bak
2. **Backend** — FastAPI + Poetry + pyproject.toml
3. **DB Migration** — `memory-bank/database/migrations.md` — 001, 002, 003
4. **Auth** — `memory-bank/security/auth-security.md` — JWT, cookie, Supabase
5. **FastAPI Middleware** — CORS, rate limit, RLS context
6. **Next.js Layout** — 3 panel, shadcn, TanStack Query, Zustand
7. **Auth Sayfaları** — /login, /register, middleware.ts
8. **Onboarding** — `memory-bank/features/onboarding.md`
9. **İlk Deploy** — Railway + Supabase + Vercel

---

## Son Alınan Kararlar

| Karar | Gerekçe |
|-------|---------|
| 2 ana kategori: Bireysel (borç+yatırım) + Şirket | UX basitleştirildi |
| Gemini 2.0 Flash ana LLM | Türkçe, tool calling, hackathon sponsoru |
| Sub-agent'lar OpenRouter | Maliyet optimizasyonu, fallback |
| Math agent saf Python | Hallucination riski sıfır |
| JSONB satır verisi | Dinamik şema desteği |
| Railway + Supabase + Vercel + Upstash | ~₺200/ay hackathon maliyeti |

---

## Bekleyen Kararlar

- Ollama local mu, OpenRouter mu? → Phase 3 başında
- Redis: Upstash free tier mi, Railway dahil mi? → Phase 0'da

---

## Dikkat Edilecekler

- RLS Phase 0'da aktif edilmeli, izolasyon testi çalıştırılmalı
- Math agent birim testleri Phase 3'ten önce
- Schema injection her tablo/kolon değişiminde tetiklenmeli
- Her phase sonunda progress.md güncellenmeli
