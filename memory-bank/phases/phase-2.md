# Phase 2: Sirket MVP

**Sure:** 3-4 gun | **Durum:** Devam Ediyor | **Bagimlilik:** Phase 1 tamamlandi

---

## Hedef

Sirket kullanicilarinin fatura yonetimi, nakit akisi takibi, personel maliyeti goruntuleme ve sabit gider izlemesini ayni workspace icinde yapabilmesi.

---

## Bu Fazda Teslim Edilenler

### 2A: Sirket Dashboard
- [x] Sirket genel bakis sayfasi eklendi
- [x] Ozet kartlar backend hesaplariyla beslendi
- [x] Bekleyen tahsilat, gecikmis tahsilat, aylik gider ve kasa bakiyesi gosteriliyor
- [x] Gider dagilimi ve ozet listeler frontend'de render ediliyor

### 2B: Fatura ve Tahsilat
- [x] `frontend/app/(dashboard)/sirket/faturalar/page.tsx` eklendi
- [x] Bekleyen, gecikmis ve odenmis kayitlar icin temel listeleme aktif
- [ ] Gelismis filtreleme
- [ ] "Odendi isaretle" akisi
- [ ] Satir duzenleme ve detay modal'i
- [ ] HitL onayli write akislar

### 2C: Nakit Akisi
- [x] `POST /api/tools/cashflow-projection` endpoint'i eklendi
- [x] Nakit akisi sayfasi projection sonucunu gosteriyor
- [x] Negatif gunler ve gunluk bakiye serisi render ediliyor
- [ ] 60 ve 90 gun secenekleriyle daha gelismis senaryolar
- [ ] "Bu acigi kapatmak icin" agent onerileri

### 2D: Personel
- [x] Personel listesi sayfasi eklendi
- [x] Toplam maas ve isveren maliyeti gorunur hale geldi
- [ ] Yeni personel ekleme / duzenleme akisi
- [ ] Maas tarihcesi

### 2E: Sabit Giderler
- [x] Sabit giderler sayfasi eklendi
- [x] Kategori bazli listeleme ve haftalik odeme ozeti gosteriliyor
- [ ] Gelismis filtreleme
- [ ] Uyari kurallarinin backend ile zenginlestirilmesi

### Onboarding
- [x] Sirket workspace'leri icin demo veri tohumu eklendi
- [x] Asagidaki sistem tablolarina ornek kayitlar yaziliyor:
  - `faturalar`
  - `nakit_akisi`
  - `personel`
  - `sabit_giderler`

---

## Teknik Notlar

### Migration
- Bu fazin mevcut teslimatinda veritabani semasi degismedi
- Bu nedenle yeni Alembic migration uretilmedi
- Deployment oncesi yine de `alembic upgrade head` ile mevcut zincir dogrulanmali

### Hesaplama Mantigi
- Finansal hesaplar LLM yerine Python tool fonksiyonlari ile yapiliyor
- Cashflow projection backend tarafinda deterministik olarak uretiliyor

### Frontend Notu
- TypeScript kontrolu temiz
- ESLint kurulumu repo icinde henuz interaktif olarak tamamlanmamis

---

## Kabul Kriterleri

- [x] Demo verilerle tum sirket sayfalari ilk render aliyor
- [x] Sirket onboarding sonrasi bos ekran yerine dolu modul kartlari geliyor
- [x] Nakit projeksiyonu 30 gunluk cizelge uretiyor
- [ ] "Odendi isaretle" HitL akisi tam calisiyor
- [ ] Gelismis filtreler ve duzenleme aksiyonlari tam
- [ ] Responsive ve deploy smoke test tamamlandi

---

## Sonraki Adimlar

1. Docker ortaminda uctan uca smoke test
2. Fatura aksiyonlari ve write onay akislari
3. Deploy hazirliklari ve Phase 2 sertlestirme
