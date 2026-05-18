# Finva - Aktif Baglam (Active Context)

> Bu dosya her ajan oturumunda `projectbrief.md` sonrasinda okunur.
> Her phase tamamlandiginda veya anlamli ilerleme kaydedildiginde guncellenir.

---

## Su Anki Durum

| Alan | Deger |
|------|-------|
| **Aktif Faz** | Phase 2 - Sirket MVP |
| **Durum** | Phase 2 ilk calisan dilimi tamamlandi - dashboard ve temel sirket sayfalari aktif |
| **Son Guncelleme** | 18 Mayis 2026 |
| **Son Commit** | `31372ca` - `feat(onboarding): seed company phase 2 demo data` |
| **Aktif Branch** | `feat/phase-2-ve-deploy` |
| **Sonraki Adim** | Sirket modullerinde satir aksiyonlari, durum guncelleme akislari ve deploy/dogrulama |

---

## Bu Oturumda Tamamlanan Isler

### Backend
- `backend/app/api/dashboard.py` sirket workspace'i icin ozet kartlari ve dagilim hesaplariyla guncellendi
- `backend/app/api/tools_api.py` icine `POST /api/tools/cashflow-projection` eklendi
- `backend/app/tools/portfolio_math.py` icine `calculate_cashflow_projection` araci eklendi
- `backend/app/api/onboarding.py` sirket onboarding demo verisi uretecek sekilde genisletildi

### Frontend
- `frontend/app/(dashboard)/sirket/page.tsx` genel bakis sayfasi eklendi
- `frontend/app/(dashboard)/sirket/faturalar/page.tsx` eklendi
- `frontend/app/(dashboard)/sirket/nakit-akisi/page.tsx` eklendi
- `frontend/app/(dashboard)/sirket/personel/page.tsx` eklendi
- `frontend/app/(dashboard)/sirket/sabit-giderler/page.tsx` eklendi
- `frontend/components/sirket/shared.tsx` ortak KPI, tablo ve badge bilesenleri icin eklendi
- `frontend/lib/api.ts` sirket dashboard ve cashflow projection istemcileriyle guncellendi

### Dogrulananlar
- `python -m py_compile` ile Phase 2 backend dosyalari derleme seviyesinde dogrulandi
- `npm exec tsc -- --noEmit` ile frontend TypeScript strict kontrolu gecti
- `next lint` henuz interaktif ESLint kurulumu istedigi icin otomatik calistirilamadi

---

## Onemli Teknik Notlar

### Migration Durumu
- Bu oturumdaki degisiklikler tablo semasini degistirmedi
- Bu nedenle yeni Alembic migration uretilmedi
- Yine de deployment/test oncesi `alembic upgrade head` ile mevcut migration zincirinin guncel oldugu dogrulanmali

### Sirket Demo Verisi
- `load_demo_data=True` ve `category == "sirket"` oldugunda onboarding artik su sistem tablolarina ornek veri atiyor:
  - `faturalar`
  - `nakit_akisi`
  - `personel`
  - `sabit_giderler`
- Boylesiyle yeni bir sirket workspace'i bos acilmiyor

### Cashflow Projection
- Hesap saf Python araciyla yapiliyor, LLM hesap yapmiyor
- Giris olarak beklenen tahsilatlar, planli odemeler ve baslangic kasa bakiyesi kullaniliyor
- Cikti gunluk bakiye serisi, net degisimler ve negatif gun uyari listesi iceriyor

---

## Sonraki Mantikli Isler

1. Faturalar ekranina "Odendi isaretle" ve duzenleme aksiyonlarini eklemek
2. Gecikme gunu ve tahsilat durumlari icin backend destekli hesaplamalari genisletmek
3. Docker uzerinde tam smoke test ve deploy hazirliklarini tamamlamak
