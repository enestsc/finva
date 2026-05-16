# Finva — Kullanıcı Akışları ve UI Notları

---

## Ana Layout (Dashboard)

```
┌──────────────────────────────────────────────────────────────────────┐
│ HEADER: [🏦 Finva Logo]  [Bireysel ▾]   [🔔 3]  [Ahmet Y. ▾]       │
├─────────────────┬────────────────────────────┬────────────────────────┤
│  SOL PANEL      │  ANA İÇERİK ALANI          │  CHAT PANELİ          │
│  280px          │  Esnek genişlik            │  380px                 │
│                 │                            │                        │
│  📊 Dashboard   │  ← Aktif sayfa içeriği →  │  🤖 Finva Asistanı    │
│                 │                            │                        │
│  💰 Bireysel ▾  │                            │  [Mesaj geçmişi]      │
│   ├ Borçlar     │                            │                        │
│   ├ Yatırımlar  │                            │  [Onay kartları]      │
│   └ Bütçe       │                            │                        │
│                 │                            │  [Kaynak tablolar]    │
│  🏢 Şirket ▾   │                            │                        │
│   ├ Faturalar   │                            │  ─────────────────    │
│   ├ Nakit Akışı │                            │  [Mesaj yaz...] [➤]  │
│   ├ Personel    │                            │                        │
│   └ Giderler    │                            │  💡 Öneri sorular:    │
│                 │                            │  • Toplam borcum?     │
│  📋 Tablolarım  │                            │  • Portföy getirim?   │
│  + Yeni Tablo   │                            │  • Nakit açığım var mı│
│                 │                            │                        │
│  ⚙️ Ayarlar    │                            │                        │
└─────────────────┴────────────────────────────┴────────────────────────┘
```

---

## Onboarding Akışı

```
Ekran 1: Kategori Seçimi
┌─────────────────────────────────────────┐
│           Finva'ya Hoş Geldiniz!        │
│      Finansal yolculuğunuz başlıyor     │
│                                         │
│  ┌────────────────┐  ┌────────────────┐ │
│  │   🧑 Bireysel  │  │  🏢 Şirket     │ │
│  │                │  │                │ │
│  │ Kişisel borç,  │  │ Fatura, nakit  │ │
│  │ yatırım ve     │  │ akışı, personel│ │
│  │ bütçe takibi   │  │ maaş yönetimi  │ │
│  └────────────────┘  └────────────────┘ │
└─────────────────────────────────────────┘

Ekran 2 (Bireysel seçildiyse): Modül Seçimi
┌─────────────────────────────────────────┐
│   Hangi modülleri kullanmak istersiniz? │
│                                         │
│  ☑ 💳 Borç & Kredi Takibi              │
│     Krediler, kredi kartları            │
│                                         │
│  ☑ 📈 Yatırım Portföyü                 │
│     Hisse, kripto, döviz, altın         │
│                                         │
│  ☑ 💰 Kişisel Bütçe                    │
│     Gelir-gider takibi                  │
│                                         │
│  ─────────────────────────────────      │
│  ☐ Demo verilerle başlamak istiyorum    │
│    (Gerçekçi örnek veriler yüklenir)   │
│                                         │
│              [Başla →]                  │
└─────────────────────────────────────────┘

Ekran 3: Yükleniyor (2-3 saniye)
┌─────────────────────────────────────────┐
│                                         │
│         ✨ Finva hazırlanıyor...         │
│                                         │
│   ✅ Tablolar oluşturuldu               │
│   ✅ Ajan yapılandırıldı                │
│   ✅ Demo veriler yüklendi              │
│   🔄 Dashboard hazırlanıyor...          │
│                                         │
│         [████████░░] %80               │
└─────────────────────────────────────────┘
```

---

## Bireysel Dashboard

```
┌─────────────────────────────────────────────────────────────┐
│ Merhaba, Ahmet! 👋  Bugün 2 kredi taksitiniz var.           │
│ [Taksit detaylarını gör →]                    [Kapat ×]     │
├───────────┬───────────┬───────────┬───────────┬─────────────┤
│ Toplam    │ Aylık     │ Portföy   │ Bu Ay     │ Borç/Gelir  │
│ Borç      │ Taksit    │ Değeri    │ Tasarruf  │ Oranı       │
│ ₺929.000  │ ₺26.465   │ ₺2.17M    │ ₺1.184    │ %58.8       │
│ 3 kredi   │ Gelirin   │ +22.2%    │ ⚠️ Düşük  │ ⚠️ Yüksek  │
│           │ %58.8'i   │ getiri    │           │ (Max %40)   │
└───────────┴───────────┴───────────┴───────────┴─────────────┘

[Borç Azalması — 6 Ay]     [Portföy Dağılımı]
┌───────────────────────┐   ┌──────────────────┐
│    ╲                  │   │     🔵 Kripto 52% │
│     ╲___              │   │     🟠 Hisse  30% │
│         ╲___          │   │     🟡 Döviz   9% │
│              ╲___     │   │     🟤 Altın   9% │
│                  ╲_   │   │                  │
│ ₺1M → ₺929K (6 ay)  │   │ Toplam ₺2.17M   │
└───────────────────────┘   └──────────────────┘

[Yaklaşan Ödemeler]
┌─────────────────────────────────────────────┐
│ 🔴 10 Haziran — Yapı Kredi Kart Son Ödeme   │
│    Borç: ₺8.920 | Asgari: ₺892    [Detay]  │
│                                             │
│ 🟡 15 Haziran — Garanti Konut Taksiti       │
│    ₺12.420                        [Detay]  │
│                                             │
│ 🟡 15 Haziran — Yapı Kredi Taşıt Taksiti   │
│    ₺9.834                         [Detay]  │
└─────────────────────────────────────────────┘
```

---

## Ajan Chat Durumları

### Durum 1: Typing (Ajan düşünüyor)
```
[Finva] ⬤ ⬤ ⬤  (animasyonlu 3 nokta)
```

### Durum 2: Tool Kullanıyor
```
[Finva] 
🔍 Krediler tablosu sorgulanıyor...
🧮 Amortisman hesaplanıyor...
```

### Durum 3: Onay Kartı
```
┌─────────────────────────────────────────┐
│ ⚠️ ONAY GEREKİYOR                       │
│                                         │
│ Garanti Bankası kredinizi               │
│ "Ödendi" olarak işaretleyeceğim.        │
│                                         │
│ Tablo: krediler                         │
│ Değişiklik: durum → "Ödendi"           │
│                                         │
│ [✅ Onayla]          [❌ Reddet]         │
└─────────────────────────────────────────┘
```

### Durum 4: Sonuç Tablosu
```
[Finva]
Avalanche stratejisi sonuçları:

| Kredi        | Mevcut    | Erken Kapatma |
|--------------|-----------|---------------|
| Halkbank     | 14 taksit | 8 taksit      |
| Yapı K.Taşıt | 22 taksit | 15 taksit     |
| Garanti Konut| 84 taksit | 78 taksit     |

💡 Toplam faiz tasarrufu: ₺47.320
⏰ 18 ay erken kapanış

📊 Krediler tablosundan | 🧮 Amortisman hesabı
```

---

## Renk Sistemi

| Renk | Hex | Kullanım |
|------|-----|---------|
| Mavi (Primary) | #1A56DB | Marka, butonlar, başlıklar |
| Koyu Lacivert | #1E293B | Metin, başlıklar |
| Açık Mavi | #EFF6FF | Arka planlar, bilgi kutuları |
| Yeşil | #16A34A | Pozitif değerler, başarı |
| Kırmızı | #DC2626 | Negatif, uyarı, gecikme |
| Turuncu | #EA580C | Uyarı, dikkat |
| Mor | #7C3AED | Ajan mesajları, araç kullanımı |
| Gri | #F8FAFC | Tablo satır arkaplanı |
