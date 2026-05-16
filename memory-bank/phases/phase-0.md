# Phase 0: Temel Altyapı

**Süre:** 3-4 gün | **Durum:** 🔲 Planlandı

---

## Hedef
Tüm projenin üzerine inşa edileceği temel altyapıyı kurmak. Bu faz tamamlanmadan diğer fazlara geçilmez.

## Teslim Edilecekler (Deliverables)

### Backend
- [ ] FastAPI projesi kurulumu (Docker + Poetry)
- [ ] PostgreSQL bağlantısı + SQLAlchemy async setup
- [ ] Alembic migration sistemi
- [ ] `schema.md`'deki tüm tabloların migration'larla oluşturulması
- [ ] Row-Level Security politikalarının aktif edilmesi
- [ ] JWT auth sistemi (register, login, logout, refresh)
- [ ] RLS context middleware
- [ ] Rate limiting (Redis)
- [ ] Health check endpoint

### Frontend
- [ ] Next.js 14 projesi kurulumu (TypeScript + Tailwind + shadcn/ui)
- [ ] Ana layout: Sol panel (280px) + İçerik alanı + Sağ chat paneli (380px)
- [ ] Auth sayfaları: Login + Register (form validation)
- [ ] Route koruması (middleware.ts)
- [ ] TanStack Query kurulumu
- [ ] Zustand store'ları

### Onboarding
- [ ] Kategori seçim ekranı (Bireysel / Şirket)
- [ ] Modül seçim ekranı (multi-select checkboxlar)
- [ ] Demo veri yükleme seçeneği
- [ ] Şablondan tablo oluşturma mantığı (backend)

## Teknik Notlar
- Docker Compose: PostgreSQL 16 + Redis 7 + FastAPI + Next.js
- Tüm DB şeması `database/schema.md`'de tanımlı
- Onboarding şablonları `database/demo-data.md`'de JSON olarak mevcut

## Kabul Kriterleri
- Kullanıcı kayıt olup giriş yapabilmeli
- Onboarding'i tamamlayıp dashboard'a yönlendirilmeli
- Demo veriler yüklenmiş olmalı
- RLS testi: kullanıcı A, kullanıcı B'nin verisine erişememeli
