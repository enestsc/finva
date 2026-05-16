# Finva — Aktif Bağlam (Active Context)

> **Bu dosya her ajan oturumundan ÖNCE okunmalı. Şu anki durumu ve odak noktasını içerir.**

---

## Şu Anki Durum

**Aktif Faz:** Phase 0 — Temel Altyapı (Başlanmadı)
**Son Güncelleme:** Mayıs 2026

## Bu Hafta Odak

1. Docker Compose kurulumu (PostgreSQL + Redis + FastAPI + Next.js)
2. DB şemasının migration'larla oluşturulması (`database/schema.md` referans al)
3. JWT auth sistemi
4. Next.js layout (sol panel + içerik + chat panel)
5. Onboarding akışı

## Son Kararlar

- **Kategori yapısı:** Bireysel (borç + yatırım birleşik) ve Şirket olarak ikiye indirildi
- **Ana LLM:** Gemini 2.0 Flash (orchestrator)
- **Sub-agent LLM'ler:** OpenRouter üzerinden GPT-4o-mini, Llama3
- **Math:** Saf Python — LLM hesap yapmaz
- **Demo verileri:** Onboarding'de opsiyonel olarak yüklenir

## Bekleyen Kararlar

- [ ] Supabase Auth mu yoksa kendi JWT mi? (Supabase daha hızlı)
- [ ] Ollama local mı yoksa OpenRouter mu? (Demo için OpenRouter daha stabil)
- [ ] Frontend chart kütüphanesi: Recharts mi, Victory mi? (Recharts seçildi)

## Dikkat Edilecekler

- Her faz tamamlandığında `progress.md` güncelle
- RLS politikaları Phase 0'da mutlaka test edilmeli
- Math agent için unit testler Phase 3'ten önce yazılmalı
- Demo veriler `database/demo-data.md`'den alınacak
