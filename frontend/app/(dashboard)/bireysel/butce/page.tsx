"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { tablesApi } from "@/lib/api";
import { useState } from "react";
import {
  Wallet,
  Plus,
  TrendingUp,
  TrendingDown,
  X,
} from "lucide-react";
import { EmptyState } from "@/components/ui/EmptyState";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend,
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

const GELIR_COLOR = "#10B981";
const GIDER_COLOR = "#EF4444";
const KATEGORİ_COLORS = ["#3B82F6", "#8B5CF6", "#10B981", "#F59E0B", "#EF4444", "#06B6D4", "#F97316"];

// ─── Modal ────────────────────────────────────────────────────────────────────

function AddRowModal({ table, onClose, onSave }: { table: any; onClose: () => void; onSave: (d: any) => void }) {
  const [formData, setFormData] = useState<Record<string, any>>({});

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="w-full max-w-md bg-gray-900 border border-gray-700 rounded-2xl p-6 shadow-2xl">
        <div className="flex items-center justify-between mb-5">
          <h3 className="text-lg font-semibold text-white">{table.icon} Yeni Kayıt</h3>
          <button onClick={onClose}><X className="w-5 h-5 text-gray-400" /></button>
        </div>
        <form onSubmit={(e) => { e.preventDefault(); onSave(formData); }} className="space-y-3">
          {table.columns.filter((c: any) => !c.is_hidden).map((col: any) => (
            <div key={col.id}>
              <label className="block text-xs text-gray-400 mb-1">
                {col.display_name}{col.is_required && <span className="text-red-400 ml-1">*</span>}
              </label>
              {col.data_type === "select" && col.options ? (
                <select
                  className="w-full px-3 py-2 rounded-lg bg-gray-800 border border-gray-600 text-white text-sm"
                  value={formData[col.name] || ""}
                  onChange={(e) => setFormData({ ...formData, [col.name]: e.target.value })}
                  required={col.is_required}
                >
                  <option value="">Seçin...</option>
                  {col.options.map((o: string) => <option key={o}>{o}</option>)}
                </select>
              ) : (
                <input
                  type={col.data_type === "date" ? "date" : ["integer","currency","decimal","percentage"].includes(col.data_type) ? "number" : "text"}
                  step={["decimal","percentage"].includes(col.data_type) ? "any" : undefined}
                  className="w-full px-3 py-2 rounded-lg bg-gray-800 border border-gray-600 text-white text-sm"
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
          <div className="flex justify-end gap-3 pt-2">
            <button type="button" onClick={onClose} className="px-4 py-2 text-sm text-gray-400 hover:text-white">İptal</button>
            <button type="submit" className="px-4 py-2 rounded-lg bg-amber-600 text-white text-sm font-medium hover:bg-amber-500">Kaydet</button>
          </div>
        </form>
      </div>
    </div>
  );
}

// ─── Ana Sayfa ────────────────────────────────────────────────────────────────

export default function ButcePage() {
  const [showModal, setShowModal] = useState(false);
  const queryClient = useQueryClient();

  const { data: tablesData, isLoading } = useQuery({
    queryKey: ["tables"],
    queryFn: tablesApi.list,
  });

  const gelirGiderTable = tablesData?.tables?.find((t: any) => t.name === "gelir_gider");

  const { data: rowsData } = useQuery({
    queryKey: ["rows", gelirGiderTable?.id],
    queryFn: () => tablesApi.getRows(gelirGiderTable!.id, { limit: 200 }),
    enabled: !!gelirGiderTable?.id,
  });

  const addRowMutation = useMutation({
    mutationFn: (data: Record<string, any>) => tablesApi.addRow(gelirGiderTable!.id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["rows", gelirGiderTable?.id] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      setShowModal(false);
    },
  });

  const deleteRowMutation = useMutation({
    mutationFn: (rowId: string) => tablesApi.deleteRow(gelirGiderTable!.id, rowId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["rows", gelirGiderTable?.id] });
    },
  });

  const rows = rowsData?.rows || [];
  const gelirler = rows.filter((r: any) => r.data.tur === "Gelir");
  const giderler = rows.filter((r: any) => r.data.tur === "Gider");
  const toplamGelir = gelirler.reduce((s: number, r: any) => s + (parseFloat(r.data.tutar) || 0), 0);
  const toplamGider = giderler.reduce((s: number, r: any) => s + (parseFloat(r.data.tutar) || 0), 0);
  const netFark = toplamGelir - toplamGider;

  // Kategori bazlı dağılım (giderler)
  const kategoriMap: Record<string, number> = {};
  giderler.forEach((r: any) => {
    const kat = r.data.kategori || "Diğer";
    kategoriMap[kat] = (kategoriMap[kat] || 0) + (parseFloat(r.data.tutar) || 0);
  });
  const pieData = Object.entries(kategoriMap).map(([name, value]) => ({ name, value }));

  // Bar chart verisi (basit — tüm aylık veriler)
  const barData = [
    { name: "Gelir", tutar: toplamGelir, fill: GELIR_COLOR },
    { name: "Gider", tutar: toplamGider, fill: GIDER_COLOR },
  ];

  if (isLoading) {
    return <div className="p-6"><div className="h-64 rounded-xl bg-gray-800/50 animate-pulse" /></div>;
  }

  if (!gelirGiderTable) {
    return (
      <div className="p-6">
        <EmptyState
          className="bg-gray-900/40"
          description='Onboarding aşamasında "Kişisel Bütçe" modülünü seçerek bu alanı etkinleştirebilirsiniz.'
          icon={Wallet}
          title="Bütçe tablosu bulunamadı"
        />
      </div>
    );
  }

  return (
    <div className="p-6 space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Wallet className="w-6 h-6 text-amber-400" />
            Kişisel Bütçe
          </h1>
          <p className="text-sm text-gray-400 mt-1">{rows.length} kayıt</p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-amber-600 text-white text-sm font-medium hover:bg-amber-500 transition-colors"
        >
          <Plus className="w-4 h-4" />
          Kayıt Ekle
        </button>
      </div>

      {/* Özet Kartlar */}
      <div className="grid grid-cols-3 gap-4">
        <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/20">
          <p className="text-xs text-gray-400 mb-1">Toplam Gelir</p>
          <p className="text-xl font-bold text-emerald-400 flex items-center gap-1">
            <TrendingUp className="w-4 h-4" />
            {formatCurrency(toplamGelir)}
          </p>
        </div>
        <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/20">
          <p className="text-xs text-gray-400 mb-1">Toplam Gider</p>
          <p className="text-xl font-bold text-red-400 flex items-center gap-1">
            <TrendingDown className="w-4 h-4" />
            {formatCurrency(toplamGider)}
          </p>
        </div>
        <div className={`p-4 rounded-xl border ${netFark >= 0 ? "bg-emerald-500/10 border-emerald-500/20" : "bg-red-500/10 border-red-500/20"}`}>
          <p className="text-xs text-gray-400 mb-1">Net Tasarruf</p>
          <p className={`text-xl font-bold ${netFark >= 0 ? "text-emerald-400" : "text-red-400"}`}>
            {netFark >= 0 ? "+" : ""}{formatCurrency(netFark)}
          </p>
        </div>
      </div>

      {/* Grafikler */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <div className="p-4 rounded-xl bg-gray-900/60 border border-gray-800">
          <p className="text-sm font-medium text-gray-300 mb-3">Gelir / Gider Karşılaştırması</p>
          <ResponsiveContainer width="100%" height={180}>
            <BarChart data={barData} barSize={48}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="name" tick={{ fill: "#9CA3AF", fontSize: 12 }} />
              <YAxis tick={{ fill: "#9CA3AF", fontSize: 11 }} tickFormatter={(v) => `₺${(v / 1000).toFixed(0)}K`} width={55} />
              <Tooltip
                formatter={(v: number) => [formatCurrency(v), "Tutar"]}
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
              <Bar dataKey="tutar" radius={[4, 4, 0, 0]}>
                {barData.map((entry, i) => (
                  <Cell key={i} fill={entry.fill} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        {pieData.length > 0 && (
          <div className="p-4 rounded-xl bg-gray-900/60 border border-gray-800">
            <p className="text-sm font-medium text-gray-300 mb-3">Gider Kategorileri</p>
            <ResponsiveContainer width="100%" height={180}>
              <PieChart>
                <Pie data={pieData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={65} innerRadius={30} paddingAngle={2}>
                  {pieData.map((_, i) => (
                    <Cell key={i} fill={KATEGORİ_COLORS[i % KATEGORİ_COLORS.length]} />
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
      </div>

      {/* Tablo */}
      <div className="rounded-xl bg-gray-900/60 border border-gray-800 overflow-hidden">
        <div className="px-5 py-3 border-b border-gray-800">
          <h2 className="text-sm font-semibold text-gray-300">Gelir & Gider Listesi</h2>
        </div>
        <div className="overflow-x-auto max-h-[480px] overflow-y-auto scrollbar-thin">
          {rows.length === 0 ? (
            <div className="p-4">
              <EmptyState
                actionLabel="İlk kaydı ekle"
                className="border-gray-800 bg-transparent py-8"
                description="Bu tabloda henüz gelir veya gider kaydı yok. İlk hareketi ekleyerek bütçe trendlerini görebilirsiniz."
                icon={Wallet}
                onAction={() => setShowModal(true)}
                title="Bütçe kaydı bulunamadı"
              />
            </div>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-800">
                  {["Açıklama", "Tür", "Kategori", "Tutar", "Tarih", "Tekrar", ""].map((h) => (
                    <th key={h} className="px-4 py-2.5 text-left text-xs font-medium text-gray-400">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map((row: any) => (
                  <tr key={row.id} className="border-b border-gray-800/50 hover:bg-gray-800/30 transition-colors">
                    <td className="px-4 py-2.5 text-white">{row.data.aciklama || "-"}</td>
                    <td className="px-4 py-2.5">
                      <span className={`px-2 py-0.5 rounded-full text-xs ${row.data.tur === "Gelir" ? "bg-emerald-500/20 text-emerald-400" : "bg-red-500/20 text-red-400"}`}>
                        {row.data.tur || "-"}
                      </span>
                    </td>
                    <td className="px-4 py-2.5 text-gray-400 text-xs">{row.data.kategori || "-"}</td>
                    <td className="px-4 py-2.5 font-medium text-white">{formatCurrency(row.data.tutar)}</td>
                    <td className="px-4 py-2.5 text-gray-400 text-xs">{row.data.tarih || "-"}</td>
                    <td className="px-4 py-2.5 text-gray-400 text-xs">{row.data.tekrar || "-"}</td>
                    <td className="px-4 py-2.5 text-right">
                      <button
                        onClick={() => {
                          if (confirm("Bu kaydı silmek istediğinizden emin misiniz?")) {
                            deleteRowMutation.mutate(row.id);
                          }
                        }}
                        className="text-xs text-gray-500 hover:text-red-400"
                      >
                        Sil
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {showModal && gelirGiderTable && (
        <AddRowModal
          table={gelirGiderTable}
          onClose={() => setShowModal(false)}
          onSave={(data) => addRowMutation.mutate(data)}
        />
      )}
    </div>
  );
}
