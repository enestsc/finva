"use client";

import { moneyAxis } from "@/lib/utils";
import { useQuery } from "@tanstack/react-query";
import type { ElementType } from "react";
import {
  AlertCircle,
  BarChart3,
  Landmark,
  Receipt,
  TrendingDown,
  Wallet,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { dashboardApi } from "@/lib/api";
import {
  formatCurrency,
  formatMonthLabel,
  formatShortDate,
  getRiskClasses,
} from "@/components/sirket/shared";

function MetricCard({
  title,
  value,
  subtitle,
  icon: Icon,
  tone,
}: {
  title: string;
  value: string;
  subtitle: string;
  icon: ElementType;
  tone: "blue" | "red" | "orange" | "purple";
}) {
  const tones = {
    blue: "border-blue-500/30 bg-blue-500/10 text-blue-300",
    red: "border-red-500/30 bg-red-500/10 text-red-300",
    orange: "border-orange-500/30 bg-orange-500/10 text-orange-300",
    purple: "border-purple-500/30 bg-purple-500/10 text-purple-300",
  };

  return (
    <div className={`rounded-2xl border p-5 ${tones[tone]}`}>
      <div className="mb-4 flex items-center justify-between">
        <div className="rounded-xl bg-black/20 p-2">
          <Icon className="h-4 w-4" />
        </div>
      </div>
      <p className="text-sm text-gray-300">{title}</p>
      <p className="mt-2 text-2xl font-bold text-white">{value}</p>
      <p className="mt-1 text-xs text-gray-400">{subtitle}</p>
    </div>
  );
}

export default function SirketDashboardPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["dashboard", "sirket"],
    queryFn: dashboardApi.sirket,
    refetchInterval: 60_000,
  });

  if (isLoading) {
    return (
      <div className="space-y-6 p-6">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
          {[1, 2, 3, 4].map((item) => (
            <div key={item} className="h-32 animate-pulse rounded-2xl bg-gray-800/60" />
          ))}
        </div>
        <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
          <div className="h-72 animate-pulse rounded-2xl bg-gray-800/60" />
          <div className="h-72 animate-pulse rounded-2xl bg-gray-800/60" />
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="p-6">
        <div className="flex items-center gap-3 rounded-2xl border border-red-500/20 bg-red-500/10 p-4 text-red-300">
          <AlertCircle className="h-5 w-5 shrink-0" />
          <p className="text-sm">Şirket dashboard verileri yüklenemedi.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 p-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Şirket Genel Bakış</h1>
        <p className="mt-1 text-sm text-gray-400">
          Tahsilat, gider ve kasa dengenizi tek ekranda izleyin.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          icon={Receipt}
          subtitle={`${data.bekleyen_fatura_sayisi} açık fatura`}
          title="Bekleyen Tahsilat"
          tone="blue"
          value={formatCurrency(data.bekleyen_tahsilat)}
        />
        <MetricCard
          icon={TrendingDown}
          subtitle={`${data.gecikmis_fatura_sayisi} gecikmiş fatura`}
          title="Gecikmiş Tahsilat"
          tone="red"
          value={formatCurrency(data.gecikmis_tahsilat)}
        />
        <MetricCard
          icon={Landmark}
          subtitle="Personel ve sabit giderler dahil"
          title="Aylık Gider"
          tone="orange"
          value={formatCurrency(data.aylik_gider_toplami)}
        />
        <MetricCard
          icon={Wallet}
          subtitle={data.nakit_acigi_riski ? "Kritik seviye" : "Kontrol altında"}
          title="Kasa Bakiyesi"
          tone="purple"
          value={formatCurrency(data.kasa_bakiyesi)}
        />
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <div className="rounded-2xl border border-gray-800 bg-gray-950/70 p-5">
          <div className="mb-4 flex items-center gap-2">
            <BarChart3 className="h-4 w-4 text-blue-300" />
            <h2 className="text-sm font-semibold text-white">Aylık Nakit Akışı</h2>
          </div>
          {data.aylik_cashflow.length > 0 ? (
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={data.aylik_cashflow}>
                <CartesianGrid stroke="#273244" strokeDasharray="3 3" />
                <XAxis
                  dataKey="ay"
                  tick={{ fill: "#94a3b8", fontSize: 11 }}
                  tickFormatter={formatMonthLabel}
                />
                <YAxis
                  tick={{ fill: "#94a3b8", fontSize: 11 }}
                  tickFormatter={moneyAxis}
                  width={60}
                />
                <Tooltip
                  formatter={(value: number, name: string) => [
                    formatCurrency(value),
                    name === "tahsilat" ? "Tahsilat" : "Gider"
                  ]}
                  labelFormatter={(label) => formatMonthLabel(label)}
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    border: "1px solid #334155",
                    borderRadius: "12px",
                    boxShadow: "0 4px 24px rgba(0,0,0,0.5)"
                  }}
                  labelStyle={{ color: "#94a3b8", fontSize: 11 }}
                  itemStyle={{ color: "#e2e8f0", fontSize: 13 }}
                  cursor={{ fill: "rgba(255,255,255,0.04)" }}
                />
                <Bar dataKey="tahsilat" fill="#22c55e" radius={[6, 6, 0, 0]} />
                <Bar dataKey="gider" fill="#ef4444" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex h-64 items-center justify-center text-sm text-gray-400">
              Nakit akışı verisi henüz yok.
            </div>
          )}
        </div>

        <div className="rounded-2xl border border-gray-800 bg-gray-950/70 p-5">
          <div className="mb-4 flex items-center gap-2">
            <AlertCircle className="h-4 w-4 text-orange-300" />
            <h2 className="text-sm font-semibold text-white">Gecikme Uyarıları</h2>
          </div>
          {data.gecikme_uyarilari.length > 0 ? (
            <div className="max-h-[340px] overflow-y-auto scrollbar-thin space-y-3">
              {data.gecikme_uyarilari.map((item) => (
                <div
                  key={`${item.musteri}-${item.vade_tarihi}`}
                  className="rounded-xl border border-gray-800 bg-gray-900/80 p-4"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="font-medium text-white">{item.musteri}</p>
                      <p className="mt-1 text-xs text-gray-400">
                        Vade: {formatShortDate(item.vade_tarihi)}
                      </p>
                    </div>
                    <span className={`rounded-full border px-2 py-1 text-xs ${getRiskClasses(item.risk)}`}>
                      {item.gecikme_gunu} gün
                    </span>
                  </div>
                  <div className="mt-3 flex items-center justify-between text-sm">
                    <span className="text-gray-400">Riskli tutar</span>
                    <span className="font-semibold text-white">{formatCurrency(item.tutar)}</span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="flex h-64 items-center justify-center text-sm text-gray-400">
              Şu anda gecikme uyarısı yok.
            </div>
          )}
        </div>
      </div>

      <div className="rounded-2xl border border-gray-800 bg-gray-950/70 p-5">
        <h2 className="mb-4 text-sm font-semibold text-white">Bu Hafta Ödenecekler</h2>
        {data.bu_hafta_odemeler.length > 0 ? (
          <div className="max-h-[320px] overflow-y-auto scrollbar-thin grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {data.bu_hafta_odemeler.map((item) => (
              <div key={`${item.gider_adi}-${item.odeme_gunu}`} className="rounded-xl border border-gray-800 bg-gray-900/80 p-4">
                <p className="font-medium text-white">{item.gider_adi}</p>
                <p className="mt-1 text-xs text-gray-400">
                  {item.kategori || "Ödeme"} · Gün {item.odeme_gunu}
                </p>
                <p className="mt-3 text-lg font-semibold text-white">{formatCurrency(item.tutar)}</p>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-sm text-gray-400">Önümüzdeki 7 gün için planlı ödeme görünmüyor.</div>
        )}
      </div>
    </div>
  );
}
