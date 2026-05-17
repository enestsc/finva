# Finva — UI Bileşen Spesifikasyonları

> Claude Code için: Her bileşenin dosya yolu, props, davranış ve görsel detayları.

---

## Dizin Yapısı

```
frontend/components/
├── layout/
│   ├── Sidebar.tsx           ← Sol navigasyon paneli
│   ├── ChatPanel.tsx         ← Sağ ajan sohbet paneli
│   ├── Header.tsx            ← Üst bar
│   └── DashboardLayout.tsx  ← 3 panel wrapper
├── tables/
│   ├── DynamicTable.tsx      ← Ana tablo grid bileşeni
│   ├── TableRow.tsx          ← Tekil satır
│   ├── CellRenderer.tsx      ← Kolon tipine göre render
│   ├── AddRowModal.tsx       ← Satır ekleme modal
│   ├── EditRowModal.tsx      ← Satır düzenleme modal
│   ├── AddColumnModal.tsx    ← Kolon ekleme modal
│   └── TableSummaryRow.tsx   ← Toplam/özet alt satırı
├── charts/
│   ├── AreaChart.tsx         ← Borç azalma trendi
│   ├── BarChart.tsx          ← Gelir-gider, nakit akışı
│   ├── PieChart.tsx          ← Portföy dağılımı
│   ├── LineChart.tsx         ← Nakit projeksiyonu
│   ├── GaugeChart.tsx        ← Borç/gelir oranı
│   └── ChartCard.tsx         ← Başlık + chart wrapper
├── agent/
│   ├── ChatPanel.tsx         ← Ana sohbet wrapper
│   ├── MessageList.tsx       ← Mesaj geçmişi
│   ├── MessageBubble.tsx     ← Tekil mesaj (user/agent)
│   ├── ApprovalCard.tsx      ← Human-in-Loop onay kartı
│   ├── TableResponse.tsx     ← Ajan tablo yanıtı
│   ├── ToolBadge.tsx         ← "Sorgulanıyor..." badge
│   ├── TypingIndicator.tsx   ← 3 nokta animasyon
│   ├── ChatInput.tsx         ← Mesaj yazma alanı
│   └── SuggestedQuestions.tsx ← İlk açılış öneri soruları
├── dashboard/
│   ├── MetricCard.tsx        ← Özet metrik kartı
│   ├── AlertBanner.tsx       ← Yaklaşan ödeme uyarısı
│   ├── PaymentTimeline.tsx   ← Ödeme takvimi listesi
│   └── RiskBadge.tsx         ← Risk seviyesi badge
├── onboarding/
│   ├── CategorySelect.tsx    ← Bireysel/Şirket seçimi
│   ├── ModuleSelect.tsx      ← Modül checkbox listesi
│   └── SetupProgress.tsx     ← Yükleme progress bar
└── ui/                       ← shadcn/ui bileşenleri (değiştirilmez)
```

---

## DynamicTable.tsx

```typescript
interface DynamicTableProps {
  tableId: string
  tableName: string
  columns: UserColumn[]
  rows: UserRow[]
  isLoading: boolean
  onAddRow: () => void
  onEditRow: (rowId: string) => void
  onDeleteRow: (rowId: string) => void  // HitL tetikler
  showSummaryRow?: boolean              // Para kolonlarını topla
  sortable?: boolean
  filterable?: boolean
}

// Davranış:
// - Sütun başlığına tıklama → sıralama (asc/desc)
// - Satıra tıklama → EditRowModal açılır
// - Sağ tık → context menu (Düzenle, Sil, Kopyala)
// - Boş durum: "Henüz kayıt yok. [+ Yeni Ekle]" butonu
// - Yükleme: skeleton rows (5 satır, gerçek kolon sayısında)
```

## CellRenderer.tsx

```typescript
// Kolon tipine göre render:
const RENDERERS = {
  text:       (v) => <span>{v}</span>,
  currency:   (v) => <span className="font-mono">₺{formatNumber(v)}</span>,
  percentage: (v) => <span className="font-mono">%{v}</span>,
  date:       (v) => <span>{formatDateTR(v)}</span>,   // "15 Haz 2026"
  integer:    (v) => <span className="font-mono">{v}</span>,
  boolean:    (v) => <Switch checked={v} disabled />,
  select:     (v, col) => <Badge color={col.options_colors?.[v]}>{v}</Badge>,
  multi_select: (v) => v.map(tag => <Badge key={tag}>{tag}</Badge>),
}

// Para formatı: ₺12.420,50 (binlik nokta, ondalık virgül)
function formatNumber(n: number): string {
  return new Intl.NumberFormat('tr-TR', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(n)
}

// Tarih formatı: 15 Haz 2026
function formatDateTR(dateStr: string): string {
  return new Date(dateStr).toLocaleDateString('tr-TR', {
    day: 'numeric', month: 'short', year: 'numeric'
  })
}
```

---

## MetricCard.tsx

```typescript
interface MetricCardProps {
  title: string
  value: string | number
  subtitle?: string
  trend?: 'up' | 'down' | 'neutral'
  trendValue?: string        // "+₺15.000 bu ay"
  warning?: boolean          // true = sarı/kırmızı kenarlık
  danger?: boolean           // true = kırmızı arka plan
  color?: 'blue' | 'green' | 'orange' | 'purple' | 'red'
  isLoading?: boolean
  onClick?: () => void
}

// Görsel:
// ┌────────────────────────────────┐
// │ Başlık               [renk ●] │
// │ ₺929.000                       │  ← büyük font, bold
// │ 3 aktif kredi        ↓ -₺26K  │  ← subtitle + trend
// └────────────────────────────────┘
```

---

## ApprovalCard.tsx

```typescript
interface ApprovalCardProps {
  approvalId: string
  action: 'INSERT' | 'UPDATE' | 'DELETE'
  tableName: string
  rowPreview: Record<string, unknown>
  change: Record<string, unknown>
  explanation: string
  expiresAt: string
  onApprove: (id: string) => void
  onReject: (id: string) => void
}

// Görsel (kırmızı bordered kart):
// ┌─────────────────────────────────────┐
// │ ⚠️ ONAY GEREKİYOR                  │  ← kırmızı başlık
// │ Tablo: Kredilerim                   │
// │ İşlem: Güncelle                     │
// │ ─────────────────────────────────  │
// │ Garanti Bankası → durum: "Ödendi"  │  ← değişiklik detayı
// │ ─────────────────────────────────  │
// │ Garanti Bankası konut kredinizi     │
// │ ödendi olarak işaretleyeceğim.      │
// │                                     │
// │ [✅ Onayla]        [❌ Reddet]      │
// │              3:45 içinde geçersiz   │
// └─────────────────────────────────────┘

// Animasyon: slide-in from right (Framer Motion)
// Countdown: expiresAt'e kadar geri sayım gösterilir
```

---

## ChatPanel.tsx (Genel Yapı)

```typescript
// Sağ panel, her sayfada sabit görünür
// Props: workspaceId, category

// Durum makinesi:
type ChatState =
  | { status: 'idle' }                  // Öneri sorular gösterilir
  | { status: 'sending' }               // Input disabled
  | { status: 'thinking' }              // TypingIndicator
  | { status: 'tool_calling'; tool: string }  // ToolBadge
  | { status: 'streaming'; partial: string }  // Kısmi metin
  | { status: 'approval_pending'; approval: ApprovalRequest }
  | { status: 'error'; message: string }

// WebSocket yönetimi:
// - Bağlantı kopunca: 3, 5, 10, 30 sn sonra retry (exponential backoff)
// - Reconnect sırasında: "Bağlanıyor..." gösterilir, mesajlar kuyrukta bekler
// - Token yenilenmesi gerekirse: auth refresh çağrılır, sonra WS yeniden açılır
```

---

## SuggestedQuestions.tsx

```typescript
// Bireysel kategori önerileri:
const BIREYSEL_SORULAR = [
  "Toplam kredi borcum ne kadar?",
  "Bu ay hangi ödememler var?",
  "Portföyümün getirisi nedir?",
  "Borç/gelir oranım sağlıklı mı?",
]

// Şirket kategorisi önerileri:
const SIRKET_SORULAR = [
  "Gecikmiş faturalarım hangileri?",
  "Bu ay maaşları ödeyebilir miyim?",
  "En riskli müşterim kim?",
  "30 günlük nakit akışımı göster.",
]

// Tıklandığında: ChatInput'a yazar ve otomatik gönderir
```

---

## Renk Sistemi (Tailwind)

```typescript
// tailwind.config.ts'de extend:
const FINVA_COLORS = {
  'finva-blue':   '#1A56DB',
  'finva-dark':   '#1E293B',
  'finva-green':  '#16A34A',
  'finva-red':    '#DC2626',
  'finva-orange': '#EA580C',
  'finva-purple': '#7C3AED',
  'finva-teal':   '#0D9488',
}

// Kullanım örnekleri:
// bg-finva-blue text-white        → Ana butonlar
// text-finva-green                → Pozitif değerler, başarı
// text-finva-red border-finva-red → Negatif, hata, gecikme
// bg-finva-purple/10              → Ajan mesaj arkaplanı (hafif mor)
```

---

## Responsive Breakpoints

```typescript
// 3 panel layout davranışı:
// < 768px (mobile):    Sol panel gizli (hamburger), Chat panel alt drawer
// 768-1024px (tablet): Sol panel daraltılmış (ikonlar), Chat panel toggle
// > 1024px (desktop):  3 panel tam görünür (280 + flex + 380)

// Tailwind classes:
// md:w-[280px]      → Sol panel genişliği tablet+
// xl:block hidden   → Chat paneli sadece geniş ekranda
// lg:flex hidden    → Bazı kartlar mobilde gizlenebilir
```
