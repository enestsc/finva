# Onboarding Akışı — Detaylı Spec

> Kullanıcının kayıttan aktif dashboard'a geçiş süreci. Hedef: 3 dakikadan kısa.

---

## Ekran Akışı

```
/register → (email doğrulama) → /onboarding/category
                                         │
                                  ┌──────┴──────┐
                                  ▼             ▼
                          /onboarding/     /onboarding/
                          bireysel         sirket
                                  │             │
                                  └──────┬──────┘
                                         ▼
                              /onboarding/setup (loading)
                                         │
                                         ▼
                              /dashboard/bireysel
                              veya /dashboard/sirket
```

---

## Ekran 1: Kategori Seçimi (`/onboarding/category`)

```tsx
// Görsel:
// Finva logosu üstte
// "Finva'ya Hoş Geldiniz!" başlık
// "Finansal yolculuğunuza başlamadan önce..."
//
// ┌─────────────────────┐  ┌─────────────────────┐
// │    🧑 Bireysel       │  │    🏢 Şirket         │
// │                     │  │                     │
// │ Kişisel borç,       │  │ Fatura takibi,      │
// │ yatırım portföyü    │  │ nakit akışı,        │
// │ ve bütçe takibi     │  │ personel maaşı      │
// │                     │  │                     │
// │ [Bireysel Başla]    │  │ [Şirket Başla]      │
// └─────────────────────┘  └─────────────────────┘

// Kart hover: scale-105, mavi kenarlık
// Kart tıklama: bir sonraki adıma geç
```

---

## Ekran 2A: Bireysel Modül Seçimi

```tsx
// Başlık: "Hangi modülleri kullanmak istersiniz?"
// Alt: "İstediğiniz zaman ekleyip çıkarabilirsiniz."

const BIREYSEL_MODULLER = [
  {
    key: 'borc_takibi',
    icon: '💳',
    title: 'Borç & Kredi Takibi',
    desc: 'Krediler, kredi kartları, erken ödeme analizi',
    default: true   // önceden işaretli
  },
  {
    key: 'yatirim',
    icon: '📈',
    title: 'Yatırım Portföyü',
    desc: 'Hisse senedi, kripto, döviz, altın takibi',
    default: true
  },
  {
    key: 'butce',
    icon: '💰',
    title: 'Kişisel Bütçe',
    desc: 'Gelir-gider takibi, kategori analizi',
    default: false
  },
]

// Alt kısım:
// ──────────────────────────────────────
// ☐ Demo verilerle başlamak istiyorum
//   (Gerçekçi örnek veriler yüklenir, istediğiniz zaman silebilirsiniz)
// ──────────────────────────────────────
// [← Geri]                    [Devam →]
```

---

## Ekran 2B: Şirket Modül Seçimi

```tsx
const SIRKET_MODULLER = [
  {
    key: 'faturalar',
    icon: '🧾',
    title: 'Fatura & Tahsilat',
    desc: 'Fatura yönetimi, gecikme takibi, tahsilat önceliği',
    default: true
  },
  {
    key: 'nakit_akisi',
    icon: '💹',
    title: 'Nakit Akışı',
    desc: '30-90 günlük projeksiyon, nakit açığı uyarısı',
    default: true
  },
  {
    key: 'personel',
    icon: '👥',
    title: 'Personel & Maaş',
    desc: 'Brüt→net hesap, SGK takibi, bordro',
    default: false
  },
  {
    key: 'sabit_giderler',
    icon: '📦',
    title: 'Sabit Giderler',
    desc: 'Kira, fatura, sigorta takibi',
    default: false
  },
]

// Şirket adı input (opsiyonel):
// Şirket Adınız: [____________] (opsiyonel)
```

---

## Ekran 3: Setup Progress (Loading)

```tsx
// Başlık: "Finva hazırlanıyor..."
// Alt: seçilen modül sayısına göre değişir

const SETUP_STEPS = [
  { key: 'workspace', label: 'Çalışma alanı oluşturuluyor...', duration: 500 },
  { key: 'tables', label: 'Tablolar hazırlanıyor...', duration: 800 },
  { key: 'agent', label: 'Ajan yapılandırılıyor...', duration: 600 },
  { key: 'demo', label: 'Demo veriler yükleniyor...', duration: 1200 },  // sadece demo=true
  { key: 'done', label: 'Hazır! Dashboard\'a yönlendiriliyorsunuz.', duration: 400 },
]

// Her adım tamamlanınca:
// ✅ Çalışma alanı oluşturuldu
// ✅ Tablolar hazırlandı
// 🔄 Ajan yapılandırılıyor...  ← aktif adım (spinner)

// Progress bar (shadcn Progress bileşeni)
// Tüm adımlar bitince /dashboard/[category] redirect
```

---

## Backend: POST /api/onboarding/setup İşlemleri

```python
async def setup_onboarding(user: User, req: OnboardingRequest):
    async with db.transaction():
        # 1. Workspace oluştur
        workspace = await create_workspace(user.id, req.category, req.modules)

        # 2. Her seçilen modül için şablon yükle
        for module in req.modules:
            template = await get_template(req.category, module)
            await create_tables_from_template(workspace.id, user.id, template)

        # 3. Demo veri yükle (istenirse)
        if req.load_demo_data:
            for module in req.modules:
                demo = await get_demo_data(req.category, module)
                await insert_demo_rows(workspace.id, user.id, demo)

        # 4. Schema cache güncelle (ajan hazır olsun)
        await update_schema_cache(workspace.id)

        # 5. Hoş geldiniz bildirimi
        await create_notification(user.id, workspace.id, {
            "type": "welcome",
            "title": "Finva'ya Hoş Geldiniz! 🎉",
            "body": "Ajanınız hazır. Sağ panelden finansal sorularınızı sorabilirsiniz.",
            "priority": "normal"
        })

    return {"workspace_id": workspace.id, "redirect": f"/dashboard/{req.category}"}
```

---

## Onboarding Şablon Veri Yapısı (DB'de)

```json
// onboarding_templates tablosundan bir kayıt:
{
  "category": "bireysel",
  "module": "borc_takibi",
  "display_name": "Borç & Kredi Takibi",
  "tables_config": [
    {
      "name": "krediler",
      "display_name": "Kredilerim",
      "icon": "🏦",
      "color": "#1A56DB",
      "is_system": true,
      "columns": [
        {"name": "banka", "display_name": "Banka", "data_type": "text", "is_required": true, "is_primary": true, "position": 0},
        {"name": "kredi_turu", "display_name": "Kredi Türü", "data_type": "select",
         "options": ["Konut", "Taşıt", "İhtiyaç", "Esnaf", "Diğer"], "position": 1},
        {"name": "anapara", "display_name": "Anapara (₺)", "data_type": "currency", "is_required": true, "position": 2},
        {"name": "aylik_faiz_orani", "display_name": "Aylık Faiz (%)", "data_type": "percentage", "is_required": true, "position": 3},
        {"name": "vade_ay", "display_name": "Vade (Ay)", "data_type": "integer", "position": 4},
        {"name": "kalan_taksit", "display_name": "Kalan Taksit", "data_type": "integer", "position": 5},
        {"name": "aylik_taksit", "display_name": "Aylık Taksit (₺)", "data_type": "currency", "position": 6},
        {"name": "kalan_bakiye", "display_name": "Kalan Bakiye (₺)", "data_type": "currency", "position": 7},
        {"name": "odeme_gunu", "display_name": "Ödeme Günü", "data_type": "integer", "position": 8},
        {"name": "olusturma_tarihi", "display_name": "Kredi Tarihi", "data_type": "date", "position": 9},
        {"name": "durum", "display_name": "Durum", "data_type": "select",
         "options": ["Aktif", "Ödendi", "Gecikmiş"], "position": 10}
      ]
    },
    {
      "name": "kredi_kartlari",
      "display_name": "Kredi Kartlarım",
      "icon": "💳",
      "color": "#7C3AED",
      "is_system": true,
      "columns": [
        {"name": "kart_adi", "display_name": "Kart Adı", "data_type": "text", "is_required": true, "is_primary": true, "position": 0},
        {"name": "banka", "display_name": "Banka", "data_type": "text", "position": 1},
        {"name": "limit", "display_name": "Limit (₺)", "data_type": "currency", "position": 2},
        {"name": "guncel_borc", "display_name": "Güncel Borç (₺)", "data_type": "currency", "position": 3},
        {"name": "ekstre_gunu", "display_name": "Ekstre Günü", "data_type": "integer", "position": 4},
        {"name": "son_odeme_tarihi", "display_name": "Son Ödeme Tarihi", "data_type": "date", "position": 5},
        {"name": "asgari_odeme", "display_name": "Asgari Ödeme (₺)", "data_type": "currency", "position": 6}
      ]
    }
  ]
}
```
