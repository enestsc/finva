"use client";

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

function formatCurrency(value: number | string | null | undefined) {
  const num = parseFloat(String(value || 0));
  if (isNaN(num)) return "₺0";
  return new Intl.NumberFormat("tr-TR", {
    style: "currency",
    currency: "TRY",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(num);
}

const CHART_COLORS = ["#3B82F6", "#8B5CF6", "#10B981", "#F59E0B", "#EF4444", "#06B6D4"];
const VARLIK_TABS = ["Tümü", "Hisse", "Kripto", "Döviz", "Altın", "Fon", "Tahvil"];

// ─── Satır Ekleme Modal (yeniden kullanılabilir) ──────────────────────────────

function AddRowModal({
  table,
  onClose,
  onSave,
}: {
  table: any;
  onClose: () => void;
  onSave: (data: Record<string, any>) => void;
}) {
  const [formData, setFormData] = useState<Record<string, any>>({});

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="w-full max-w-lg bg-gray-900 border border-gray-700 rounded-2xl p-6 shadow-2xl">
        <div className="flex items-center justify-between mb-5">
          <h3 className="text-lg font-semibold text-white">
            {table.icon} Yeni {table.display_name} Ekle
          </h3>
          <button onClick={onClose} className="text-gray-400 hover:text-white">
            <X className="w-5 h-5" />
          </button>
        </div>
        <form
          onSubmit={(e) => { e.preventDefault(); onSave(formData); }}
          className="space-y-3"
        >
          {table.columns.filter((c: any) => !c.is_hidden).map((col: any) => (
            <div key={col.id}>
              <label className="block text-xs text-gray-400 mb-1">
                {col.display_name}
                {col.is_required && <span className="text-red-400 ml-1">*</span>}
              </label>
              {col.data_type === "select" && col.options ? (
                <select
                  className="w-full px-3 py-2 rounded-lg bg-gray-800 border border-gray-600 text-white text-sm focus:outline-none focus:border-blue-500"
                  value={formData[col.name] || ""}
                  onChange={(e) => setFormData({ ...formData, [col.name]: e.target.value })}
                  required={col.is_required}
                >
                  <option value="">Seçin...</option>
                  {col.options.map((opt: string) => <option key={opt}>{opt}</option>)}
                </select>
              ) : (
                <input
                  type={
                    col.data_type === "date" ? "date" :
                    ["integer","currency","decimal","percentage"].includes(col.data_type) ? "number" :
                    "text"
                  }
                  step={["decimal","percentage"].includes(col.data_type) ? "any" : undefined}
                  className="w-full px-3 py-2 rounded-lg bg-gray-800 border border-gray-600 text-white text-sm focus:outline-none focus:border-blue-500"
                  value={formData[col.name] ?? ""}
                  onChange={(e) => setFormData({
                    ...formData,
                    [col.name]: ["integer","currency","decimal","percentage"].includes(col.data_type)
                      ? parseFloat(e.target.value) || 0
                      : e.target.value
                  })}
                  required={col.is_required}
                  placeholder={col.display_name}
                />
              )}
            </div>
          ))}
          <div className="flex justify-end gap-3 pt-3">
            <button type="button" onClick={onClose} className="px-4 py-2 text-sm text-gray-400 hover:text-white">İptal</button>
            <button type="submit" className="px-4 py-2 rounded-lg bg-emerald-600 text-white text-sm font-medium hover:bg-emerald-500">Kaydet</button>
          </div>
        </form>
      </div>
    </div>
  );
}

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

  const addRowMutation = useMutation({
    mutationFn: (data: Record<string, any>) => tablesApi.addRow(portfoyTable!.id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["rows", portfoyTable?.id] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      setShowModal(false);
    },
  });

  const deleteRowMutation = useMutation({
    mutationFn: (rowId: string) => tablesApi.deleteRow(portfoyTable!.id, rowId),
    onSuccess: () => {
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

  if (tablesLoading) {
    return <div className="p-6"><div className="h-64 rounded-xl bg-gray-800/50 animate-pulse" /></div>;
  }

  if (!portfoyTable) {
    return (
      <div className="p-6">
        <EmptyState
          className="bg-gray-900/40"
          description='Onboarding aşamasında "Yatırım Portföyü" modülünü seçerek bu bölümü etkinleştirebilirsiniz.'
          icon={TrendingUp}
          title="Portföy tablosu bulunamadı"
        />
      </div>
    );
  }

  return (
    <div className="p-6 space-y-5">
      {/* Başlık */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <TrendingUp className="w-6 h-6 text-emerald-400" />
            Yatırım Portföyüm
          </h1>
          <p className="text-sm text-gray-400 mt-1">
            {allRows.length} pozisyon
          </p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-emerald-600 text-white text-sm font-medium hover:bg-emerald-500 transition-colors"
        >
          <Plus className="w-4 h-4" />
          Varlık Ekle
        </button>
      </div>

      {/* Özet Kartlar */}
      <div className="grid grid-cols-3 gap-4">
        <div className="p-4 rounded-xl bg-gray-900/60 border border-gray-800">
          <p className="text-xs text-gray-400 mb-1">Toplam Değer</p>
          <p className="text-xl font-bold text-white">{new Intl.NumberFormat("tr-TR", { style: "currency", currency: "TRY", maximumFractionDigits: 0 }).format(toplam_deger)}</p>
        </div>
        <div className="p-4 rounded-xl bg-gray-900/60 border border-gray-800">
          <p className="text-xs text-gray-400 mb-1">Net Kar/Zarar</p>
          <p className={`text-xl font-bold ${toplam_deger - toplam_maliyet >= 0 ? "text-emerald-400" : "text-red-400"}`}>
            {toplam_deger - toplam_maliyet >= 0 ? "+" : ""}{new Intl.NumberFormat("tr-TR", { style: "currency", currency: "TRY", maximumFractionDigits: 0 }).format(toplam_deger - toplam_maliyet)}
          </p>
        </div>
        <div className="p-4 rounded-xl bg-gray-900/60 border border-gray-800">
          <p className="text-xs text-gray-400 mb-1">Getiri</p>
          <p className={`text-xl font-bold flex items-center gap-1 ${getiri_pct >= 0 ? "text-emerald-400" : "text-red-400"}`}>
            {getiri_pct >= 0 ? <ArrowUpRight className="w-5 h-5" /> : <ArrowDownRight className="w-5 h-5" />}
            {Math.abs(getiri_pct).toFixed(2).replace(".", ",")}%
          </p>
        </div>
      </div>

      {/* Pie Chart + Tablo */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        {/* Dağılım Pie */}
        {pieData.length > 0 && (
          <div className="p-4 rounded-xl bg-gray-900/60 border border-gray-800">
            <p className="text-sm font-medium text-gray-300 mb-3">Varlık Dağılımı</p>
            <ResponsiveContainer width="100%" height={180}>
              <PieChart>
                <Pie data={pieData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={65} innerRadius={30} paddingAngle={2}>
                  {pieData.map((_, i) => (
                    <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  formatter={(v: number) => [formatCurrency(v), ""]}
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
        <div className={`rounded-xl bg-gray-900/60 border border-gray-800 overflow-hidden ${pieData.length > 0 ? "xl:col-span-2" : "xl:col-span-3"}`}>
          {/* Sekme Filtreler */}
          <div className="flex items-center gap-1 px-4 py-3 border-b border-gray-800 overflow-x-auto">
            {VARLIK_TABS.map((tab) => (
              <button
                key={tab}
                onClick={() => setAktifTab(tab)}
                className={`px-3 py-1 rounded-full text-xs font-medium whitespace-nowrap transition-colors ${
                  aktifTab === tab
                    ? "bg-emerald-600 text-white"
                    : "text-gray-400 hover:text-white hover:bg-gray-700"
                }`}
              >
                {tab}
              </button>
            ))}
            <div className="ml-auto relative shrink-0">
              <Search className="w-3.5 h-3.5 absolute left-2.5 top-1/2 -translate-y-1/2 text-gray-500" />
              <input
                type="text"
                placeholder="Ara..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="pl-8 pr-3 py-1 text-xs bg-gray-800 border border-gray-700 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:border-emerald-500 w-28"
              />
            </div>
          </div>

          <div className="overflow-x-auto max-h-[480px] overflow-y-auto scrollbar-thin">
            {rowsLoading ? (
              <div className="py-8 text-center text-gray-500 text-sm">Yükleniyor...</div>
            ) : rows.length === 0 ? (
              <div className="p-4">
                <EmptyState
                  actionLabel="Varlık ekle"
                  className="border-gray-800 bg-transparent py-8"
                  description="Portföyünüz henüz boş. İlk varlığı eklediğinizde dağılım ve getiri kartları canlanır."
                  icon={TrendingUp}
                  onAction={() => setShowModal(true)}
                  title="Portföyde varlık yok"
                />
              </div>
            ) : (
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-gray-800">
                    {["Varlık", "Tür", "Miktar", "Alış", "Güncel", "Değer", "Getiri", ""].map((h) => (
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
                        <td className="px-4 py-2.5 text-gray-300">{formatCurrency(alis)}</td>
                        <td className="px-4 py-2.5 text-gray-300">{formatCurrency(guncel)}</td>
                        <td className="px-4 py-2.5 text-gray-300">{formatCurrency(deger)}</td>
                        <td className="px-4 py-2.5">
                          <span className={`flex items-center gap-1 text-xs font-medium ${getiri >= 0 ? "text-emerald-400" : "text-red-400"}`}>
                            {getiri >= 0 ? <ArrowUpRight className="w-3.5 h-3.5" /> : <ArrowDownRight className="w-3.5 h-3.5" />}
                            {Math.abs(getiri).toFixed(1)}%
                          </span>
                        </td>
                        <td className="px-4 py-2.5 text-right">
                          <button
                            onClick={() => {
                              if (confirm("Bu varlığı silmek istediğinizden emin misiniz?")) {
                                deleteRowMutation.mutate(row.id);
                              }
                            }}
                            className="text-xs text-gray-500 hover:text-red-400"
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

      {showModal && portfoyTable && (
        <AddRowModal
          table={portfoyTable}
          onClose={() => setShowModal(false)}
          onSave={(data) => addRowMutation.mutate(data)}
        />
      )}
    </div>
  );
}
