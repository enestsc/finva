"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, FilePenLine, Package, Plus, Trash2 } from "lucide-react";
import { useMemo, useState } from "react";
import { Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";

import { ApprovalModal, CompanyRowModal, formatCurrency } from "@/components/sirket/shared";
import { approvalsApi, tablesApi, type RowData } from "@/lib/api";

const COLORS = ["#3b82f6", "#8b5cf6", "#10b981", "#f59e0b", "#ef4444", "#06b6d4"];
const FILTERS = ["Tümü", "Kira", "Fatura", "Sigorta", "Yazılım", "Diğer"];

type PendingApproval = {
  approvalId: string;
  explanation: string;
  currentData: Record<string, any>;
};

export default function SabitGiderlerPage() {
  const queryClient = useQueryClient();
  const [activeFilter, setActiveFilter] = useState("Tümü");
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [editingRow, setEditingRow] = useState<RowData | null>(null);
  const [pendingApproval, setPendingApproval] = useState<PendingApproval | null>(null);

  const tablesQuery = useQuery({
    queryKey: ["tables"],
    queryFn: tablesApi.list,
    staleTime: 10 * 60 * 1000,
  });

  const table = tablesQuery.data?.tables.find((item) => item.name === "sabit_giderler");

  const rowsQuery = useQuery({
    queryKey: ["rows-by-name", "sabit_giderler"],
    queryFn: () => tablesApi.getRowsByName("sabit_giderler", { limit: 200, sort: "odeme_gunu", order: "asc" }),
    staleTime: 2 * 60 * 1000,
    retry: false,
  });

  const addMutation = useMutation({
    mutationFn: (payload: Record<string, any>) => tablesApi.addRow(table!.id, payload),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["rows-by-name", "sabit_giderler"] }),
        queryClient.invalidateQueries({ queryKey: ["dashboard", "sirket"] }),
      ]);
      setShowCreateModal(false);
    },
  });

  const editMutation = useMutation({
    mutationFn: (payload: { rowId: string; data: Record<string, any> }) =>
      tablesApi.updateRow(table!.id, payload.rowId, payload.data),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["rows-by-name", "sabit_giderler"] }),
        queryClient.invalidateQueries({ queryKey: ["dashboard", "sirket"] }),
      ]);
      setEditingRow(null);
    },
  });

  const requestApprovalMutation = useMutation({
    mutationFn: (row: RowData) =>
      approvalsApi.create({
        action: "DELETE",
        table_id: table!.id,
        row_id: row.id,
        change_data: {},
        explanation: `${row.data.gider_adi || "Seçilen gider"} kaydı silinecek.`,
      }),
    onSuccess: (result) => {
      setPendingApproval({
        approvalId: result.approval_id,
        explanation: result.explanation,
        currentData: result.row_preview,
      });
    },
  });

  const respondApprovalMutation = useMutation({
    mutationFn: (payload: { approvalId: string; approved: boolean }) =>
      approvalsApi.respond(payload.approvalId, payload.approved),
    onSuccess: async (_, variables) => {
      if (variables.approved) {
        await Promise.all([
          queryClient.invalidateQueries({ queryKey: ["rows-by-name", "sabit_giderler"] }),
          queryClient.invalidateQueries({ queryKey: ["dashboard", "sirket"] }),
        ]);
      }
      setPendingApproval(null);
    },
  });

  const rows = rowsQuery.data?.rows || [];
  const filteredRows = rows.filter((row) => (activeFilter === "Tümü" ? true : row.data.kategori === activeFilter));
  const total = filteredRows.reduce((sum, row) => sum + (parseFloat(row.data.aylik_tutar) || 0), 0);

  const pieData = useMemo(() => {
    const categoryMap = new Map<string, number>();
    rows.forEach((row) => {
      const category = row.data.kategori || "Diğer";
      categoryMap.set(category, (categoryMap.get(category) || 0) + (parseFloat(row.data.aylik_tutar) || 0));
    });
    return Array.from(categoryMap.entries()).map(([name, value]) => ({ name, value }));
  }, [rows]);

  const upcomingPayments = useMemo(() => {
    const today = new Date().getDate();
    return rows
      .filter((row) => {
        const payDay = Number(row.data.odeme_gunu || 0);
        return payDay >= today && payDay <= today + 7;
      })
      .slice(0, 5);
  }, [rows]);

  if (tablesQuery.isLoading) {
    return <div className="p-6 text-sm text-gray-400">Sabit gider modülü yükleniyor...</div>;
  }

  if (!table) {
    return <div className="p-6 text-sm text-gray-400">Bu workspace için sabit gider tablosu bulunamadı.</div>;
  }

  return (
    <div className="space-y-5 p-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-white">
            <Package className="h-6 w-6 text-orange-300" />
            Sabit Giderler
          </h1>
          <p className="mt-1 text-sm text-gray-400">Tekrarlayan işletme giderlerini kategori bazında takip et. Maaş ve SGK primleri personel maliyetine dahildir; burada ayrıca girme.</p>
        </div>
        <button
          className="inline-flex items-center gap-2 rounded-lg bg-finva-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-finva-700"
          onClick={() => setShowCreateModal(true)}
          type="button"
        >
          <Plus className="h-4 w-4" />
          Gider Ekle
        </button>
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-[1.2fr_1.8fr]">
        <div className="space-y-4">
          <div className="rounded-xl border border-gray-800 bg-gray-900/60 p-5">
            <p className="text-sm text-gray-400">Filtrelenen Aylık Toplam</p>
            <p className="mt-2 text-3xl font-bold text-white">{formatCurrency(total)}</p>

            {pieData.length > 0 ? (
              <div className="mt-4">
                <ResponsiveContainer height={240} width="100%">
                  <PieChart>
                    <Pie stroke="none" data={pieData} dataKey="value" innerRadius={50} nameKey="name" outerRadius={85} paddingAngle={2}>
                      {pieData.map((_, index) => (
                        <Cell fill={COLORS[index % COLORS.length]} key={index} />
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

                    <Legend formatter={(value) => <span style={{ color: "#cbd5e1", fontSize: 12 }}>{value}</span>} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            ) : null}
          </div>

          <div className="rounded-2xl border border-red-500/20 bg-red-500/10 p-4">
            <div className="mb-3 flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-red-300" />
              <h2 className="text-sm font-semibold text-white">Bu hafta ödenecekler</h2>
            </div>
            {upcomingPayments.length > 0 ? (
              <div className="max-h-[280px] overflow-y-auto scrollbar-thin space-y-2">
                {upcomingPayments.map((row) => (
                  <div className="rounded-xl border border-red-500/20 bg-black/10 p-3" key={row.id}>
                    <p className="font-medium text-white">{row.data.gider_adi}</p>
                    <p className="mt-1 text-xs text-red-200/80">Gün {row.data.odeme_gunu} · {formatCurrency(row.data.aylik_tutar)}</p>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-sm text-gray-300">Önümüzdeki 7 gün için kritik ödeme görünmüyor.</div>
            )}
          </div>
        </div>

        <div className="overflow-hidden rounded-xl border border-gray-800 bg-gray-900/60">
          <div className="flex flex-wrap gap-2 border-b border-gray-800 p-4">
            {FILTERS.map((filter) => (
              <button
                key={filter}
                className={`rounded-full px-3 py-1 text-xs font-medium transition-colors ${
                  activeFilter === filter ? "bg-finva-600 text-white" : "bg-gray-900 text-gray-300 hover:bg-gray-800"
                }`}
                onClick={() => setActiveFilter(filter)}
                type="button"
              >
                {filter}
              </button>
            ))}
          </div>

          <div className="overflow-x-auto max-h-[480px] overflow-y-auto scrollbar-thin">
            {rowsQuery.isLoading ? (
              <div className="p-8 text-center text-sm text-gray-400">Giderler yükleniyor...</div>
            ) : filteredRows.length > 0 ? (
              <table className="w-full min-w-[820px] text-sm">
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
                  {filteredRows.map((row) => (
                    <tr key={row.id} className="border-b border-gray-900/80 last:border-b-0 hover:bg-gray-900/50">
                      <td className="px-4 py-3 font-medium text-white">{row.data.gider_adi || "-"}</td>
                      <td className="px-4 py-3 text-gray-300">{row.data.kategori || "-"}</td>
                      <td className="px-4 py-3 text-white">{formatCurrency(row.data.aylik_tutar)}</td>
                      <td className="px-4 py-3 text-gray-300">{row.data.odeme_gunu || "-"}</td>
                      <td className="px-4 py-3 text-gray-300">{row.data.durum || "Aktif"}</td>
                      <td className="px-4 py-3">
                        <div className="flex justify-end gap-2">
                          <button className="rounded-lg bg-gray-900 px-2 py-1 text-xs text-gray-300 hover:bg-gray-800" onClick={() => setEditingRow(row)} type="button">
                            <FilePenLine className="h-3.5 w-3.5" />
                          </button>
                          <button
                            className="rounded-lg bg-red-500/10 px-2 py-1 text-xs text-red-300 hover:bg-red-500/20"
                            onClick={() => requestApprovalMutation.mutate(row)}
                            type="button"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <div className="p-8 text-center text-sm text-gray-400">Filtreye uygun gider bulunamadı.</div>
            )}
          </div>
        </div>
      </div>

      {showCreateModal ? (
        <CompanyRowModal
          table={table}
          title="Yeni sabit gider"
          onClose={() => setShowCreateModal(false)}
          onSave={(payload) => addMutation.mutate(payload)}
        />
      ) : null}

      {editingRow ? (
        <CompanyRowModal
          table={table}
          title="Sabit gideri düzenle"
          initialData={editingRow.data}
          onClose={() => setEditingRow(null)}
          onSave={(payload) => editMutation.mutate({ rowId: editingRow.id, data: payload })}
          submitLabel="Güncelle"
        />
      ) : null}

      {pendingApproval ? (
        <ApprovalModal
          currentData={pendingApproval.currentData}
          explanation={pendingApproval.explanation}
          isProcessing={respondApprovalMutation.isPending}
          title="Sabit gider kaydını sil"
          onApprove={() =>
            respondApprovalMutation.mutate({ approvalId: pendingApproval.approvalId, approved: true })
          }
          onReject={() =>
            respondApprovalMutation.mutate({ approvalId: pendingApproval.approvalId, approved: false })
          }
        />
      ) : null}
    </div>
  );
}
