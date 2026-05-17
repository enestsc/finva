# Bireysel Kategori — Özellik Detayları

> Claude Code için: Bireysel kategorinin tüm sayfaları, bileşenleri ve API endpoint'leri burada.

---

## Sayfa Yapısı (Next.js App Router)

```
app/(dashboard)/bireysel/
├── page.tsx                    → Bireysel Dashboard
├── borclar/
│   ├── page.tsx                → Krediler + Kredi Kartları ana sayfa
│   ├── [kredi_id]/page.tsx     → Kredi detay (amortisman tablosu)
│   └── simulasyon/page.tsx     → Erken ödeme simülatörü
├── yatirim/
│   ├── page.tsx                → Portföy özet + pozisyon listesi
│   ├── [pozisyon_id]/page.tsx  → Pozisyon detay
│   └── islemler/page.tsx       → İşlem geçmişi
└── butce/
    └── page.tsx                → Gelir-gider takibi
```

---

## Bireysel Dashboard (page.tsx)

### Özet Kartlar (üst satır)
```typescript
// Sırayla soldan sağa:
const summaryCards = [
  {
    title: "Toplam Borç",
    value: sumKalanBakiye,         // ₺929.000
    subtitle: `${activeKrediCount} aktif kredi`,
    trend: "down",                  // azalıyor = iyi
    color: "blue"
  },
  {
    title: "Aylık Taksit",
    value: sumAylikTaksit,          // ₺26.465
    subtitle: `Gelirin %${debtIncomeRatio}`,
    warning: debtIncomeRatio > 40,  // kırmızı uyarı
    color: "orange"
  },
  {
    title: "Portföy Değeri",
    value: totalPortfolioValue,     // ₺2.176.880
    subtitle: `+%${totalReturn} getiri`,
    trend: "up",
    color: "green"
  },
  {
    title: "Net Tasarruf",
    value: netSavings,              // ₺1.184
    subtitle: `Gelirin %${savingsRate}`,
    warning: savingsRate < 10,
    color: "purple"
  }
]
```

### Grafikler
```typescript
// 1. Borç Azalma Grafiği (Area Chart - Recharts)
// x: aylar (son 6 ay), y: toplam kalan borç TL
// Veri: her ayın sonunda snapshot alınır → user_rows'da monthly_snapshot tablosu

// 2. Portföy Dağılımı (Pie Chart - Recharts)
// segments: Hisse / Kripto / Döviz / Altın
// veri: varlik_turu bazlı SUM(guncel_fiyat * adet)

// 3. Gelir-Gider (Bar Chart - grouped)
// x: son 6 ay, y: TL; bar1=gelir, bar2=gider
// veri: gelir_gider tablosundan aylık grup

// 4. Yaklaşan Ödemeler (Timeline List)
// önümüzdeki 90 gün içindeki kredi taksitleri + kart son ödemeleri
// renk: 0-7 gün=kırmızı, 8-14 gün=turuncu, 15+=yeşil
```

---

## Borç & Kredi Sayfaları

### Kredi Listesi Tablosu
```typescript
// Kolonlar (gösterim sırası):
const krediColumns = [
  { key: "banka", label: "Banka", primary: true },
  { key: "kredi_turu", label: "Tür", type: "badge" },
  { key: "kalan_bakiye", label: "Kalan Bakiye", type: "currency" },
  { key: "aylik_taksit", label: "Aylık Taksit", type: "currency" },
  { key: "kalan_taksit", label: "Kalan Taksit", type: "number", suffix: " ay" },
  { key: "aylik_faiz_orani", label: "Faiz Oranı", type: "percentage" },
  { key: "durum", label: "Durum", type: "select_badge",
    colors: { "Aktif": "blue", "Ödendi": "green", "Gecikmiş": "red" }
  },
  { key: "actions", label: "", type: "action_menu" }
]

// Tablo altı özet satırı:
// TOPLAM | - | ₺929.000 | ₺26.465/ay | - | - | -
```

### Kredi Detay Sayfası (/borclar/[kredi_id])
```typescript
// İçerik:
// 1. Üst kart: banka, tür, anapara, kalan bakiye, bitiş tarihi
// 2. "Amortisman Tablosu" bölümü:
//    Backend: POST /api/tools/amortization
//    body: { anapara, aylik_faiz_orani, vade_ay, baslangic_tarihi }
//    → Python math agent çalışır → tam schedule döner
//    Tablo: taksit no, tarih, anapara payı, faiz payı, kalan bakiye
// 3. Stacked Area Chart: anapara payı vs faiz payı zaman içinde
// 4. "Erken Ödeme Simülatörü" accordion bölümü
```

### Erken Ödeme Simülatörü
```typescript
// Input: ekstra ödeme tutarı (₺ input)
// Strateji: [Avalanche] [Snowball] radio
// Backend: POST /api/tools/payoff-strategy
//   body: { ekstra_odeme: 20000, strateji: "avalanche" }
// Output:
//   - Öncelik sırası (hangi krediyi önce öde)
//   - Toplam faiz tasarrufu: ₺47.320
//   - Kapanış tarihi farkı: 18 ay erken
//   - Karşılaştırma tablosu: Orijinal vs Avalanche vs Snowball
```

---

## Yatırım Portföyü Sayfaları

### Portföy Ana Sayfa
```typescript
// Sekme filtresi: [Tüm] [Hisse] [Kripto] [Döviz & Altın]

// Her pozisyon satırı:
{
  sembol: "THYAO",
  sirket_adi: "Türk Hava Yolları",
  adet: 1500,
  alis_fiyati: 235.40,
  guncel_fiyat: 312.80,
  toplam_maliyet: 353_100,   // alis * adet
  toplam_deger: 469_200,     // guncel * adet
  kar_zarar_tl: 116_100,
  kar_zarar_pct: 32.84,      // renk: pozitif=yeşil, negatif=kırmızı
  portfoy_agirligi: 21.5     // % olarak
}

// Özet kartlar:
// Toplam Değer: ₺2.176.880
// Toplam Maliyet: ₺1.781.500
// Net Kar: +₺395.380 (+22.2%)
// Günlük Değişim: +₺17.415 (+0.8%)  [manuel fiyat güncellemesiyle]
```

### Senaryo Simülatörü (Chat'ten veya ayrı UI)
```typescript
// Input:
//   - Varlık seçimi: dropdown (portföydeki varlıklar)
//   - Değişim yüzdesi: slider veya input (-50% ile +50%)
// Backend: POST /api/tools/scenario
//   body: { varlik: "BTC", degisim_pct: -20, portfolio_data: [...] }
// Output:
//   - Etkilenen varlık mevcut değer: ₺855.000
//   - Yeni değer: ₺684.000
//   - Değer farkı: -₺171.000
//   - Portföy etkisi: -%7.9
//   - Yeni portföy toplamı: ₺2.005.880
```

---

## API Endpoint'leri (Bireysel'e Özel)

```
# Matematik araçları — RLS korumalı, sadece okuma
POST /api/tools/amortization           → amortisman tablosu
POST /api/tools/payoff-strategy        → erken ödeme stratejisi
POST /api/tools/portfolio-return       → portföy getirisi
POST /api/tools/scenario               → what-if senaryo

# Dashboard aggregation
GET  /api/dashboard/bireysel           → tüm özet kartlar tek endpoint
```

---

## Renk Kodlama Kuralları

```typescript
// Borç/Gelir Oranı (debtIncomeRatio)
if (ratio > 50) → "critical"  // 🔴
if (ratio > 40) → "warning"   // 🟡
if (ratio > 30) → "caution"   // 🟠
else            → "healthy"   // 🟢

// Yatırım getirisi
if (pct > 0)  → text-green-600
if (pct < 0)  → text-red-600
if (pct == 0) → text-gray-500

// Yaklaşan ödeme (gün sayısı)
if (days <= 3)  → "critical" kırmızı
if (days <= 7)  → "warning"  turuncu
if (days <= 14) → "caution"  sarı
else            → "normal"   yeşil
```
