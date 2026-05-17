# Phase 2: Şirket MVP

**Süre:** 3-4 gün | **Durum:** 🔲 Planlandı | **Bağımlılık:** Phase 1 tamamlanmış olmalı

---

## Hedef

Şirket kategorisindeki kullanıcıların fatura yönetimi, nakit akışı takibi, personel maaş hesabı ve sabit gider yönetimini yapabilmesi. Phase 1'in dinamik tablo altyapısı kullanılır.

---

## 2A: Şirket Dashboard

### Özet Kartlar (üst satır)
```
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│ Bekleyen        │ │ Gecikmiş 🔴     │ │ Bu Ay Gider     │ │ Kasa Bakiyesi   │
│ Tahsilat        │ │ Tahsilat        │ │                 │ │                 │
│ ₺363.000        │ │ ₺216.240        │ │ ₺375.000        │ │ ₺42.000 ⚠️      │
│ 2 fatura        │ │ 2 fatura        │ │ Personel: %72   │ │ Kritik düşük    │
└─────────────────┘ └─────────────────┘ └─────────────────┘ └─────────────────┘
```

**Kasa Bakiyesi uyarı kuralı:** Kasanın ayın toplam sabit giderini karşılayamayacağı hesaplanırsa kırmızı, %150 altıysa sarı, üzeriyse yeşil.

### Grafikler
```
[Nakit Akışı — 6 Ay]                  [Gider Dağılımı]
Grouped Bar Chart:                     Donut Chart:
x: aylar                               Personel %72
bar1: Tahsilat (yeşil)                 Kira %12
bar2: Gider (kırmızı)                  Fatura %8
Negatif net aylar kırmızı              Vergi %5
                                       Diğer %3

[30 Gün Nakit Projeksiyonu]            [Bu Hafta Ödenecekler]
Line Chart - kümülatif bakiye          Sıralı liste:
Negatif bölgeler shaded kırmızı        • Elektrik ₺28.000 (15 Haz)
Hover: o günün giriş/çıkışları         • SGK ₺52.000 (23 Haz)
```

---

## 2B: Fatura & Tahsilat Sayfası

### Checklist
- [ ] `GET /api/tables/{faturalar_id}/rows` — filtre: durum, müşteri, tarih aralığı
- [ ] Tablo grid: fatura no, müşteri, tutar, vade, gecikme günü (computed), durum (badge)
- [ ] Gecikme günü renk kodlama: 0=yeşil, 1-7=turuncu, 8-14=turuncu koyu, 15+=kırmızı
- [ ] Durum filtre sekmeleri: [Tümü] [Bekliyor] [Gecikmiş] [Ödendi]
- [ ] Özet alt banner: "Toplam bekleyen: ₺363.000 | Gecikmiş: ₺216.240"
- [ ] "Yeni Fatura" butonu → AddRowModal (fatura şablonuyla)
- [ ] Satır action menu: Detay, Düzenle, "Ödendi İşaretle" (→ HitL), Sil (→ HitL)
- [ ] "Ödendi İşaretle" → `request_approval_tool` → onay kartı → durum güncellenir
- [ ] Fatura detay modal: tüm alanlar + müşteri geçmişi

### Gecikme Hesaplama (Backend)
```python
# user_rows'dan rows çekilirken computed field ekle:
def compute_gecikme(row: dict) -> dict:
    vade = date.fromisoformat(row["data"].get("vade_tarihi", ""))
    durum = row["data"].get("durum", "")
    if durum == "Ödendi":
        gecikme = 0
    else:
        gecikme = max(0, (date.today() - vade).days)
    row["computed"] = {"gecikme_gunu": gecikme}
    return row
```

---

## 2C: Nakit Akışı Sayfası

### Checklist
- [ ] `POST /api/tools/cashflow-projection` çağrısı (30 gün default)
- [ ] Kasa bakiyesi input (başlangıç değeri, kullanıcı girer)
- [ ] Gün sayısı selector: [30 Gün] [60 Gün] [90 Gün]
- [ ] Line chart: kümülatif bakiye, negatif bölgeler kırmızı shaded area
- [ ] Negatif günler altında uyarı listesi
- [ ] "Bu açığı kapatmak için" önerisi (Business Analyst Agent çıktısı)
- [ ] Beklenen tahsilatlar tablosu (tarih sıralı)
- [ ] Planlanan ödemeler tablosu (tarih sıralı)

---

## 2D: Personel & Maaş Sayfası

### Checklist
- [ ] Personel listesi grid: ad, pozisyon, brüt maaş, net maaş, SGK, toplam maliyet
- [ ] Net maaş ve kesintiler `POST /api/tools/maas-hesapla` ile hesaplanır (backend Python)
- [ ] Tablo özet: toplam net ödeme, toplam işveren maliyeti, SGK + vergi yükü
- [ ] "SGK Ödeme Tarihi" uyarı banner (her ayın 23'ü)
- [ ] "Vergi Beyannamesi" uyarı banner (26'sı)
- [ ] Yeni personel ekle → brüt girilince net otomatik hesaplanır (API call)
- [ ] Maaş tarihçesi (V2)

---

## 2E: Sabit Giderler Sayfası

### Checklist
- [ ] Gider listesi: gider adı, kategori (badge), tutar, ödeme günü, tekrarlayan
- [ ] Kategori filtresi: [Tümü] [Kira] [Fatura] [Vergi] [Bakım] [Diğer]
- [ ] Aylık toplam özet kartı
- [ ] Pasta grafik: kategori dağılımı
- [ ] "Bu Hafta Ödenecekler" yan panel: ödeme günü <= today+7 olan giderler
- [ ] Ödeme tarihi geçmiş ama ödenmemiş olarak işaretlenmemiş giderler → uyarı

---

## Kabul Kriterleri

- [ ] Demo verilerle tüm şirket sayfaları doğru render edilir
- [ ] Gecikme günü hesabı bugünün tarihiyle doğru çalışır
- [ ] "Ödendi İşaretle" HitL akışı çalışır (onay kartı gösterilir, kabul/ret çalışır)
- [ ] Nakit projeksiyonu 30 günlük chart render edilir
- [ ] Maaş hesabı brüt → net doğru hesaplar (Excel ile karşılaştırma)
- [ ] Responsive: tablet boyutunda dashboard düzgün görünür
