# Şirket Kategorisi — Özellik Detayları

> Claude Code için: Şirket kategorisinin tüm sayfaları, bileşenleri ve API endpoint'leri.

---

## Sayfa Yapısı (Next.js App Router)

```
app/(dashboard)/sirket/
├── page.tsx                    → Şirket Dashboard
├── faturalar/
│   ├── page.tsx                → Fatura listesi (filtreli)
│   ├── yeni/page.tsx           → Yeni fatura oluşturma
│   └── [fatura_id]/page.tsx    → Fatura detay
├── nakit-akisi/
│   └── page.tsx                → Nakit akışı + projeksiyon grafiği
├── personel/
│   └── page.tsx                → Personel listesi + maaş bordrosu
└── giderler/
    └── page.tsx                → Sabit gider listesi
```

---

## Şirket Dashboard (page.tsx)

### Özet Kartlar
```typescript
const sirketCards = [
  {
    title: "Bekleyen Tahsilat",
    value: bekleyenToplam,          // ₺363.000
    subtitle: `${bekleyenCount} fatura`,
    color: "blue"
  },
  {
    title: "Gecikmiş Tahsilat",
    value: gecikmisTop lam,         // ₺216.240
    subtitle: `${gecikmisCount} fatura`,
    danger: gecikmisCount > 0,      // kırmızı arka plan
    color: "red"
  },
  {
    title: "Bu Ay Gider",
    value: aylikGiderToplam,        // ₺375.000
    subtitle: `Personel: %${personelOrani}`,
    color: "orange"
  },
  {
    title: "Kasa Bakiyesi",
    value: kasaBakiyesi,            // ₺42.000
    subtitle: kasaBakiyesi < 50000 ? "⚠️ Kritik düşük" : "Normal",
    warning: kasaBakiyesi < 50000,
    color: "purple"
  }
]
```

### Grafikler
```typescript
// 1. Aylık Nakit Akışı (Grouped Bar - Recharts)
// x: son 6 ay, bar1=tahsilat(yeşil), bar2=gider(kırmızı)
// Referans çizgi: sıfır noktası (negatif net = ay zararda)

// 2. Gecikme Haritası (Scatter/Bubble Chart)
// x: gecikme günü, y: tutar TL, r: müşteri riski puanı
// Her nokta bir fatura - hover'da müşteri adı + detay

// 3. 30 Günlük Nakit Projeksiyonu (Line Chart)
// x: günler, y: kümülatif kasa bakiyesi
// Negatife geçen bölgeler kırmızı shaded area

// 4. Gider Dağılımı (Donut Chart)
// Personel / Kira / Fatura / Vergi / Bakım / Diğer
```

---

## Fatura Sayfası

### Fatura Listesi Tablosu
```typescript
const faturaColumns = [
  { key: "fatura_no", label: "Fatura No", primary: true },
  { key: "musteri", label: "Müşteri" },
  { key: "toplam", label: "Toplam (₺)", type: "currency" },
  { key: "vade_tarihi", label: "Vade Tarihi", type: "date" },
  { key: "gecikme_gunu", label: "Gecikme", type: "computed",
    compute: (row) => {
      const diff = daysDiff(today, row.data.vade_tarihi);
      if (diff <= 0) return null;
      return { value: `${diff} gün`, color: diff > 14 ? "red" : "orange" };
    }
  },
  { key: "durum", label: "Durum", type: "select_badge",
    colors: { "Bekliyor": "blue", "Gecikmiş": "red", "Ödendi": "green" }
  },
  { key: "actions", label: "", type: "action_menu",
    items: ["Detay", "Düzenle", "Ödendi İşaretle → HitL", "Sil → HitL"]
  }
]

// Sekme filtresi: [Tümü] [Bekliyor] [Gecikmiş] [Ödendi]
// Özet altı: Toplam bekleyen ₺X | Toplam gecikmiş ₺Y
```

### "Ödendi İşaretle" → HitL Akışı
```typescript
// 1. Kullanıcı action menu'den "Ödendi İşaretle" seçer
// 2. Frontend: WebSocket üzerinden ajan'a gönder:
//    { type: "agent_action", action: "mark_paid", fatura_id: "xxx" }
// 3. Ajan: request_approval_tool çağırır
// 4. Frontend: onay kartı render edilir
// 5. Kullanıcı: "Onayla" → UPDATE sorgusu çalışır
// NOT: Bu akış Chat paneli üzerinden de tetiklenebilir
```

---

## Nakit Akışı Sayfası

### 30 Günlük Projeksiyon
```typescript
// Backend: POST /api/tools/cashflow-projection
// body:
{
  workspace_id: "xxx",
  baslangic_kasasi: 42000,  // mevcut kasa bakiyesi
  gun_sayisi: 30
}

// Response:
{
  gunluk_bakiye: [
    { tarih: "2026-05-18", giris: 0, cikis: 2000, net: -2000, kumülatif: 40000 },
    { tarih: "2026-05-19", giris: 105000, cikis: 0, net: 105000, kumülatif: 145000 },
    // ... 30 gün
  ],
  nakit_acigi_var_mi: true,
  acik_gunler: ["2026-06-10", "2026-06-11"],
  min_bakiye: { tarih: "2026-06-10", bakiye: -8500 },
  oneri: "10 Haziran\'da ₺8.500 nakit açığı riski. Trendyol faturanızı takibe alın."
}

// Frontend render:
// Line chart - kümülatif bakiye
// Negatif bölgeler: kırmızı shaded area + uyarı label
// Hover: günün girişleri ve çıkışları tooltip'te
```

---

## Personel Sayfası

### Maaş Hesaplama Mantığı
```python
# Python'da yapılır, frontend sadece sonucu gösterir
def hesapla_maas(brut_maas: float) -> dict:
    # SGK işçi payı: %14
    sgk_isci = brut_maas * 0.14
    # SGK işveren payı: %15.5
    sgk_isveren = brut_maas * 0.155
    # İşsizlik işçi: %1
    issizlik_isci = brut_maas * 0.01
    # İşsizlik işveren: %2
    issizlik_isveren = brut_maas * 0.02
    
    # Matrah = brüt - SGK işçi - işsizlik işçi
    matrah = brut_maas - sgk_isci - issizlik_isci
    
    # Gelir vergisi (2026 dilimleri - güncel tutulmalı)
    gelir_vergisi = hesapla_gelir_vergisi(matrah)
    
    # Net maaş
    net_maas = brut_maas - sgk_isci - issizlik_isci - gelir_vergisi
    
    # Toplam işveren maliyeti
    isveren_maliyeti = brut_maas + sgk_isveren + issizlik_isveren
    
    return {
        "brut_maas": brut_maas,
        "sgk_isci": sgk_isci,
        "issizlik_isci": issizlik_isci,
        "gelir_vergisi": gelir_vergisi,
        "net_maas": net_maas,
        "sgk_isveren": sgk_isveren,
        "issizlik_isveren": issizlik_isveren,
        "toplam_isveren_maliyeti": isveren_maliyeti
    }
```

---

## API Endpoint'leri (Şirket'e Özel)

```
GET  /api/dashboard/sirket             → özet kartlar + risk skorları
POST /api/tools/cashflow-projection    → 30/60/90 gün nakit akışı
POST /api/tools/maas-hesapla           → brüt→net maaş hesabı
GET  /api/faturalar/gecikme-analizi    → müşteri bazlı gecikme skoru
# NOT: Müşteri risk skoru Business Analyst Agent içi fonksiyon — ayrı HTTP endpoint yok
```

---

## Gecikme ve Risk Hesaplama

```python
def hesapla_musteri_risk_skoru(faturalar: list[dict]) -> str:
    """
    Müşteri risk seviyesi:
    - Düşük: ortalama gecikme < 7 gün
    - Orta: ortalama gecikme 7-15 gün  
    - Yüksek: ortalama gecikme > 15 gün VEYA toplam gecikmiş > ₺50.000
    """
    if not faturalar:
        return "bilinmiyor"
    
    gecikme_gunleri = [f["gecikme_gunu"] for f in faturalar if f["gecikme_gunu"] > 0]
    if not gecikme_gunleri:
        return "dusuk"
    
    ort_gecikme = sum(gecikme_gunleri) / len(gecikme_gunleri)
    toplam_gecikmiş = sum(f["tutar"] for f in faturalar if f["durum"] == "Gecikmiş")
    
    if ort_gecikme > 15 or toplam_gecikmiş > 50000:
        return "yuksek"
    elif ort_gecikme > 7:
        return "orta"
    else:
        return "dusuk"

RISK_COLORS = {"dusuk": "green", "orta": "orange", "yuksek": "red", "bilinmiyor": "gray"}
```
