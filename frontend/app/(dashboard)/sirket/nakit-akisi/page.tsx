"use client";

import { moneyAxis } from "@/lib/utils";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BarChart3, CalendarRange, Plus, TrendingDown, TrendingUp } from "lucide-react";
import { useMemo, useState } from "react";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { CompanyRowModal, formatCurrency, formatShortDate } from "@/components/sirket/shared";
import { dashboardApi, tablesApi, toolsApi } from "@/lib/api";

const RANGE_OPTIONS = [30, 60, 90];

export default function NakitAkisiPage() {
  const [dayRange, setDayRange] = useState(30);
  const [showModal, setShowModal] = useState(false);
  const queryClient = useQueryClient();

  const dashboardQuery = useQuery({
    queryKey: ["dashboard", "sirket"],
    queryFn: dashboardApi.sirket,
    staleTime: 60 * 1000,
  });

  const tablesQuery = useQuery({
    queryKey: ["tables"],
    queryFn: tablesApi.list,
    staleTime: 10 * 60 * 1000,
  });

  const nakitAkisiTable = tablesQuery.data?.tables.find((table) => table.name === "nakit_akisi");

  const addRowMutation = useMutation({
    mutationFn: (payload: Record<string, any>) => tablesApi.addRow(nakitAkisiTable!.id, payload),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["dashboard", "sirket"] }),
        queryClient.invalidateQueries({ queryKey: ["tools", "cashflow"] }),
        queryClient.invalidateQueries({ queryKey: ["rows-by-name", "nakit_akisi"] }),
      ]);
      setShowModal(false);
    },
  });

  const projectionQuery = useQuery({
    queryKey: ["tools", "cashflow", dayRange, dashboardQuery.data?.kasa_bakiyesi],
    queryFn: () =>
      toolsApi.cashflowProjection({
        baslangic_kasasi: dashboardQuery.data?.kasa_bakiyesi || 0,
        gun_sayisi: dayRange,
      }),
    enabled: dashboardQuery.data !== undefined,
    staleTime: 60 * 1000,
  });

  const negativeDays = useMemo(
    () => projectionQuery.data?.gunluk_bakiye.filter((day) => day.kumulatif < 0) || [],
    [projectionQuery.data],
  );

  if (tablesQuery.isLoading) {
    return <div className="p-6 text-sm text-gray-400">Nakit akışı modülü yükleniyor...</div>;
  }

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-white">
            <BarChart3 className="h-6 w-6 text-emerald-300" />
            Nakit Akışı
          </h1>
          <p className="mt-1 text-sm text-gray-400">Kasa hareketlerini, tahsilatları ve ileriye dönük açık riskini izle.</p>
        </div>
        {nakitAkisiTable ? (
          <button
            className="inline-flex items-center gap-2 rounded-lg bg-finva-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-finva-700"
            onClick={() => setShowModal(true)}
            type="button"
          >
            <Plus className="h-4 w-4" />
            Hareket Ekle
          </button>
        ) : null}
      </div>

      <div className="rounded-xl border border-gray-800 bg-gray-900/60 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <CalendarRange className="h-4 w-4 text-gray-400" />
          {RANGE_OPTIONS.map((option) => (
            <button
              key={option}
              className={`rounded-full px-3 py-1 text-xs font-medium transition-colors ${
                dayRange === option ? "bg-finva-600 text-white" : "bg-gray-900 text-gray-300 hover:bg-gray-800"
              }`}
              onClick={() => setDayRange(option)}
              type="button"
            >
              {option} Gün
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 items-start gap-4 xl:grid-cols-[2fr_1fr]">
        <div className="space-y-4">
        <div className="rounded-xl border border-gray-800 bg-gray-900/60 p-5">
          <h2 className="mb-4 text-sm font-semibold text-white">Projeksiyon eğrisi</h2>
          {projectionQuery.isLoading || !projectionQuery.data ? (
            <div className="flex h-72 items-center justify-center text-sm text-gray-400">Projeksiyon hesaplanıyor...</div>
          ) : (
            <ResponsiveContainer height={280} width="100%">
              <AreaChart data={projectionQuery.data.gunluk_bakiye}>
                <defs>
                  <linearGradient id="cashflowGradient" x1="0" x2="0" y1="0" y2="1">
                    <stop offset="5%" stopColor="#10b981" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="#273244" strokeDasharray="3 3" />
                <XAxis dataKey="tarih" tick={{ fill: "#94a3b8", fontSize: 11 }} tickFormatter={(value) => formatShortDate(value)} />
                <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} tickFormatter={moneyAxis} width={72} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    border: "1px solid #334155",
                    borderRadius: "12px",
                    boxShadow: "0 4px 24px rgba(0,0,0,0.5)"
                  }}
                  labelStyle={{ color: "#94a3b8", fontSize: 11 }}
                  itemStyle={{ color: "#e2e8f0", fontSize: 13 }}
                  formatter={(value: number) => [formatCurrency(value), "Kasa"]}
                  labelFormatter={(label) => formatShortDate(String(label))}
                />
                <Area dataKey="kumulatif" fill="url(#cashflowGradient)" stroke="#10b981" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          )}
        </div>

          <div className="rounded-xl border border-gray-800 bg-gray-900/60 p-5">
            <h2 className="mb-4 text-sm font-semibold text-white">Negatif günler</h2>
            {negativeDays.length > 0 ? (
              <div className="grid gap-2 sm:grid-cols-4">
                {negativeDays.slice(0, 4).map((day) => (
                  <div key={day.tarih} className="rounded-xl border border-red-500/20 bg-red-500/10 p-3">
                    <p className="text-sm font-medium text-white">{formatShortDate(day.tarih)}</p>
                    <p className="mt-1 text-xs text-red-300">{formatCurrency(day.kumulatif)}</p>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-sm text-gray-400">Seçilen dönemde negatif bakiye görünmüyor.</div>
            )}
          </div>
        </div>

        <div className="space-y-4">
          <div className="rounded-xl border border-gray-800 bg-gray-900/60 p-5">
            <h2 className="mb-4 text-sm font-semibold text-white">Özet</h2>
            <div className="space-y-3 text-sm">
              <div className="flex items-center justify-between text-gray-300">
                <span>Başlangıç kasası</span>
                <strong className="text-white">{formatCurrency(dashboardQuery.data?.kasa_bakiyesi || 0)}</strong>
              </div>
              <div className="flex items-center justify-between text-gray-300">
                <span>En düşük nokta</span>
                <strong className={projectionQuery.data?.min_bakiye?.kumulatif && projectionQuery.data.min_bakiye.kumulatif < 0 ? "text-red-300" : "text-white"}>
                  {formatCurrency(projectionQuery.data?.min_bakiye?.kumulatif || 0)}
                </strong>
              </div>
              <div className="flex items-center justify-between text-gray-300">
                <span>En yüksek nokta</span>
                <strong className="text-white">{formatCurrency(projectionQuery.data?.max_bakiye?.kumulatif || 0)}</strong>
              </div>
              <div className="flex items-center justify-between text-gray-300">
                <span>Açık riski</span>
                <strong className={projectionQuery.data?.nakit_acigi_var_mi ? "text-red-300" : "text-green-300"}>
                  {projectionQuery.data?.nakit_acigi_var_mi ? "Var" : "Yok"}
                </strong>
              </div>
            </div>
            {projectionQuery.data?.oneri ? (
              <div className="mt-4 rounded-xl border border-blue-500/20 bg-blue-500/10 p-3 text-sm text-blue-100/90">
                {projectionQuery.data.oneri}
              </div>
            ) : null}
          </div>
        </div>
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <div className="rounded-xl border border-gray-800 bg-gray-900/60 p-5">
          <div className="mb-4 flex items-center gap-2">
            <TrendingUp className="h-4 w-4 text-emerald-300" />
            <h2 className="text-sm font-semibold text-white">Beklenen tahsilatlar</h2>
          </div>
          {projectionQuery.data?.beklenen_tahsilatlar.length ? (
            <div className="max-h-[336px] overflow-y-auto scrollbar-thin space-y-3">
              {projectionQuery.data.beklenen_tahsilatlar.map((item) => (
                <div className="rounded-xl border border-gray-800 bg-gray-900/70 p-3" key={`${item.aciklama}-${item.beklenen_tarih}`}>
                  <div className="flex items-center justify-between gap-3">
                    <div>
                      <p className="font-medium text-white">{item.aciklama}</p>
                      <p className="mt-1 text-xs text-gray-400">{formatShortDate(item.beklenen_tarih || "")}</p>
                    </div>
                    <p className="text-sm font-semibold text-emerald-300">{formatCurrency(item.tutar)}</p>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-sm text-gray-400">Beklenen tahsilat bulunmuyor.</div>
          )}
        </div>

        <div className="rounded-xl border border-gray-800 bg-gray-900/60 p-5">
          <div className="mb-4 flex items-center gap-2">
            <TrendingDown className="h-4 w-4 text-red-300" />
            <h2 className="text-sm font-semibold text-white">Planlanan ödemeler</h2>
          </div>
          {projectionQuery.data?.planlanan_odemeler.length ? (
            <div className="max-h-[336px] overflow-y-auto scrollbar-thin space-y-3">
              {projectionQuery.data.planlanan_odemeler.map((item) => (
                <div className="rounded-xl border border-gray-800 bg-gray-900/70 p-3" key={`${item.aciklama}-${item.odeme_tarihi}`}>
                  <div className="flex items-center justify-between gap-3">
                    <div>
                      <p className="font-medium text-white">{item.aciklama}</p>
                      <p className="mt-1 text-xs text-gray-400">{formatShortDate(item.odeme_tarihi || "")}</p>
                    </div>
                    <p className="text-sm font-semibold text-red-300">{formatCurrency(item.tutar)}</p>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-sm text-gray-400">Planlanan ödeme bulunmuyor.</div>
          )}
        </div>
      </div>

      {showModal && nakitAkisiTable ? (
        <CompanyRowModal
          table={nakitAkisiTable}
          title="Yeni nakit hareketi"
          onClose={() => setShowModal(false)}
          onSave={(payload) => addRowMutation.mutate(payload)}
        />
      ) : null}
    </div>
  );
}
