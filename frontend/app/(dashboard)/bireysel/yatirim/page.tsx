"use client";

import { money, priceDate, shortDate } from "@/lib/utils";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { tablesApi } from "@/lib/api";
import { useState } from "react";
import {
  TrendingUp,
  Plus,
  Search,
  ArrowUpRight,
  ArrowDownRight,
  X,
} from "lucide-react";
import { PriceUpdateModal } from "@/components/finance/PriceUpdateModal";
import { RowModal } from "@/components/finance/RowModal";
import { EmptyState } from "@/components/ui/EmptyState";
import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";

// ─── Formatlayıcılar ──────────────────────────────────────────────────────────


const CHART_COLORS = ["#3B82F6", "#8B5CF6", "#10B981", "#F59E0B", "#EF4444", "#06B6D4"];
const VARLIK_TABS = ["Tümü", "Hisse", "Kripto", "Döviz", "Altın", "Fon", "Tahvil"];

// ─── Ana Sayfa ────────────────────────────────────────────────────────────────

export default function YatirimPage() {
  const [aktifTab, setAktifTab] = useState("Tümü");
  const [search, setSearch] = useState("");
  const [showModal, setShowModal] = useState(false);
  const queryClient = useQueryClient();

  const { data: tablesData, isLoading: tablesLoading } = useQuery({
    queryKey: ["tables"],
    queryFn: tablesApi.list,
  });

  const portfoyTable = tablesData?.tables?.find((t: any) => t.name === "portfoy");

  const { data: rowsData, isLoading: rowsLoading } = useQuery({
    queryKey: ["rows", portfoyTable?.id, search, aktifTab],
    queryFn: () => tablesApi.getRows(portfoyTable!.id, {
      limit: 200,
      search: search || undefined,
    }),
    enabled: !!portfoyTable?.id,
  });

  const [editRow, setEditRow] = useState<any>(null);
  const [updatingPrices, setUpdatingPrices] = useState(false);

  const deleteRowMutation = useMutation({
    mutationFn: (rowId: string) => tablesApi.deleteRow(portfoyTable!.id, rowId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["finance"] });
      queryClient.invalidateQueries({ queryKey: ["rows", portfoyTable?.id] });
    },
  });

  const allRows = rowsData?.rows || [];
  const rows = aktifTab === "Tümü"
    ? allRows
    : allRows.filter((r: any) => r.data.varlik_turu === aktifTab);

  // Özet hesaplamaları
  const toplam_maliyet = allRows.reduce((sum: number, r: any) =>
    sum + (parseFloat(r.data.toplam_maliyet) || parseFloat(r.data.alis_fiyati) * parseFloat(r.data.miktar) || 0), 0);
  const toplam_deger = allRows.reduce((sum: number, r: any) =>
    sum + (parseFloat(r.data.guncel_deger) || parseFloat(r.data.guncel_fiyat) * parseFloat(r.data.miktar) || 0), 0);
  const getiri_pct = toplam_maliyet > 0 ? ((toplam_deger - toplam_maliyet) / toplam_maliyet) * 100 : 0;

  // Pie chart için varlık türü dağılımı
  const pieData = VARLIK_TABS.slice(1).map((tur) => ({
    name: tur,
    value: allRows
      .filter((r: any) => r.data.varlik_turu === tur)
      .reduce((s: number, r: any) =>
        s + (parseFloat(r.data.guncel_deger) || parseFloat(r.data.guncel_fiyat) * parseFloat(r.data.miktar) || 0), 0),
  })).filter((d) => d.value > 0);

  // Fiyatlar elle girildigi icin eskiyen kayitlar acikca soylenir.
  const STALE_DAYS = 7;
  const isStale = (iso: string) => Date.now() - new Date(iso).getTime() > STALE_DAYS * 86_400_000;
  const staleCount = allRows.filter((r: any) => isStale(priceDate(r))).length;

  if (tablesLoading) {
    return <div className="p-6"><div className="h-64 rounded-xl bg-gray-800/50 animate-pulse" /></div>;
  }

  if (!portfoyTable) {
    return (
      <div className="p-6">
        <EmptyState
          className="bg-gray-900/40"
          description='Onboarding aşamasında "Yatırım Portföyü" modülünü seçerek bu bölümü etkinleştirebilirsin.'
          icon={TrendingUp}
          title="Portföy tablosu bulunamadı"
        />
      </div>
    );
  }

  return (
    <div className="p-6 space-y-5">
      {/* Başlık */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <TrendingUp className="w-6 h-6 text-emerald-400" />
            Yatırım Portföyüm
          </h1>
          <p className="text-sm text-gray-400 mt-1">
            {allRows.length} pozisyon
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {allRows.length > 0 && !search && (
            <button
              className="rounded-lg border border-surface-border px-4 py-2 text-sm font-medium text-white hover:bg-white/5"
              onClick={() => setUpdatingPrices(true)}
              type="button"
            >
              Fiyatları güncelle
            </button>
          )}
        <button
          onClick={() => setShowModal(true)}
          className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-finva-600 text-white text-sm font-medium hover:bg-finva-700 transition-colors"
        >
          <Plus className="w-4 h-4" />
          Varlık Ekle
        </button>
        </div>
      </div>

      {staleCount > 0 && (
        <p className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-3 text-sm text-amber-200">
          {staleCount} varlığın fiyatı {STALE_DAYS} günden eski; toplam değer güncel olmayabilir.
        </p>
      )}

      {/* Özet Kartlar */}
      <div className="grid gap-4 sm:grid-cols-3">
        <div className="p-4 rounded-xl bg-gray-900/60 border border-gray-800">
          <p className="text-xs text-gray-400 mb-1">Toplam Değer</p>
          <p className="text-xl font-bold text-white">{money(toplam_deger)}</p>
        </div>
        <div className="p-4 rounded-xl bg-gray-900/60 border border-gray-800">
          <p className="text-xs text-gray-400 mb-1">Net Kar/Zarar</p>
          <p className={`text-xl font-bold ${toplam_deger - toplam_maliyet >= 0 ? "text-emerald-400" : "text-red-400"}`}>
            {toplam_deger - toplam_maliyet >= 0 ? "+" : ""}{money(toplam_deger - toplam_maliyet)}
          </p>
        </div>
        <div className="p-4 rounded-xl bg-gray-900/60 border border-gray-800">
          <p className="text-xs text-gray-400 mb-1">Getiri</p>
          <p className={`text-xl font-bold flex items-center gap-1 ${getiri_pct >= 0 ? "text-emerald-400" : "text-red-400"}`}>
            {getiri_pct >= 0 ? <ArrowUpRight className="w-5 h-5" /> : <ArrowDownRight className="w-5 h-5" />}
            %{Math.abs(getiri_pct).toFixed(2).replace(".", ",")}
          </p>
        </div>
      </div>

      {/* Pie Chart + Tablo */}
      <div className="grid grid-cols-1 gap-4">
        {/* Dağılım Pie */}
        {pieData.length > 0 && (
          <div className="p-4 rounded-xl bg-gray-900/60 border border-gray-800">
            <p className="text-sm font-medium text-gray-300 mb-3">Varlık Dağılımı</p>
            <ResponsiveContainer width="100%" height={180}>
              <PieChart>
                <Pie stroke="none" data={pieData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={65} innerRadius={30} paddingAngle={2}>
                  {pieData.map((_, i) => (
                    <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  formatter={(v: number) => [money(v), ""]}
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    border: "1px solid #334155",
                    borderRadius: "12px",
                    boxShadow: "0 4px 24px rgba(0,0,0,0.5)"
                  }}
                  labelStyle={{ color: "#94a3b8", fontSize: 11 }}
                  itemStyle={{ color: "#e2e8f0", fontSize: 13 }}
                />

                <Legend formatter={(v) => <span style={{ color: "#9CA3AF", fontSize: 11 }}>{v}</span>} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        )}

        {/* Pozisyon Tablosu */}
        <div className={`rounded-xl bg-gray-900/60 border border-gray-800 overflow-hidden`}>
          {/* Sekme Filtreler */}
          <div className="flex flex-wrap items-center gap-1 px-4 py-3 border-b border-gray-800">
            {VARLIK_TABS.map((tab) => (
              <button
                key={tab}
                onClick={() => setAktifTab(tab)}
                className={`px-3 py-1 rounded-full text-xs font-medium whitespace-nowrap transition-colors ${
                  aktifTab === tab
                    ? "bg-finva-600 text-white"
                    : "text-gray-400 hover:text-white hover:bg-gray-700"
                }`}
              >
                {tab}
              </button>
            ))}
            <div className="ml-auto relative shrink-0">
              <Search className="w-3.5 h-3.5 absolute left-2.5 top-1/2 -translate-y-1/2 text-gray-400" />
              <input
                type="text"
                placeholder="Ara..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="pl-8 pr-3 py-1 text-xs bg-gray-800 border border-gray-700 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:border-finva-600 w-28"
              />
            </div>
          </div>

          <div className="overflow-x-auto max-h-[480px] overflow-y-auto scrollbar-thin">
            {rowsLoading ? (
              <div className="py-8 text-center text-gray-400 text-sm">Yükleniyor...</div>
            ) : rows.length === 0 ? (
              <div className="p-4">
                <EmptyState
                  actionLabel="Varlık ekle"
                  className="border-gray-800 bg-transparent py-8"
                  description="Portföyün henüz boş. İlk varlığı eklediğinde dağılım ve getiri kartları canlanır."
                  icon={TrendingUp}
                  onAction={() => setShowModal(true)}
                  title="Portföyde varlık yok"
                />
              </div>
            ) : (
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-gray-800">
                    {["Varlık", "Tür", "Miktar", "Alış", "Güncel", "Değer", "Getiri", "Fiyat tarihi", ""].map((h) => (
                      <th key={h} className="px-4 py-2.5 text-left text-xs font-medium text-gray-400">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {rows.map((row: any) => {
                    const miktar = parseFloat(row.data.miktar) || 0;
                    const alis = parseFloat(row.data.alis_fiyati) || 0;
                    const guncel = parseFloat(row.data.guncel_fiyat) || 0;
                    const maliyet = miktar * alis;
                    const deger = miktar * guncel;
                    const getiri = maliyet > 0 ? ((deger - maliyet) / maliyet) * 100 : 0;

                    return (
                      <tr key={row.id} className="border-b border-gray-800/50 hover:bg-gray-800/30 transition-colors">
                        <td className="px-4 py-2.5 font-medium text-white">{row.data.varlik_adi || "-"}</td>
                        <td className="px-4 py-2.5 text-gray-400 text-xs">{row.data.varlik_turu || "-"}</td>
                        <td className="px-4 py-2.5 text-gray-300">{miktar.toLocaleString("tr-TR")}</td>
                        <td className="px-4 py-2.5 text-gray-300">{money(alis)}</td>
                        <td className="px-4 py-2.5 text-gray-300">{money(guncel)}</td>
                        <td className="px-4 py-2.5 text-gray-300">{money(deger)}</td>
                        <td className="px-4 py-2.5">
                          <span className={`flex items-center gap-1 text-xs font-medium ${getiri >= 0 ? "text-emerald-400" : "text-red-400"}`}>
                            {getiri >= 0 ? <ArrowUpRight className="w-3.5 h-3.5" /> : <ArrowDownRight className="w-3.5 h-3.5" />}
                            %{Math.abs(getiri).toFixed(1).replace(".", ",")}
                          </span>
                        </td>
                        <td className={`whitespace-nowrap px-4 py-2.5 text-xs ${isStale(priceDate(row)) ? "text-amber-300" : "text-gray-400"}`}>
                          {shortDate(priceDate(row))}
                        </td>
                        <td className="whitespace-nowrap px-4 py-2.5 text-right">
                          <button type="button" onClick={() => setEditRow(row)} className="mr-3 text-xs text-gray-400 hover:text-blue-400">
                            Düzenle
                          </button>
                          <button
                            onClick={() => {
                              if (confirm("Bu varlığı silmek istediğinden emin misin?")) {
                                deleteRowMutation.mutate(row.id);
                              }
                            }}
                            className="text-xs text-gray-400 hover:text-red-400"
                          >
                            Sil
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            )}
          </div>
        </div>
      </div>

      {updatingPrices && portfoyTable && (
        <PriceUpdateModal onClose={() => setUpdatingPrices(false)} rows={allRows} tableId={portfoyTable.id} />
      )}

      {(showModal || editRow) && portfoyTable && (
        <RowModal
          table={portfoyTable}
          row={editRow}
          onClose={() => { setShowModal(false); setEditRow(null); }}
        />
      )}
    </div>
  );
}
