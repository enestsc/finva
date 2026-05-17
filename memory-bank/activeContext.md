# Finva — Aktif Bağlam (Active Context)

> Bu dosya her ajan oturumunda projectbrief'ten sonra okunur. Şu an neyin yapıldığını içerir.
> **Her phase tamamlandığında bu dosya güncellenir.**

---

## Şu Anki Durum

| Alan | Değer |
|------|-------|
| **Aktif Faz** | Phase 1 — Bireysel MVP |
| **Durum** | Phase 1 devam ediyor 🔄 |
| **Son Güncelleme** | Mayıs 2026 |
| **Tamamlanan** | Tablo CRUD API, Dashboard API, Math Tools, Bireysel sayfalar, Ayarlar |
| **Sonraki Adım** | Demo veri scripti + Math Tool birim testleri + Phase 1 commit |

---

## Phase 1 — Öncelikli Görevler (Sırasıyla)

1. **Dinamik Tablo CRUD** — `memory-bank/api/endpoints.md` — tables, columns, rows endpoint'leri
2. **Tablo Grid Bileşeni** — Dinamik kolon tipi renderer'ları
3. **Bireysel Dashboard** — 5 metrik kartı, borç trend grafiği, portföy dağılımı
4. **Borç Sayfaları** — Kredi listesi, detay, amortisman tablosu
5. **Yatırım Sayfası** — Portföy listesi, pozisyonlar
6. **Math Tools** — amortisman, avalanche/snowball, portföy getiri hesabı
7. **Senaryo Simülatörü** — erken ödeme, what-if analizi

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
