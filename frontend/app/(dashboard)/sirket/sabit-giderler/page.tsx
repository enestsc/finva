"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Package, Plus } from "lucide-react";
import {
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";

import { CompanyRowModal, formatCurrency } from "@/components/sirket/shared";
import { tablesApi } from "@/lib/api";
import { useMemo, useState } from "react";

const COLORS = ["#3b82f6", "#8b5cf6", "#10b981", "#f59e0b", "#ef4444", "#06b6d4"];
const FILTERS = ["Tümü", "Kira", "Fatura", "Sigorta", "Yazılım", "Diğer"];

export default function SabitGiderlerPage() {
  const [activeFilter, setActiveFilter] = useState("Tümü");
  const [showModal, setShowModal] = useState(false);
  const queryClient = useQueryClient();

  const { data: tablesData } = useQuery({
    queryKey: ["tables"],
    queryFn: tablesApi.list,
  });

  const table = tablesData?.tables?.find((item: any) => item.name === "sabit_giderler");

  const { data: rowsData, isLoading } = useQuery({
    queryKey: ["rows", table?.id],
    queryFn: () => tablesApi.getRows(table!.id, { limit: 200 }),
    enabled: Boolean(table?.id),
  });

  const addRowMutation = useMutation({
    mutationFn: (payload: Record<string, any>) => tablesApi.addRow(table!.id, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["rows", table?.id] });
      queryClient.invalidateQueries({ queryKey: ["dashboard", "sirket"] });
      setShowModal(false);
    },
  });

  const deleteRowMutation = useMutation({
    mutationFn: (rowId: string) => tablesApi.deleteRow(table!.id, rowId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["rows", table?.id] });
      queryClient.invalidateQueries({ queryKey: ["dashboard", "sirket"] });
    },
  });

  const rows = rowsData?.rows || [];
  const filteredRows = rows.filter((row: any) => (activeFilter === "Tümü" ? true : row.data.kategori === activeFilter));
  const total = filteredRows.reduce((sum: number, row: any) => sum + (parseFloat(row.data.aylik_tutar) || 0), 0);

  const pieData = useMemo(() => {
    const categoryMap = new Map<string, number>();
    rows.forEach((row: any) => {
      const category = row.data.kategori || "Diğer";
      categoryMap.set(category, (categoryMap.get(category) || 0) + (parseFloat(row.data.aylik_tutar) || 0));
    });
    return Array.from(categoryMap.entries()).map(([name, value]) => ({ name, value }));
  }, [rows]);

  return (
    <div className="space-y-5 p-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-white">
            <Package className="h-6 w-6 text-orange-300" />
            Sabit Giderler
          </h1>
          <p className="mt-1 text-sm text-gray-400">Tekrarlayan işletme giderlerinizi kategori bazında izleyin.</p>
        </div>
        {table ? (
          <button
            className="inline-flex items-center gap-2 rounded-lg bg-orange-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-orange-500"
            onClick={() => setShowModal(true)}
          >
            <Plus className="h-4 w-4" />
            Gider Ekle
          </button>
        ) : null}
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-[1.2fr_1.8fr]">
        <div className="rounded-2xl border border-gray-800 bg-gray-950/70 p-5">
          <p className="text-sm text-gray-400">Filtrelenen Aylık Toplam</p>
          <p className="mt-2 text-3xl font-bold text-white">{formatCurrency(total)}</p>

          {pieData.length > 0 ? (
            <div className="mt-4">
              <ResponsiveContainer width="100%" height={240}>
                <PieChart>
                  <Pie data={pieData} dataKey="value" nameKey="name" innerRadius={50} outerRadius={85} paddingAngle={2}>
                    {pieData.map((_, index) => (
                      <Cell key={index} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip formatter={(value: number) => formatCurrency(value)} />
                  <Legend formatter={(value) => <span style={{ color: "#cbd5e1", fontSize: 12 }}>{value}</span>} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          ) : null}
        </div>

        <div className="overflow-hidden rounded-2xl border border-gray-800 bg-gray-950/70">
          <div className="flex flex-wrap gap-2 border-b border-gray-800 p-4">
            {FILTERS.map((filter) => (
              <button
                key={filter}
                className={`rounded-full px-3 py-1 text-xs font-medium transition-colors ${
                  activeFilter === filter ? "bg-orange-600 text-white" : "bg-gray-900 text-gray-300 hover:bg-gray-800"
                }`}
                onClick={() => setActiveFilter(filter)}
              >
                {filter}
              </button>
            ))}
          </div>

          <div className="overflow-x-auto">
            {isLoading ? (
              <div className="p-8 text-center text-sm text-gray-500">Giderler yükleniyor...</div>
            ) : filteredRows.length > 0 ? (
              <table className="w-full min-w-[760px] text-sm">
                <thead className="border-b border-gray-800 bg-gray-900/70 text-left text-xs uppercase tracking-wide text-gray-400">
                  <tr>
                    <th className="px-4 py-3">Gider</th>
                    <th className="px-4 py-3">Kategori</th>
                    <th className="px-4 py-3">Aylık Tutar</th>
                    <th className="px-4 py-3">Ödeme Günü</th>
                    <th className="px-4 py-3">Durum</th>
                    <th className="px-4 py-3 text-right">İşlem</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredRows.map((row: any) => (
                    <tr key={row.id} className="border-b border-gray-900/80 last:border-b-0 hover:bg-gray-900/50">
                      <td className="px-4 py-3 font-medium text-white">{row.data.gider_adi || "-"}</td>
                      <td className="px-4 py-3 text-gray-300">{row.data.kategori || "-"}</td>
                      <td className="px-4 py-3 text-white">{formatCurrency(row.data.aylik_tutar)}</td>
                      <td className="px-4 py-3 text-gray-300">{row.data.odeme_gunu || "-"}</td>
                      <td className="px-4 py-3 text-gray-300">{row.data.durum || "Aktif"}</td>
                      <td className="px-4 py-3 text-right">
                        <button
                          className="text-xs text-gray-500 transition-colors hover:text-red-300"
                          onClick={() => {
                            if (confirm("Bu gider kaydını silmek istediğinize emin misiniz?")) {
                              deleteRowMutation.mutate(row.id);
                            }
                          }}
                        >
                          Sil
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <div className="p-8 text-center text-sm text-gray-500">Filtreye uygun gider bulunamadı.</div>
            )}
          </div>
        </div>
      </div>

      {showModal && table ? (
        <CompanyRowModal
          table={table}
          title="Yeni Sabit Gider"
          onClose={() => setShowModal(false)}
          onSave={(payload) => addRowMutation.mutate(payload)}
        />
      ) : null}
    </div>
  );
}
