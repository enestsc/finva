"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BarChart3, CalendarRange, Plus } from "lucide-react";
import { useMemo, useState } from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { CompanyRowModal, formatCurrency, formatShortDate } from "@/components/sirket/shared";
import { dashboardApi, tablesApi, toolsApi } from "@/lib/api";

const RANGE_OPTIONS = [30, 60, 90];

export default function NakitAkisiPage() {
  const [dayRange, setDayRange] = useState(30);
  const [showModal, setShowModal] = useState(false);
  const queryClient = useQueryClient();

  const { data: dashboardData } = useQuery({
    queryKey: ["dashboard", "sirket"],
    queryFn: dashboardApi.sirket,
  });

  const { data: tablesData } = useQuery({
    queryKey: ["tables"],
    queryFn: tablesApi.list,
  });

  const nakitAkisiTable = tablesData?.tables?.find((table: any) => table.name === "nakit_akisi");

  const addRowMutation = useMutation({
    mutationFn: (payload: Record<string, any>) => tablesApi.addRow(nakitAkisiTable!.id, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["rows", nakitAkisiTable?.id] });
      queryClient.invalidateQueries({ queryKey: ["dashboard", "sirket"] });
      queryClient.invalidateQueries({ queryKey: ["tools", "cashflow", dayRange] });
      setShowModal(false);
    },
  });

  const { data: projectionData, isLoading } = useQuery({
    queryKey: ["tools", "cashflow", dayRange, dashboardData?.kasa_bakiyesi],
    queryFn: () =>
      toolsApi.cashflowProjection({
        baslangic_kasasi: dashboardData?.kasa_bakiyesi || 0,
        gun_sayisi: dayRange,
      }),
    enabled: dashboardData !== undefined,
  });

  const negativeDays = useMemo(
    () => projectionData?.gunluk_bakiye.filter((day) => day.kumulatif < 0) || [],
    [projectionData],
  );

  if (!nakitAkisiTable && !tablesData) {
    return <div className="p-6 text-sm text-gray-400">Yükleniyor...</div>;
  }

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-white">
            <BarChart3 className="h-6 w-6 text-emerald-300" />
            Nakit Akışı
          </h1>
          <p className="mt-1 text-sm text-gray-400">Kasa hareketlerinizi ve ileriye dönük riskleri izleyin.</p>
        </div>
        {nakitAkisiTable ? (
          <button
            className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-emerald-500"
            onClick={() => setShowModal(true)}
          >
            <Plus className="h-4 w-4" />
            Hareket Ekle
          </button>
        ) : null}
      </div>

      <div className="rounded-2xl border border-gray-800 bg-gray-950/70 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <CalendarRange className="h-4 w-4 text-gray-400" />
          {RANGE_OPTIONS.map((option) => (
            <button
              key={option}
              className={`rounded-full px-3 py-1 text-xs font-medium transition-colors ${
                dayRange === option ? "bg-emerald-600 text-white" : "bg-gray-900 text-gray-300 hover:bg-gray-800"
              }`}
              onClick={() => setDayRange(option)}
            >
              {option} Gün
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-[2fr_1fr]">
        <div className="rounded-2xl border border-gray-800 bg-gray-950/70 p-5">
          <h2 className="mb-4 text-sm font-semibold text-white">Projeksiyon Eğrisi</h2>
          {isLoading || !projectionData ? (
            <div className="flex h-72 items-center justify-center text-sm text-gray-500">Projeksiyon hesaplanıyor...</div>
          ) : (
            <ResponsiveContainer width="100%" height={280}>
              <AreaChart data={projectionData.gunluk_bakiye}>
                <defs>
                  <linearGradient id="cashflowGradient" x1="0" x2="0" y1="0" y2="1">
                    <stop offset="5%" stopColor="#10b981" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="#273244" strokeDasharray="3 3" />
                <XAxis
                  dataKey="tarih"
                  tick={{ fill: "#94a3b8", fontSize: 11 }}
                  tickFormatter={(value) => formatShortDate(value)}
                />
                <YAxis
                  tick={{ fill: "#94a3b8", fontSize: 11 }}
                  tickFormatter={(value) => `₺${Math.round(value / 1000)}K`}
                  width={60}
                />
                <Tooltip
                  formatter={(value: number) => formatCurrency(value)}
                  labelFormatter={(label) => formatShortDate(String(label))}
                  contentStyle={{
                    backgroundColor: "#020617",
                    border: "1px solid #334155",
                    borderRadius: "12px",
                  }}
                />
                <Area dataKey="kumulatif" fill="url(#cashflowGradient)" stroke="#10b981" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="space-y-4">
          <div className="rounded-2xl border border-gray-800 bg-gray-950/70 p-5">
            <h2 className="mb-4 text-sm font-semibold text-white">Özet</h2>
            <div className="space-y-3 text-sm">
              <div className="flex items-center justify-between text-gray-300">
                <span>Başlangıç Kasası</span>
                <strong className="text-white">{formatCurrency(dashboardData?.kasa_bakiyesi || 0)}</strong>
              </div>
              <div className="flex items-center justify-between text-gray-300">
                <span>En Düşük Nokta</span>
                <strong className={projectionData?.min_bakiye?.kumulatif && projectionData.min_bakiye.kumulatif < 0 ? "text-red-300" : "text-white"}>
                  {formatCurrency(projectionData?.min_bakiye?.kumulatif || 0)}
                </strong>
              </div>
              <div className="flex items-center justify-between text-gray-300">
                <span>En Yüksek Nokta</span>
                <strong className="text-white">{formatCurrency(projectionData?.max_bakiye?.kumulatif || 0)}</strong>
              </div>
              <div className="flex items-center justify-between text-gray-300">
                <span>Açık Riski</span>
                <strong className={projectionData?.nakit_acigi_var_mi ? "text-red-300" : "text-green-300"}>
                  {projectionData?.nakit_acigi_var_mi ? "Var" : "Yok"}
                </strong>
              </div>
            </div>
          </div>

          <div className="rounded-2xl border border-gray-800 bg-gray-950/70 p-5">
            <h2 className="mb-4 text-sm font-semibold text-white">Negatif Günler</h2>
            {negativeDays.length > 0 ? (
              <div className="space-y-2">
                {negativeDays.slice(0, 6).map((day) => (
                  <div key={day.tarih} className="rounded-xl border border-red-500/20 bg-red-500/10 p-3">
                    <p className="text-sm font-medium text-white">{formatShortDate(day.tarih)}</p>
                    <p className="mt-1 text-xs text-red-300">{formatCurrency(day.kumulatif)}</p>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-sm text-gray-500">Seçilen dönemde negatif bakiye görünmüyor.</div>
            )}
          </div>
        </div>
      </div>

      {showModal && nakitAkisiTable ? (
        <CompanyRowModal
          table={nakitAkisiTable}
          title="Yeni Nakit Hareketi"
          onClose={() => setShowModal(false)}
          onSave={(payload) => addRowMutation.mutate(payload)}
        />
      ) : null}
    </div>
  );
}
