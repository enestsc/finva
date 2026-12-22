"use client";

import { useQuery } from "@tanstack/react-query";
import { dashboardApi, financeApi } from "@/lib/api";
import { money, shortDate } from "@/lib/utils";
import { daysLeft } from "@/components/finance/shared";
import {
  TrendingDown,
  TrendingUp,
  Wallet,
  PiggyBank,
  AlertCircle,
  ChevronRight,
  Clock,
  Landmark,
  Receipt,
  Scale,
} from "lucide-react";
import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";
import Link from "next/link";

function formatPct(value: number) {
  return `%${value.toFixed(1).replace(".", ",")}`;
}

// ─── Renk Paleti ─────────────────────────────────────────────────────────────

const CHART_COLORS = ["#3B82F6", "#8B5CF6", "#10B981", "#F59E0B", "#EF4444", "#06B6D4"];

// ─── Özet Kart Bileşeni ───────────────────────────────────────────────────────

const CARD_STYLES = {
  blue: ["from-blue-600/20 to-blue-700/10 border-blue-600/30 text-blue-400", "bg-blue-500/20"],
  purple: ["from-purple-600/20 to-purple-700/10 border-purple-600/30 text-purple-400", "bg-purple-500/20"],
  green: ["from-emerald-600/20 to-emerald-700/10 border-emerald-600/30 text-emerald-400", "bg-emerald-500/20"],
  amber: ["from-amber-600/20 to-amber-700/10 border-amber-600/30 text-amber-400", "bg-amber-500/20"],
};

function MetricCard({
  title,
  value,
  subtitle,
  icon: Icon,
  color = "blue",
  href,
}: {
  title: string;
  value: string;
  subtitle: string;
  icon: React.ElementType;
  color?: keyof typeof CARD_STYLES;
  href: string;
}) {
  const [card, iconBox] = CARD_STYLES[color];
  return (
    <Link
      className={`block min-w-0 rounded-xl border bg-gradient-to-br p-4 transition-colors hover:border-white/30 sm:p-5 ${card}`}
      href={href}
    >
      <div className="mb-3 flex items-start justify-between">
        <div className={`rounded-lg p-2 ${iconBox}`}>
          <Icon className="h-4 w-4" />
        </div>
        <ChevronRight className="h-4 w-4 opacity-50" />
      </div>
      <p className="mb-1 text-sm text-gray-300">{title}</p>
      <p className="mb-1 break-words text-lg font-bold text-white sm:text-2xl">{value}</p>
      <p className="text-xs text-gray-400">{subtitle}</p>
    </Link>
  );
}

const PAYMENT_LABELS = { kart: "Kart ödemesi", kesim: "Hesap kesimi", kredi: "Kredi taksiti", abonelik: "Abonelik" };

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
            {entry.name}: {money(entry.value)}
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
  // Hesaplar sayfasiyla ayni kaynak: toplamlar iki ekranda birbirini tutmali.
  const finance = useQuery({ queryKey: ["finance", "current"], queryFn: () => financeApi.summary() });

  if (isLoading || finance.isLoading) {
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

  if (error || !finance.data) {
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
    aktif_kredi_sayisi = 0,
    aylik_taksit_toplami = 0,
    borc_gelir_orani = 0,
    portfoy_toplam_deger = 0,
    portfoy_getiri_pct = 0,
    net_tasarruf = 0,
    tasarruf_orani = 0,
    portfoy_dagilimi = [],
  } = data || {};
  const { varlik, banka, harcama, yaklasan } = finance.data;
  const toplamBorc = varlik.kart_borcu + varlik.kredi_borcu;
  const bosHesap = !varlik.banka && !toplamBorc && !varlik.yatirim && !harcama.harcanan && !harcama.gelir;

  return (
    <div className="p-6 space-y-6 max-w-full">
      <div>
        <h1 className="text-2xl font-bold text-white">Genel Bakış</h1>
        <p className="text-sm text-gray-400 mt-1">Finansal durumunuzun özeti</p>
      </div>

      {bosHesap && (
        <div className="rounded-xl border border-dashed border-gray-700 bg-gray-900/40 p-6 text-center">
          <h3 className="mb-2 text-lg font-semibold text-white">Üç adımda başlayın</h3>
          <p className="mx-auto mb-4 max-w-md text-sm text-gray-400">
            Önce banka hesaplarınızı ve güncel bakiyelerini girin, sonra kartlarınızı kesim günüyle ekleyin,
            ardından harcamalarınızı yazmaya başlayın.
          </p>
          <div className="flex flex-wrap justify-center gap-3">
            <Link className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-500" href="/bireysel/hesaplar">
              Hesap ve kart ekle
            </Link>
            <Link className="rounded-lg bg-gray-700 px-4 py-2 text-sm font-medium text-white hover:bg-gray-600" href="/bireysel/harcamalar">
              Harcama ekle
            </Link>
          </div>
        </div>
      )}

      <div className="grid grid-cols-2 gap-3 sm:gap-4 md:grid-cols-3">
        <MetricCard
          color="green"
          href="/bireysel/hesaplar"
          icon={Landmark}
          subtitle={banka.bankalar.length ? `${banka.bankalar.length} bankada` : "Hesap eklenmedi"}
          title="Bankalarda"
          value={money(varlik.banka)}
        />
        <MetricCard
          color="amber"
          href="/bireysel/harcamalar"
          icon={Receipt}
          subtitle={harcama.kalan == null ? "Bütçe belirlenmedi" : `Bütçeden kalan ${money(harcama.kalan)}`}
          title="Bu ay harcanan"
          value={money(harcama.harcanan)}
        />
        <MetricCard
          color="blue"
          href="/bireysel/borclar"
          icon={TrendingDown}
          subtitle={`Kart ve ${aktif_kredi_sayisi} aktif kredi`}
          title="Toplam borç"
          value={money(toplamBorc)}
        />
        <MetricCard
          color="green"
          href="/bireysel/yatirim"
          icon={TrendingUp}
          subtitle={portfoy_getiri_pct !== 0 ? `${portfoy_getiri_pct >= 0 ? "+" : ""}${formatPct(portfoy_getiri_pct)} getiri` : "Portföy verisi yok"}
          title="Yatırımlar"
          value={money(portfoy_toplam_deger)}
        />
        <MetricCard
          color="purple"
          href="/bireysel/hesaplar"
          icon={Scale}
          subtitle="Banka + yatırım − borç"
          title="Net varlık"
          value={money(varlik.net)}
        />
        <MetricCard
          color={net_tasarruf < 0 ? "amber" : "purple"}
          href="/bireysel/butce"
          icon={net_tasarruf < 0 ? Wallet : PiggyBank}
          subtitle={
            tasarruf_orani !== 0
              ? `Gelirin ${formatPct(tasarruf_orani)} · taksit ${money(aylik_taksit_toplami)}`
              : borc_gelir_orani > 0 ? `Taksit ${money(aylik_taksit_toplami)}` : "Bu ay gelir girilmedi"
          }
          title="Taksitler sonrası kalan"
          value={money(net_tasarruf)}
        />
      </div>

      {yaklasan.length > 0 && (
        <div className="rounded-xl border border-gray-800 bg-gray-900/60 p-5">
          <h2 className="mb-4 flex items-center gap-2 text-sm font-semibold text-gray-300">
            <Clock className="h-4 w-4 text-amber-400" />
            Yaklaşan ödemeler
          </h2>
          <ul className="space-y-2">
            {yaklasan.slice(0, 6).map((odeme, i) => (
              <li
                className={`flex items-center justify-between gap-3 rounded-lg border p-3 ${
                  odeme.tip === "kesim"
                    ? "border-gray-700 bg-gray-800/50"
                    : odeme.kalan_gun <= 5
                    ? "border-red-500/20 bg-red-500/10"
                    : odeme.kalan_gun <= 14
                      ? "border-amber-500/20 bg-amber-500/10"
                      : "border-gray-700 bg-gray-800/50"
                }`}
                key={i}
              >
                <div className="min-w-0">
                  <p className="truncate text-sm font-medium text-white">{odeme.ad}</p>
                  <p className="text-xs text-gray-400">
                    {PAYMENT_LABELS[odeme.tip]} · {shortDate(odeme.tarih)} · {daysLeft(odeme.kalan_gun)}
                  </p>
                </div>
                <span className="text-sm font-semibold text-white">{odeme.tip === "kesim" ? "—" : money(odeme.tutar)}</span>
              </li>
            ))}
          </ul>
          {yaklasan.length > 6 && (
            <Link className="mt-3 inline-block text-xs text-blue-400 hover:underline" href="/bireysel/hesaplar">
              Tümünü gör ({yaklasan.length})
            </Link>
          )}
        </div>
      )}

      {portfoy_dagilimi.length > 0 && (
        <div className="rounded-xl border border-gray-800 bg-gray-900/60 p-5">
          <h2 className="mb-4 text-sm font-semibold text-gray-300">Portföy dağılımı</h2>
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
                  formatter={(value: number) => [money(value), ""]}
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
        </div>
      )}
    </div>
  );
}
