"use client";

import { useQuery } from "@tanstack/react-query";
import { dashboardApi } from "@/lib/api";
import {
  TrendingDown,
  TrendingUp,
  Wallet,
  PiggyBank,
  AlertCircle,
  ChevronRight,
  Clock,
} from "lucide-react";
import {
  AreaChart,
  Area,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";
import Link from "next/link";

// ─── Para Formatlayıcı ────────────────────────────────────────────────────────

function formatCurrency(value: number) {
  return new Intl.NumberFormat("tr-TR", {
    style: "currency",
    currency: "TRY",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(value);
}

function formatPct(value: number) {
  return `%${value.toFixed(1).replace(".", ",")}`;
}

// ─── Renk Paleti ─────────────────────────────────────────────────────────────

const CHART_COLORS = ["#3B82F6", "#8B5CF6", "#10B981", "#F59E0B", "#EF4444", "#06B6D4"];

// ─── Özet Kart Bileşeni ───────────────────────────────────────────────────────

function MetricCard({
  title,
  value,
  subtitle,
  icon: Icon,
  trend,
  color = "blue",
  href,
}: {
  title: string;
  value: string;
  subtitle: string;
  icon: React.ElementType;
  trend?: "up" | "down" | "neutral";
  color?: "blue" | "purple" | "green" | "amber";
  href?: string;
}) {
  const colorMap = {
    blue: "from-blue-600/20 to-blue-700/10 border-blue-600/30 text-blue-400",
    purple: "from-purple-600/20 to-purple-700/10 border-purple-600/30 text-purple-400",
    green: "from-emerald-600/20 to-emerald-700/10 border-emerald-600/30 text-emerald-400",
    amber: "from-amber-600/20 to-amber-700/10 border-amber-600/30 text-amber-400",
  };

  const card = (
    <div
      className={`relative p-5 rounded-xl border bg-gradient-to-br ${colorMap[color]} 
        backdrop-blur-sm transition-all duration-200 hover:scale-[1.02] hover:shadow-lg hover:shadow-${color}-500/10`}
    >
      <div className="flex items-start justify-between mb-3">
        <div className={`p-2 rounded-lg bg-${color === "blue" ? "blue" : color === "purple" ? "purple" : color === "green" ? "emerald" : "amber"}-500/20`}>
          <Icon className="w-4 h-4" />
        </div>
        {href && <ChevronRight className="w-4 h-4 opacity-50" />}
      </div>
      <p className="text-sm text-gray-400 mb-1">{title}</p>
      <p className="text-2xl font-bold text-white mb-1">{value}</p>
      <p className="text-xs text-gray-500">{subtitle}</p>
    </div>
  );

  return href ? <Link href={href}>{card}</Link> : card;
}

// ─── Tooltip Özel ─────────────────────────────────────────────────────────────

function CustomTooltip({ active, payload, label }: any) {
  if (active && payload && payload.length) {
    return (
      <div style={{
        backgroundColor: "#0f172a",
        border: "1px solid #334155",
        borderRadius: "12px",
        padding: "10px 14px",
        boxShadow: "0 4px 24px rgba(0,0,0,0.5)"
      }}>
        <p style={{ color: "#94a3b8", fontSize: 11, marginBottom: 6 }}>{label}</p>
        {payload.map((entry: any, i: number) => (
          <p key={i} style={{ color: entry.color, fontSize: 13, fontWeight: 600 }}>
            {entry.name}: {formatCurrency(entry.value)}
          </p>
        ))}
      </div>
    );
  }
  return null;
}

// ─── Ana Sayfa ────────────────────────────────────────────────────────────────

export default function BireyselDashboardPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["dashboard", "bireysel"],
    queryFn: dashboardApi.bireysel,
    refetchInterval: 60_000, // 1 dakikada bir yenile
  });

  if (isLoading) {
    return (
      <div className="p-6 space-y-6">
        <div className="grid grid-cols-2 xl:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-32 rounded-xl bg-gray-800/50 animate-pulse" />
          ))}
        </div>
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
          <div className="h-64 rounded-xl bg-gray-800/50 animate-pulse" />
          <div className="h-64 rounded-xl bg-gray-800/50 animate-pulse" />
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-6">
        <div className="flex items-center gap-3 p-4 rounded-xl bg-red-500/10 border border-red-500/20 text-red-400">
          <AlertCircle className="w-5 h-5 shrink-0" />
          <p className="text-sm">Dashboard verileri yüklenemedi. Lütfen sayfayı yenileyin.</p>
        </div>
      </div>
    );
  }

  const {
    toplam_borc = 0,
    aktif_kredi_sayisi = 0,
    aylik_taksit_toplami = 0,
    borc_gelir_orani = 0,
    portfoy_toplam_deger = 0,
    portfoy_getiri_pct = 0,
    net_tasarruf = 0,
    tasarruf_orani = 0,
    yaklasan_odemeler = [],
    borclanma_trendi = [],
    portfoy_dagilimi = [],
  } = data || {};

  return (
    <div className="p-6 space-y-6 max-w-full">
      {/* Başlık */}
      <div>
        <h1 className="text-2xl font-bold text-white">Genel Bakış</h1>
        <p className="text-sm text-gray-400 mt-1">Finansal durumunuzun özeti</p>
      </div>

      {/* Özet Kartlar */}
      <div className="grid grid-cols-2 xl:grid-cols-4 gap-4">
        <MetricCard
          title="Toplam Borç"
          value={formatCurrency(toplam_borc)}
          subtitle={`${aktif_kredi_sayisi} aktif kredi`}
          icon={TrendingDown}
          color="blue"
          href="/bireysel/borclar"
        />
        <MetricCard
          title="Aylık Taksit"
          value={formatCurrency(aylik_taksit_toplami)}
          subtitle={borc_gelir_orani > 0 ? `Gelirinizin ${formatPct(borc_gelir_orani)}'i` : "Kredi verisi yok"}
          icon={Wallet}
          color="purple"
          trend={borc_gelir_orani > 50 ? "down" : "neutral"}
        />
        <MetricCard
          title="Portföy Değeri"
          value={formatCurrency(portfoy_toplam_deger)}
          subtitle={portfoy_getiri_pct !== 0 ? `${portfoy_getiri_pct >= 0 ? "+" : ""}${formatPct(portfoy_getiri_pct)} getiri` : "Portföy verisi yok"}
          icon={TrendingUp}
          color="green"
          href="/bireysel/yatirim"
        />
        <MetricCard
          title="Net Tasarruf"
          value={formatCurrency(net_tasarruf)}
          subtitle={tasarruf_orani !== 0 ? `Tasarruf oranı: ${formatPct(tasarruf_orani)}` : "Bütçe verisi yok"}
          icon={PiggyBank}
          color={net_tasarruf < 0 ? "amber" : "green"}
          href="/bireysel/butce"
        />
      </div>

      {/* Grafikler */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        {/* Borç Azalma Trendi */}
        <div className="p-5 rounded-xl bg-gray-900/60 border border-gray-800">
          <h2 className="text-sm font-semibold text-gray-300 mb-4">Borç Trendi (Son 6 Ay)</h2>
          {borclanma_trendi.length > 0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <AreaChart data={borclanma_trendi}>
                <defs>
                  <linearGradient id="borc_gradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#3B82F6" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis
                  dataKey="ay"
                  tick={{ fill: "#9CA3AF", fontSize: 11 }}
                  tickFormatter={(v) => {
                    const d = new Date(v);
                    return d.toLocaleDateString("tr-TR", { month: "short" });
                  }}
                />
                <YAxis
                  tick={{ fill: "#9CA3AF", fontSize: 11 }}
                  tickFormatter={(v) => `₺${(v / 1000).toFixed(0)}K`}
                  width={55}
                />
                <Tooltip content={<CustomTooltip />} />
                <Area
                  type="monotone"
                  dataKey="toplam_borc"
                  stroke="#3B82F6"
                  fill="url(#borc_gradient)"
                  strokeWidth={2}
                  name="Toplam Borç"
                />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-48 flex items-center justify-center text-gray-500 text-sm">
              Kredi verisi eklendikten sonra trend görünecek
            </div>
          )}
        </div>

        {/* Portföy Dağılımı */}
        <div className="p-5 rounded-xl bg-gray-900/60 border border-gray-800">
          <h2 className="text-sm font-semibold text-gray-300 mb-4">Portföy Dağılımı</h2>
          {portfoy_dagilimi.length > 0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <PieChart>
                <Pie
                  data={portfoy_dagilimi}
                  dataKey="toplam_deger"
                  nameKey="varlik_turu"
                  cx="50%"
                  cy="50%"
                  outerRadius={75}
                  innerRadius={40}
                  paddingAngle={2}
                >
                  {portfoy_dagilimi.map((_: any, index: number) => (
                    <Cell key={index} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  formatter={(value: number) => [formatCurrency(value), ""]}
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    border: "1px solid #334155",
                    borderRadius: "12px",
                    boxShadow: "0 4px 24px rgba(0,0,0,0.5)"
                  }}
                  labelStyle={{ color: "#94a3b8", fontSize: 11 }}
                  itemStyle={{ color: "#e2e8f0", fontSize: 13 }}
                />
                <Legend
                  formatter={(value) => (
                    <span style={{ color: "#9CA3AF", fontSize: 11 }}>{value}</span>
                  )}
                />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-48 flex items-center justify-center text-gray-500 text-sm">
              Portföy varlığı eklendikten sonra dağılım görünecek
            </div>
          )}
        </div>
      </div>

      {/* Yaklaşan Ödemeler */}
      {yaklasan_odemeler.length > 0 && (
        <div className="p-5 rounded-xl bg-gray-900/60 border border-gray-800">
          <h2 className="text-sm font-semibold text-gray-300 mb-4 flex items-center gap-2">
            <Clock className="w-4 h-4 text-amber-400" />
            Yaklaşan Ödemeler
          </h2>
          <div className="space-y-2">
            {yaklasan_odemeler.map((odeme: any, i: number) => (
              <div
                key={i}
                className={`flex items-center justify-between p-3 rounded-lg border 
                  ${(odeme.kalan_gun || 99) <= 5
                    ? "bg-red-500/10 border-red-500/20"
                    : (odeme.kalan_gun || 99) <= 14
                    ? "bg-amber-500/10 border-amber-500/20"
                    : "bg-gray-800/50 border-gray-700"}`}
              >
                <div>
                  <p className="text-sm font-medium text-white">{odeme.ad}</p>
                  <p className="text-xs text-gray-400">
                    Son ödeme: {odeme.son_odeme}
                    {odeme.kalan_gun !== null && ` · ${odeme.kalan_gun} gün kaldı`}
                  </p>
                </div>
                <span className="text-sm font-semibold text-white">
                  {formatCurrency(odeme.tutar)}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Veri Yoksa Başlangıç Mesajı */}
      {toplam_borc === 0 && portfoy_toplam_deger === 0 && (
        <div className="p-6 rounded-xl bg-gray-900/40 border border-dashed border-gray-700 text-center">
          <div className="text-4xl mb-3">💰</div>
          <h3 className="text-lg font-semibold text-white mb-2">Veri eklemeye başlayın</h3>
          <p className="text-sm text-gray-400 mb-4">
            Sol menüden borç, yatırım veya bütçe verilerinizi ekleyin.
            Yapay zeka ajanınız bu verileri analiz edecek.
          </p>
          <div className="flex justify-center gap-3">
            <Link
              href="/bireysel/borclar"
              className="px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-medium hover:bg-blue-500 transition-colors"
            >
              Kredi Ekle
            </Link>
            <Link
              href="/bireysel/yatirim"
              className="px-4 py-2 rounded-lg bg-gray-700 text-white text-sm font-medium hover:bg-gray-600 transition-colors"
            >
              Yatırım Ekle
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}
