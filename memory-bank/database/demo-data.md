# Finva — Demo Verileri

Demo veriler, kullanıcı onboarding sırasında "Demo verilerle başlamak ister misiniz?" seçeneğiyle yüklenir.

---

## BİREYSEL KATEGORİ DEMO VERİLERİ

### Demo Kullanıcı Profili
```
Ad: Ahmet Yılmaz
Email: demo@finva.app
Kategori: Bireysel
Modüller: Borç Takibi + Yatırım Portföyü + Kişisel Bütçe
Aylık Gelir: 45.000 TL
```

### Tablo: krediler
```json
[
  {
    "banka": "Garanti Bankası",
    "kredi_turu": "Konut",
    "anapara": 850000,
    "aylik_faiz_orani": 2.89,
    "vade_ay": 120,
    "kalan_taksit": 84,
    "aylik_taksit": 12420.50,
    "kalan_bakiye": 682000,
    "olusturma_tarihi": "2019-03-15",
    "durum": "Aktif"
  },
  {
    "banka": "Yapı Kredi",
    "kredi_turu": "Taşıt",
    "anapara": 380000,
    "aylik_faiz_orani": 3.15,
    "vade_ay": 48,
    "kalan_taksit": 22,
    "aylik_taksit": 9834.20,
    "kalan_bakiye": 195000,
    "olusturma_tarihi": "2022-11-01",
    "durum": "Aktif"
  },
  {
    "banka": "Halkbank",
    "kredi_turu": "İhtiyaç",
    "anapara": 120000,
    "aylik_faiz_orani": 4.50,
    "vade_ay": 36,
    "kalan_taksit": 14,
    "aylik_taksit": 4210.80,
    "kalan_bakiye": 52000,
    "olusturma_tarihi": "2023-07-20",
    "durum": "Aktif"
  }
]
```
**Özet:** 3 aktif kredi | Toplam kalan borç: ₺929.000 | Aylık toplam taksit: ₺26.465,50

---

### Tablo: kredi_kartlari
```json
[
  {
    "kart_adi": "Bonus Card Platinum",
    "banka": "Garanti Bankası",
    "limit": 80000,
    "guncel_borc": 23450,
    "ekstre_tarihi": 15,
    "son_odeme_tarihi": "2026-06-10",
    "asgari_odeme": 2345
  },
  {
    "kart_adi": "World Elite",
    "banka": "Yapı Kredi",
    "limit": 60000,
    "guncel_borc": 8920,
    "ekstre_tarihi": 22,
    "son_odeme_tarihi": "2026-06-17",
    "asgari_odeme": 892
  },
  {
    "kart_adi": "Miles & Smiles",
    "banka": "İş Bankası",
    "limit": 45000,
    "guncel_borc": 0,
    "ekstre_tarihi": 5,
    "son_odeme_tarihi": "2026-05-31",
    "asgari_odeme": 0
  }
]
```

---

### Tablo: yatirimlar
```json
[
  {
    "varlik_turu": "Hisse Senedi",
    "sembol": "THYAO",
    "sirket_adi": "Türk Hava Yolları",
    "sektor": "Havacılık",
    "adet": 1500,
    "alis_fiyati": 235.40,
    "alis_tarihi": "2024-08-15",
    "guncel_fiyat": 312.80,
    "platform": "BIST"
  },
  {
    "varlik_turu": "Hisse Senedi",
    "sembol": "ASELS",
    "sirket_adi": "Aselsan",
    "sektor": "Savunma",
    "adet": 800,
    "alis_fiyati": 89.50,
    "alis_tarihi": "2024-06-01",
    "guncel_fiyat": 127.60,
    "platform": "BIST"
  },
  {
    "varlik_turu": "Hisse Senedi",
    "sembol": "EREGL",
    "sirket_adi": "Ereğli Demir Çelik",
    "sektor": "Metal",
    "adet": 2000,
    "alis_fiyati": 48.20,
    "alis_tarihi": "2025-01-10",
    "guncel_fiyat": 44.80,
    "platform": "BIST"
  },
  {
    "varlik_turu": "Kripto",
    "sembol": "BTC",
    "sirket_adi": "Bitcoin",
    "sektor": "Kripto",
    "adet": 0.25,
    "alis_fiyati": 2850000,
    "alis_tarihi": "2024-11-20",
    "guncel_fiyat": 3420000,
    "platform": "Binance"
  },
  {
    "varlik_turu": "Kripto",
    "sembol": "ETH",
    "sirket_adi": "Ethereum",
    "sektor": "Kripto",
    "adet": 2.5,
    "alis_fiyati": 98000,
    "alis_tarihi": "2025-02-14",
    "guncel_fiyat": 115000,
    "platform": "Binance"
  },
  {
    "varlik_turu": "Döviz",
    "sembol": "USD",
    "sirket_adi": "Amerikan Doları",
    "sektor": "Döviz",
    "adet": 5000,
    "alis_fiyati": 32.40,
    "alis_tarihi": "2025-03-01",
    "guncel_fiyat": 38.20,
    "platform": "Banka"
  },
  {
    "varlik_turu": "Altın",
    "sembol": "ALTIN",
    "sirket_adi": "Gram Altın",
    "sektor": "Emtia",
    "adet": 50,
    "alis_fiyati": 2820,
    "alis_tarihi": "2024-09-01",
    "guncel_fiyat": 3650,
    "platform": "Banka"
  }
]
```

**Portföy Özeti:**
```
THYAO:  1500 x ₺312.80 = ₺469.200  (+₺116.100 / +32.8%)
ASELS:   800 x ₺127.60 = ₺102.080  (+₺30.480 / +42.6%)
EREGL:  2000 x ₺44.80  = ₺89.600   (-₺6.800  / -7.1%)
BTC:    0.25 x ₺3.42M  = ₺855.000  (+₺142.500 / +20.0%)
ETH:     2.5 x ₺115K   = ₺287.500  (+₺42.500 / +17.3%)
USD:    5000 x ₺38.20  = ₺191.000  (+₺29.000 / +17.9%)
Altın:    50 x ₺3.650  = ₺182.500  (+₺41.500 / +29.4%)
─────────────────────────────────────────────────
Toplam Değer: ₺2.176.880
Toplam Maliyet: ₺1.781.500
Net Kar: ₺395.380 (+22.2%)
```

---

### Tablo: gelir_gider
```json
[
  {"tarih": "2026-05-01", "kategori": "Gelir", "aciklama": "Maaş", "tutar": 45000, "tekrarlayan": true, "periyot": "aylik"},
  {"tarih": "2026-05-03", "kategori": "Kira", "aciklama": "Daire Kirası", "tutar": -12000, "tekrarlayan": true, "periyot": "aylik"},
  {"tarih": "2026-05-05", "kategori": "Fatura", "aciklama": "Elektrik", "tutar": -480, "tekrarlayan": true, "periyot": "aylik"},
  {"tarih": "2026-05-05", "kategori": "Fatura", "aciklama": "Doğalgaz", "tutar": -320, "tekrarlayan": true, "periyot": "aylik"},
  {"tarih": "2026-05-05", "kategori": "Fatura", "aciklama": "Su", "tutar": -180, "tekrarlayan": true, "periyot": "aylik"},
  {"tarih": "2026-05-08", "kategori": "Market", "aciklama": "Migros", "tutar": -2840, "tekrarlayan": false},
  {"tarih": "2026-05-10", "kategori": "Ulaşım", "aciklama": "Akbil Yükleme", "tutar": -500, "tekrarlayan": false},
  {"tarih": "2026-05-12", "kategori": "Eğlence", "aciklama": "Netflix + Spotify", "tutar": -380, "tekrarlayan": true, "periyot": "aylik"},
  {"tarih": "2026-05-15", "kategori": "Kredi Taksiti", "aciklama": "Garanti Konut Kredisi", "tutar": -12420.50, "tekrarlayan": true},
  {"tarih": "2026-05-15", "kategori": "Kredi Taksiti", "aciklama": "Yapı Kredi Taşıt", "tutar": -9834.20, "tekrarlayan": true},
  {"tarih": "2026-05-20", "kategori": "Sağlık", "aciklama": "Özel Hastane Muayene", "tutar": -650, "tekrarlayan": false},
  {"tarih": "2026-05-25", "kategori": "Kredi Taksiti", "aciklama": "Halkbank İhtiyaç Kredisi", "tutar": -4210.80, "tekrarlayan": true}
]
```

**Aylık Özet:**
```
Toplam Gelir:         ₺45.000
Toplam Gider:         ₺43.815,50
  - Kredi Taksitleri: ₺26.465,50 (%58.8 gider payı)
  - Yaşam Giderleri:  ₺17.350,00
Net Tasarruf:          ₺1.184,50 (%2.6 tasarruf oranı ⚠️ düşük)
Borç/Gelir Oranı:       %58.8 (max %40 önerilir ⚠️)
```

---

## ŞİRKET KATEGORİSİ DEMO VERİLERİ

### Demo Şirket Profili
```
Şirket: Yılmaz Tekstil San. Tic. Ltd. Şti.
Kuruluş: 2018
Sektör: Tekstil
Çalışan: 15 kişi
Aylık Ciro: ~450.000 TL
```

### Tablo: faturalar
```json
[
  {
    "fatura_no": "FTR-2026-0124",
    "musteri": "Özkan Giyim A.Ş.",
    "aciklama": "Mayıs Koleksiyon Siparişi",
    "tutar": 87500,
    "kdv_orani": 20,
    "kdv_tutari": 17500,
    "toplam": 105000,
    "duzenleme_tarihi": "2026-05-01",
    "vade_tarihi": "2026-05-31",
    "durum": "Bekliyor",
    "gecikme_gunu": 0
  },
  {
    "fatura_no": "FTR-2026-0118",
    "musteri": "Mavi Moda Ltd.",
    "aciklama": "Nisan Sipariş Bakiyesi",
    "tutar": 54200,
    "kdv_orani": 20,
    "kdv_tutari": 10840,
    "toplam": 65040,
    "duzenleme_tarihi": "2026-04-10",
    "vade_tarihi": "2026-05-10",
    "durum": "Gecikmiş",
    "gecikme_gunu": 7
  },
  {
    "fatura_no": "FTR-2026-0109",
    "musteri": "Trendyol Mağazacılık",
    "aciklama": "Hazır Giyim Toptan",
    "tutar": 126000,
    "kdv_orani": 20,
    "kdv_tutari": 25200,
    "toplam": 151200,
    "duzenleme_tarihi": "2026-03-25",
    "vade_tarihi": "2026-04-25",
    "durum": "Gecikmiş",
    "gecikme_gunu": 22
  },
  {
    "fatura_no": "FTR-2026-0098",
    "musteri": "Koton Perakende A.Ş.",
    "aciklama": "İlkbahar Koleksiyonu",
    "tutar": 215000,
    "kdv_orani": 20,
    "kdv_tutari": 43000,
    "toplam": 258000,
    "duzenleme_tarihi": "2026-04-15",
    "vade_tarihi": "2026-06-15",
    "durum": "Bekliyor",
    "gecikme_gunu": 0
  }
]
```

**Tahsilat Durumu:**
```
Toplam Bekleyen Tahsilat:    ₺579.240
  - Vadesi gelmemiş:         ₺363.000 (2 fatura)
  - Gecikmiş (7 gün):        ₺65.040  (Mavi Moda) ⚠️
  - Gecikmiş (22 gün):       ₺151.200 (Trendyol) 🔴
```

### Tablo: personel
```json
[
  {"ad_soyad": "Mehmet Kaya", "pozisyon": "Üretim Şefi", "brut_maas": 35000, "net_maas": 27580, "sgk_isci": 3325, "sgk_isveren": 4025, "baslangic_tarihi": "2018-03-01"},
  {"ad_soyad": "Ayşe Demir", "pozisyon": "Kalite Kontrol", "brut_maas": 28000, "net_maas": 21890, "sgk_isci": 2660, "sgk_isveren": 3220, "baslangic_tarihi": "2019-06-15"},
  {"ad_soyad": "Hasan Yıldız", "pozisyon": "Makine Operatörü", "brut_maas": 22000, "net_maas": 17125, "sgk_isci": 2090, "sgk_isveren": 2530, "baslangic_tarihi": "2020-09-01"},
  {"ad_soyad": "Fatma Şahin", "pozisyon": "Muhasebe", "brut_maas": 32000, "net_maas": 25120, "sgk_isci": 3040, "sgk_isveren": 3680, "baslangic_tarihi": "2019-01-15"},
  {"ad_soyad": "Ali Çelik", "pozisyon": "Satış Müdürü", "brut_maas": 42000, "net_maas": 33140, "sgk_isci": 3990, "sgk_isveren": 4830, "baslangic_tarihi": "2018-07-01"}
]
```
*(15 çalışanın 5'i gösterildi. Toplam aylık net maaş ödemesi: ~₺198.000 | Toplam işveren maliyeti: ~₺268.500)*

### Tablo: sabit_giderler
```json
[
  {"gider_adi": "Fabrika Kirası", "tutar": 45000, "kategori": "Kira", "odeme_gunu": 1, "tekrarlayan": true},
  {"gider_adi": "Elektrik", "tutar": 28000, "kategori": "Fatura", "odeme_gunu": 15, "tekrarlayan": true},
  {"gider_adi": "Doğalgaz", "tutar": 12000, "kategori": "Fatura", "odeme_gunu": 15, "tekrarlayan": true},
  {"gider_adi": "İnternet & Telefon", "tutar": 2800, "kategori": "Fatura", "odeme_gunu": 10, "tekrarlayan": true},
  {"gider_adi": "Muhasebe Hizmeti", "tutar": 8500, "kategori": "Profesyonel Hizmet", "odeme_gunu": 5, "tekrarlayan": true},
  {"gider_adi": "Makine Bakım Sözleşmesi", "tutar": 6500, "kategori": "Bakım", "odeme_gunu": 20, "tekrarlayan": true},
  {"gider_adi": "SGK İşveren Payı", "tutar": 52000, "kategori": "Yasal Yükümlülük", "odeme_gunu": 23, "tekrarlayan": true},
  {"gider_adi": "KDV Beyannamesi", "tutar": 38000, "kategori": "Vergi", "odeme_gunu": 26, "tekrarlayan": true}
]
```

---

## Dashboard Grafik Verileri (Frontend için hazır)

### Bireysel — Borç Azalma Grafiği (6 aylık)
```json
{
  "chart_type": "area",
  "title": "Toplam Borç Azalması",
  "data": [
    {"ay": "Aralık 2025", "toplam_borc": 1020000},
    {"ay": "Ocak 2026",   "toplam_borc": 993500},
    {"ay": "Şubat 2026",  "toplam_borc": 966800},
    {"ay": "Mart 2026",   "toplam_borc": 955100},
    {"ay": "Nisan 2026",  "toplam_borc": 942300},
    {"ay": "Mayıs 2026",  "toplam_borc": 929000}
  ]
}
```

### Bireysel — Portföy Dağılımı
```json
{
  "chart_type": "pie",
  "title": "Portföy Dağılımı",
  "data": [
    {"name": "Hisse Senedi", "value": 660880, "percentage": 30.4},
    {"name": "Kripto",       "value": 1142500, "percentage": 52.5},
    {"name": "Döviz",        "value": 191000,  "percentage": 8.8},
    {"name": "Altın",        "value": 182500,  "percentage": 8.3}
  ]
}
```

### Şirket — Aylık Nakit Akışı
```json
{
  "chart_type": "bar",
  "title": "Son 6 Ay Nakit Akışı",
  "data": [
    {"ay": "Aralık 2025", "tahsilat": 380000, "gider": 342000, "net": 38000},
    {"ay": "Ocak 2026",   "tahsilat": 290000, "gider": 358000, "net": -68000},
    {"ay": "Şubat 2026",  "tahsilat": 425000, "gider": 338000, "net": 87000},
    {"ay": "Mart 2026",   "tahsilat": 510000, "gider": 365000, "net": 145000},
    {"ay": "Nisan 2026",  "tahsilat": 380000, "gider": 370000, "net": 10000},
    {"ay": "Mayıs 2026",  "tahsilat": 220000, "gider": 375000, "net": -155000}
  ],
  "insight": "Mayıs ayında gecikmiş tahsilatlar nedeniyle nakit açığı riski yüksek! 🔴"
}
```
