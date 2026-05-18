# Finva - Ilerleme Takibi

> Her phase tamamlandiginda veya anlamli bir teslimat yapildiginda guncelle.
> `Tamamlandi`, `Devam Ediyor`, `Planlandi` durumlarini gercek proje durumuna gore koru.

---

## Faz Durumu

| Faz | Aciklama | Durum |
|-----|----------|-------|
| Phase 0 | Temel Altyapi (Docker, DB, Auth, Onboarding) | Tamamlandi |
| Phase 1 | Bireysel MVP (tablolar, dashboard, grafikler) | Tamamlandi |
| Phase 2 | Sirket MVP (fatura, nakit akisi, personel, sabit giderler) | Devam Ediyor |
| Phase 3 | Ajan Zekasi (WebSocket, LangGraph, tum ajanlar) | Planlandi |
| Phase 4 | Demo & Polish (senaryo, UI, deploy, juri hazirligi) | Planlandi |

---

## Tamamlananlar

### Phase 0 - Temel Altyapi
- Docker compose tabanli lokal stack kuruldu
- FastAPI, Next.js, Redis, PostgreSQL, Celery ve Adminer servislari tanimlandi
- Auth, onboarding, RLS, middleware ve temel migration zinciri tamamlandi
- Frontend shell, route protection ve temel state yonetimi kuruldu

### Phase 1 - Bireysel MVP
- Dinamik tablo/kolon/satir CRUD akislarinin backend'i tamamlandi
- Bireysel dashboard, borclar, yatirim ve butce ekranlari eklendi
- Math tool endpoint'leri ve Python hesap araclari baglandi
- Kritik onboarding, redirect, JSONB cast ve schema uyumsuzlugu bug'lari cozuldu

### Phase 2 - Ilk Teslimat
- Sirket dashboard genel bakis sayfasi eklendi
- Sirket modulleri icin ilk UI sayfalari eklendi:
  - `sirket`
  - `sirket/faturalar`
  - `sirket/nakit-akisi`
  - `sirket/personel`
  - `sirket/sabit-giderler`
- Sirket dashboard metrikleri backend tarafinda hesaplanir hale getirildi
- `POST /api/tools/cashflow-projection` endpoint'i eklendi
- Sirket onboarding demo verisi eklendi; yeni sirket workspace'i dolu aciliyor

---

## Devam Edenler

### Phase 2 - Sirket MVP
- Fatura satir aksiyonlari ve "Odendi isaretle" akisi eksik
- Gecikme gunu gibi detay hesaplamalar ve daha zengin filtreler eksik
- Personel ekraninda olusturma/duzenleme akislarinin tamamlama isi bekliyor
- Sabit giderler ve nakit akisi ekranlarinda ileri seviye aksiyonlar ve agent onerileri bekliyor
- Docker uzerinde uctan uca smoke test ve deploy dogrulamasi suruyor

---

## Son Commit'ler

```text
31372ca feat(onboarding): seed company phase 2 demo data
0132f10 feat(dashboard): add company phase 2 workspace views
281d9a9 fix: user_rows INSERT'ten created_by kolonu kaldirildi
0ee5d54 fix: SQLAlchemy text() named params ile ::jsonb cast cakismasi
10cd09c fix: 3 kritik backend hatasi duzeltildi
b0f8af7 feat(phase-1): bireysel MVP - tablo CRUD, dashboard, math tools
```

---

## Bilinen Teknik Notlar

| Konu | Not |
|------|-----|
| Migration | Phase 2 ilk teslimatta sema degisimi yok, bu nedenle yeni Alembic revision uretilmedi |
| Frontend lint | `next lint` ilk calistirmada interaktif ESLint kurulumu istiyor |
| Demo veri | Sirket onboarding artik demo fatura, nakit akisi, personel ve sabit gider kayitlari uretiyor |
| Hesaplama | Nakit projeksiyonu saf Python araci ile yapiliyor |

---

## Sonraki Adim

1. Docker stack'i kaldirip `alembic upgrade head` ile migration durumunu dogrulamak
2. Sirket ekranlarinda satir aksiyonlarini ve onay akislarini tamamlamak
3. Deploy ve demo kontrol listesine gore Phase 2'yi sertlestirmek
