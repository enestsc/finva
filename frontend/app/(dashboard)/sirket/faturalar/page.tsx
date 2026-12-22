"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Eye, FilePenLine, Plus, Receipt, Search, Trash2 } from "lucide-react";
import { useMemo, useState } from "react";

import {
  ApprovalModal,
  CompanyRowModal,
  formatCurrency,
  formatShortDate,
  getOverdueClasses,
  getRiskClasses,
  getStatusClasses,
} from "@/components/sirket/shared";
import { approvalsApi, companyApi, tablesApi, type RowData } from "@/lib/api";

const STATUS_TABS = ["Tümü", "Bekliyor", "Kısmi Ödendi", "Gecikmiş", "Ödendi"];

type PendingApproval = {
  approvalId: string;
  title: string;
  explanation: string;
  currentData: Record<string, any>;
  nextData: Record<string, any>;
};

function normalizeInvoiceRow(row: RowData) {
  const dueDate = row.data.vade_tarihi ? new Date(row.data.vade_tarihi) : null;
  const today = new Date();
  const overdueDays =
    dueDate && !Number.isNaN(dueDate.getTime()) && row.data.durum !== "Ödendi"
      ? Math.max(0, Math.floor((today.getTime() - dueDate.getTime()) / 86_400_000))
      : 0;
  const derivedStatus = overdueDays > 0 && row.data.durum === "Bekliyor" ? "Gecikmiş" : row.data.durum || "Bekliyor";
  return {
    ...row,
    overdueDays,
    derivedStatus,
    amount: Number(row.data.tutar || 0),
  };
}

export default function FaturalarPage() {
  const queryClient = useQueryClient();
  const [activeStatus, setActiveStatus] = useState("Tümü");
  const [search, setSearch] = useState("");
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [editingRow, setEditingRow] = useState<RowData | null>(null);
  const [detailRow, setDetailRow] = useState<RowData | null>(null);
  const [pendingApproval, setPendingApproval] = useState<PendingApproval | null>(null);

  const tablesQuery = useQuery({
    queryKey: ["tables"],
    queryFn: tablesApi.list,
    staleTime: 10 * 60 * 1000,
  });

  const faturalarTable = tablesQuery.data?.tables.find((table) => table.name === "faturalar");

  const rowsQuery = useQuery({
    queryKey: ["rows-by-name", "faturalar", search],
    queryFn: () => tablesApi.getRowsByName("faturalar", { limit: 200, search: search || undefined, sort: "vade_tarihi", order: "asc" }),
    staleTime: 2 * 60 * 1000,
    retry: false,
  });

  const delayQuery = useQuery({
    queryKey: ["company", "gecikme-analizi"],
    queryFn: companyApi.gecikmeAnalizi,
    staleTime: 2 * 60 * 1000,
    retry: false,
  });

  const addMutation = useMutation({
    mutationFn: (payload: Record<string, any>) => tablesApi.addRow(faturalarTable!.id, payload),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["rows-by-name", "faturalar"] }),
        queryClient.invalidateQueries({ queryKey: ["dashboard", "sirket"] }),
        queryClient.invalidateQueries({ queryKey: ["company", "gecikme-analizi"] }),
      ]);
      setShowCreateModal(false);
    },
  });

  const editMutation = useMutation({
    mutationFn: (payload: { rowId: string; data: Record<string, any> }) =>
      tablesApi.updateRow(faturalarTable!.id, payload.rowId, payload.data),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["rows-by-name", "faturalar"] }),
        queryClient.invalidateQueries({ queryKey: ["dashboard", "sirket"] }),
        queryClient.invalidateQueries({ queryKey: ["company", "gecikme-analizi"] }),
      ]);
      setEditingRow(null);
    },
  });

  const requestApprovalMutation = useMutation({
    mutationFn: (payload: {
      action: "UPDATE" | "DELETE";
      row: RowData;
      changeData: Record<string, any>;
      explanation: string;
      title: string;
    }) =>
      approvalsApi.create({
        action: payload.action,
        table_id: faturalarTable!.id,
        row_id: payload.row.id,
        change_data: payload.changeData,
        explanation: payload.explanation,
      }),
    onSuccess: (result, variables) => {
      setPendingApproval({
        approvalId: result.approval_id,
        title: variables.title,
        explanation: result.explanation,
        currentData: result.row_preview,
        nextData: result.change_data,
      });
    },
  });

  const respondApprovalMutation = useMutation({
    mutationFn: (payload: { approvalId: string; approved: boolean }) =>
      approvalsApi.respond(payload.approvalId, payload.approved),
    onSuccess: async (_, variables) => {
      if (variables.approved) {
        await Promise.all([
          queryClient.invalidateQueries({ queryKey: ["rows-by-name", "faturalar"] }),
          queryClient.invalidateQueries({ queryKey: ["dashboard", "sirket"] }),
          queryClient.invalidateQueries({ queryKey: ["company", "gecikme-analizi"] }),
          queryClient.invalidateQueries({ queryKey: ["approvals"] }),
        ]);
      }
      setPendingApproval(null);
    },
  });

  const rows = useMemo(() => (rowsQuery.data?.rows || []).map(normalizeInvoiceRow), [rowsQuery.data?.rows]);

  const filteredRows = useMemo(() => {
    return rows.filter((row) => (activeStatus === "Tümü" ? true : row.derivedStatus === activeStatus));
  }, [activeStatus, rows]);

  const totals = useMemo(
    () =>
      rows.reduce(
        (acc, row) => {
          if (row.derivedStatus !== "Ödendi") acc.pending += row.amount;
          if (row.overdueDays > 0 || row.derivedStatus === "Gecikmiş") acc.overdue += row.amount;
          return acc;
        },
        { pending: 0, overdue: 0 },
      ),
    [rows],
  );

  const highRiskCustomers = delayQuery.data?.analiz.slice(0, 3) || [];

  if (tablesQuery.isLoading) {
    return <div className="p-6 text-sm text-gray-400">Fatura modülü yükleniyor...</div>;
  }

  if (!faturalarTable) {
    return (
      <div className="p-6">
        <div className="rounded-2xl border border-dashed border-gray-700 bg-gray-950/60 p-8 text-center">
          <Receipt className="mx-auto mb-3 h-10 w-10 text-gray-400" />
          <h2 className="text-lg font-semibold text-white">Fatura tablosu bulunamadı</h2>
          <p className="mt-2 text-sm text-gray-400">Onboarding sırasında bu modülü seçince burada kayıtlar görünecek.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-5 p-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-white">
            <Receipt className="h-6 w-6 text-blue-300" />
            Faturalar
          </h1>
          <p className="mt-1 text-sm text-gray-400">Tahsilat, gecikme ve müşteri riskini tek ekranda yönet.</p>
        </div>
        <button
          className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-500"
          onClick={() => setShowCreateModal(true)}
          type="button"
        >
          <Plus className="h-4 w-4" />
          Yeni Fatura
        </button>
      </div>

      <div className="grid items-start gap-4 xl:grid-cols-[1.4fr_1fr]">
        <div className="rounded-xl border border-gray-800 bg-gray-900/60 p-4">
          <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
            <div className="flex flex-wrap gap-2">
              {STATUS_TABS.map((tab) => (
                <button
                  key={tab}
                  className={`rounded-full px-3 py-1 text-xs font-medium transition-colors ${
                    activeStatus === tab ? "bg-blue-600 text-white" : "bg-gray-900 text-gray-300 hover:bg-gray-800"
                  }`}
                  onClick={() => setActiveStatus(tab)}
                  type="button"
                >
                  {tab}
                </button>
              ))}
            </div>
            <label className="relative block">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
              <input
                className="w-full rounded-lg border border-gray-700 bg-gray-900 py-2 pl-10 pr-3 text-sm text-white focus:border-blue-500 focus:outline-none lg:w-72"
                placeholder="Müşteri veya fatura ara..."
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />
            </label>
          </div>
          <div className="mt-4 flex flex-wrap gap-4 text-sm">
            <span className="text-gray-300">
              Toplam bekleyen: <strong className="text-white">{formatCurrency(totals.pending)}</strong>
            </span>
            <span className="text-gray-300">
              Gecikmiş: <strong className="text-red-300">{formatCurrency(totals.overdue)}</strong>
            </span>
          </div>
        </div>

        <div className="rounded-xl border border-gray-800 bg-gray-900/60 p-4">
          <div className="mb-3 flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-orange-300" />
            <h2 className="text-sm font-semibold text-white">Müşteri risk analizi</h2>
          </div>
          {highRiskCustomers.length > 0 ? (
            <div className="space-y-3">
              {highRiskCustomers.map((item) => (
                <div key={item.musteri} className="rounded-xl border border-gray-800 bg-gray-900/70 p-3">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="font-medium text-white">{item.musteri}</p>
                      <p className="mt-1 text-xs text-gray-400">
                        {item.gecikmis_fatura_sayisi} gecikmiş fatura · ort. {item.ortalama_gecikme_gunu} gün
                      </p>
                    </div>
                    <span className={`rounded-full border px-2 py-1 text-xs ${getRiskClasses(item.risk)}`}>
                      {{ kritik: "kritik", yuksek: "yüksek", orta: "orta", dusuk: "düşük" }[item.risk as string] ?? item.risk}
                    </span>
                  </div>
                  <p className="mt-3 text-sm text-red-300">{formatCurrency(item.gecikmis_tutar)}</p>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-sm text-gray-400">Riskli müşteri kaydı görünmüyor.</div>
          )}
        </div>
      </div>

      <div className="overflow-hidden rounded-xl border border-gray-800 bg-gray-900/60">
        <div className="overflow-x-auto max-h-[520px] overflow-y-auto scrollbar-thin">
          {rowsQuery.isLoading ? (
            <div className="p-8 text-center text-sm text-gray-400">Faturalar yükleniyor...</div>
          ) : filteredRows.length > 0 ? (
            <table className="w-full min-w-[820px] text-sm">
              <thead className="border-b border-gray-800 bg-gray-900/70 text-left text-xs uppercase tracking-wide text-gray-400">
                <tr>
                  <th className="px-3 py-3">Fatura No</th>
                  <th className="px-3 py-3">Müşteri</th>
                  <th className="px-3 py-3">Tutar</th>
                  <th className="px-3 py-3">Vade</th>
                  <th className="px-3 py-3">Gecikme</th>
                  <th className="px-3 py-3">Durum</th>
                  <th className="px-3 py-3 text-right">İşlem</th>
                </tr>
              </thead>
              <tbody>
                {filteredRows.map((row) => (
                  <tr key={row.id} className="border-b border-gray-900/80 last:border-b-0 hover:bg-gray-900/50">
                    <td className="whitespace-nowrap px-3 py-3 font-medium text-white">{row.data.fatura_no || "-"}</td>
                    <td className="px-3 py-3 text-gray-300">{row.data.musteri_adi || "-"}</td>
                    <td className="px-3 py-3 text-white">{formatCurrency(row.amount)}</td>
                    <td className="whitespace-nowrap px-3 py-3 text-gray-300">{formatShortDate(row.data.vade_tarihi)}</td>
                    <td className={`px-3 py-3 ${getOverdueClasses(row.overdueDays)}`}>
                      {row.overdueDays > 0 ? `${row.overdueDays} gün` : "0 gün"}
                    </td>
                    <td className="px-3 py-3">
                      <span className={`rounded-full border px-2 py-1 text-xs ${getStatusClasses(row.derivedStatus)}`}>
                        {row.derivedStatus}
                      </span>
                    </td>
                    <td className="px-3 py-3">
                      <div className="flex justify-end gap-1">
                        <button className="rounded-lg bg-gray-900 px-2 py-1 text-xs text-gray-300 hover:bg-gray-800" onClick={() => setDetailRow(row)} type="button">
                          <Eye className="h-3.5 w-3.5" />
                        </button>
                        <button className="rounded-lg bg-gray-900 px-2 py-1 text-xs text-gray-300 hover:bg-gray-800" onClick={() => setEditingRow(row)} type="button">
                          <FilePenLine className="h-3.5 w-3.5" />
                        </button>
                        {row.derivedStatus !== "Ödendi" ? (
                          <button
                            className="rounded-lg bg-emerald-600/20 px-2 py-1 text-xs text-emerald-300 hover:bg-emerald-600/30"
                            onClick={() =>
                              requestApprovalMutation.mutate({
                                action: "UPDATE",
                                row,
                                changeData: { durum: "Ödendi" },
                                explanation: `${row.data.musteri_adi || "Bu fatura"} kaydı "Ödendi" olarak işaretlenecek.`,
                                title: "Faturayı ödendi olarak işaretle",
                              })
                            }
                            type="button"
                          >
                            Ödendi
                          </button>
                        ) : null}
                        <button
                          className="rounded-lg bg-red-500/10 px-2 py-1 text-xs text-red-300 hover:bg-red-500/20"
                          onClick={() =>
                            requestApprovalMutation.mutate({
                              action: "DELETE",
                              row,
                              changeData: {},
                              explanation: `${row.data.fatura_no || "Seçilen kayıt"} kalıcı olarak listeden gizlenecek.`,
                              title: "Fatura kaydını sil",
                            })
                          }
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
            <div className="p-8 text-center text-sm text-gray-400">Filtreye uygun fatura bulunamadı.</div>
          )}
        </div>
      </div>

      {showCreateModal ? (
        <CompanyRowModal
          table={faturalarTable}
          title="Yeni fatura oluştur"
          onClose={() => setShowCreateModal(false)}
          onSave={(payload) => addMutation.mutate(payload)}
        />
      ) : null}

      {editingRow ? (
        <CompanyRowModal
          table={faturalarTable}
          title="Fatura kaydını düzenle"
          initialData={editingRow.data}
          onClose={() => setEditingRow(null)}
          onSave={(payload) => editMutation.mutate({ rowId: editingRow.id, data: payload })}
          submitLabel="Güncelle"
        />
      ) : null}

      {detailRow ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 px-4 backdrop-blur-sm">
          <div className="w-full max-w-2xl rounded-2xl border border-gray-700 bg-gray-950 p-6 shadow-2xl">
            <div className="mb-5 flex items-center justify-between">
              <h3 className="text-lg font-semibold text-white">Fatura detayı</h3>
              <button className="text-gray-400 hover:text-white" onClick={() => setDetailRow(null)} type="button">
                Kapat
              </button>
            </div>
            <div className="grid gap-4 md:grid-cols-2">
              {Object.entries(detailRow.data).map(([key, value]) => (
                <div key={key} className="rounded-xl border border-gray-800 bg-gray-900/70 p-4">
                  <p className="text-xs uppercase tracking-wide text-gray-400">{key}</p>
                  <p className="mt-2 text-sm text-white">{String(value ?? "-")}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      ) : null}

      {pendingApproval ? (
        <ApprovalModal
          currentData={pendingApproval.currentData}
          explanation={pendingApproval.explanation}
          isProcessing={respondApprovalMutation.isPending}
          nextData={pendingApproval.nextData}
          title={pendingApproval.title}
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
