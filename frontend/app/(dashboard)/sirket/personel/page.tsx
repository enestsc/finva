"use client";

import { useMutation, useQueries, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertCircle, CalendarClock, FilePenLine, Plus, Trash2, Users } from "lucide-react";
import { useMemo, useState } from "react";

import { ApprovalModal, CompanyRowModal, formatCurrency, formatShortDate } from "@/components/sirket/shared";
import { EmptyState } from "@/components/ui/EmptyState";
import { approvalsApi, tablesApi, toolsApi, type RowData } from "@/lib/api";

type PendingApproval = {
  approvalId: string;
  title: string;
  explanation: string;
  currentData: Record<string, any>;
};

export default function PersonelPage() {
  const queryClient = useQueryClient();
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [editingRow, setEditingRow] = useState<RowData | null>(null);
  const [pendingApproval, setPendingApproval] = useState<PendingApproval | null>(null);

  const tablesQuery = useQuery({
    queryKey: ["tables"],
    queryFn: tablesApi.list,
    staleTime: 10 * 60 * 1000,
  });

  const personelTable = tablesQuery.data?.tables.find((table) => table.name === "personel");

  const rowsQuery = useQuery({
    queryKey: ["rows-by-name", "personel"],
    queryFn: () => tablesApi.getRowsByName("personel", { limit: 200, sort: "ise_baslama", order: "asc" }),
    staleTime: 2 * 60 * 1000,
    retry: false,
  });

  const addMutation = useMutation({
    mutationFn: (payload: Record<string, any>) => tablesApi.addRow(personelTable!.id, payload),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["rows-by-name", "personel"] }),
        queryClient.invalidateQueries({ queryKey: ["dashboard", "sirket"] }),
      ]);
      setShowCreateModal(false);
    },
  });

  const editMutation = useMutation({
    mutationFn: (payload: { rowId: string; data: Record<string, any> }) =>
      tablesApi.updateRow(personelTable!.id, payload.rowId, payload.data),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["rows-by-name", "personel"] }),
        queryClient.invalidateQueries({ queryKey: ["dashboard", "sirket"] }),
      ]);
      setEditingRow(null);
    },
  });

  const requestApprovalMutation = useMutation({
    mutationFn: (payload: { row: RowData; explanation: string }) =>
      approvalsApi.create({
        action: "DELETE",
        table_id: personelTable!.id,
        row_id: payload.row.id,
        change_data: {},
        explanation: payload.explanation,
      }),
    onSuccess: (result) => {
      setPendingApproval({
        approvalId: result.approval_id,
        title: "Personel kaydını sil",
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
          queryClient.invalidateQueries({ queryKey: ["rows-by-name", "personel"] }),
          queryClient.invalidateQueries({ queryKey: ["dashboard", "sirket"] }),
        ]);
      }
      setPendingApproval(null);
    },
  });

  const activeRows = useMemo(
    () => (rowsQuery.data?.rows || []).filter((row) => row.data.durum !== "Ayrıldı"),
    [rowsQuery.data?.rows],
  );

  const salaryQueries = useQueries({
    queries: activeRows.map((row) => ({
      queryKey: ["salary", row.id, row.data.brut_maas],
      queryFn: () => toolsApi.maasHesapla({ brut_maas: parseFloat(row.data.brut_maas) || 0 }),
      enabled: Boolean(row.data.brut_maas),
      staleTime: 10 * 60 * 1000,
    })),
  });

  const salaryMap = useMemo(
    () => Object.fromEntries(activeRows.map((row, index) => [row.id, salaryQueries[index]?.data])),
    [activeRows, salaryQueries],
  );

  const totals = activeRows.reduce(
    (acc, row) => {
      const salary = salaryMap[row.id];
      if (!salary) return acc;
      acc.net += salary.net_maas;
      acc.employer += salary.toplam_isveren_maliyeti;
      acc.tax += salary.gelir_vergisi + salary.sgk_isci + salary.sgk_isveren + salary.issizlik_isci + salary.issizlik_isveren;
      return acc;
    },
    { net: 0, employer: 0, tax: 0 },
  );

  if (tablesQuery.isLoading) {
    return <div className="p-6 text-sm text-gray-400">Personel modülü yükleniyor...</div>;
  }

  if (!personelTable) {
    return (
      <div className="p-6">
        <EmptyState
          description="Bu workspace için personel tablosu kurulmamıştı. Şirket modüllerini yeniden yapılandırarak bu alanı açabilirsiniz."
          icon={Users}
          title="Personel tablosu bulunamadı"
        />
      </div>
    );
  }

  return (
    <div className="space-y-5 p-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-white">
            <Users className="h-6 w-6 text-purple-300" />
            Personel
          </h1>
          <p className="mt-1 text-sm text-gray-400">Brüt maaştan işveren maliyetine kadar tüm personel yükünü görün. Net maaş ve kesintiler yaklaşık tahmindir; bordro yerine geçmez.</p>
        </div>
        <button
          className="inline-flex items-center gap-2 rounded-lg bg-purple-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-purple-500"
          onClick={() => setShowCreateModal(true)}
          type="button"
        >
          <Plus className="h-4 w-4" />
          Personel Ekle
        </button>
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <div className="rounded-2xl border border-amber-500/20 bg-amber-500/10 p-4">
          <div className="flex items-start gap-3">
            <CalendarClock className="mt-0.5 h-5 w-5 text-amber-300" />
            <div>
              <p className="font-medium text-white">SGK ödeme takibi</p>
              <p className="mt-1 text-sm text-amber-100/80">Her ayın 23'ünde SGK yükümlülüğünü kontrol edin.</p>
            </div>
          </div>
        </div>
        <div className="rounded-2xl border border-blue-500/20 bg-blue-500/10 p-4">
          <div className="flex items-start gap-3">
            <AlertCircle className="mt-0.5 h-5 w-5 text-blue-300" />
            <div>
              <p className="font-medium text-white">Vergi beyannamesi</p>
              <p className="mt-1 text-sm text-blue-100/80">Aylık beyan ve ödeme takvimini ayın 26'sından önce doğrulayın.</p>
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <div className="rounded-2xl border border-gray-800 bg-gray-950/70 p-5">
          <p className="text-sm text-gray-400">Toplam Net Ödeme</p>
          <p className="mt-2 text-2xl font-bold text-white">{formatCurrency(totals.net)}</p>
        </div>
        <div className="rounded-2xl border border-gray-800 bg-gray-950/70 p-5">
          <p className="text-sm text-gray-400">İşveren Maliyeti</p>
          <p className="mt-2 text-2xl font-bold text-white">{formatCurrency(totals.employer)}</p>
        </div>
        <div className="rounded-2xl border border-gray-800 bg-gray-950/70 p-5">
          <p className="text-sm text-gray-400">Kesinti ve Yükler</p>
          <p className="mt-2 text-2xl font-bold text-white">{formatCurrency(totals.tax)}</p>
        </div>
      </div>

      <div className="overflow-hidden rounded-2xl border border-gray-800 bg-gray-950/70">
        <div className="overflow-x-auto max-h-[520px] overflow-y-auto scrollbar-thin">
          {rowsQuery.isLoading ? (
            <div className="p-8 text-center text-sm text-gray-400">Personel listesi yükleniyor...</div>
          ) : activeRows.length > 0 ? (
            <table className="w-full min-w-[980px] text-sm">
              <thead className="border-b border-gray-800 bg-gray-900/70 text-left text-xs uppercase tracking-wide text-gray-400">
                <tr>
                  <th className="px-4 py-3">Ad Soyad</th>
                  <th className="px-4 py-3">Pozisyon</th>
                  <th className="px-4 py-3">Brüt</th>
                  <th className="px-4 py-3">Net</th>
                  <th className="px-4 py-3">İşveren Maliyeti</th>
                  <th className="px-4 py-3">İşe Başlama</th>
                  <th className="px-4 py-3">Durum</th>
                  <th className="px-4 py-3 text-right">İşlem</th>
                </tr>
              </thead>
              <tbody>
                {activeRows.map((row) => {
                  const salary = salaryMap[row.id];
                  return (
                    <tr key={row.id} className="border-b border-gray-900/80 last:border-b-0 hover:bg-gray-900/50">
                      <td className="px-4 py-3 font-medium text-white">{row.data.ad_soyad || "-"}</td>
                      <td className="px-4 py-3 text-gray-300">{row.data.pozisyon || "-"}</td>
                      <td className="px-4 py-3 text-white">{formatCurrency(row.data.brut_maas)}</td>
                      <td className="px-4 py-3 text-green-300">{formatCurrency(salary?.net_maas || 0)}</td>
                      <td className="px-4 py-3 text-white">{formatCurrency(salary?.toplam_isveren_maliyeti || 0)}</td>
                      <td className="px-4 py-3 text-gray-300">{formatShortDate(row.data.ise_baslama)}</td>
                      <td className="px-4 py-3">
                        <span className="rounded-full border border-purple-500/30 bg-purple-500/15 px-2 py-1 text-xs text-purple-200">
                          {row.data.durum || "Aktif"}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex justify-end gap-2">
                          <button className="rounded-lg bg-gray-900 px-2 py-1 text-xs text-gray-300 hover:bg-gray-800" onClick={() => setEditingRow(row)} type="button">
                            <FilePenLine className="h-3.5 w-3.5" />
                          </button>
                          <button
                            className="rounded-lg bg-red-500/10 px-2 py-1 text-xs text-red-300 hover:bg-red-500/20"
                            onClick={() =>
                              requestApprovalMutation.mutate({
                                row,
                                explanation: `${row.data.ad_soyad || "Seçilen personel"} kaydı silinecek.`,
                              })
                            }
                            type="button"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          ) : (
            <div className="p-4">
              <EmptyState
                actionLabel="Personel ekle"
                className="border-gray-800 bg-transparent py-8"
                description="Personel listeniz henüz boş. İlk çalışanı ekleyerek net maaş ve işveren maliyeti özetlerini görebilirsiniz."
                icon={Users}
                onAction={() => setShowCreateModal(true)}
                title="Personel kaydı bulunamadı"
              />
            </div>
          )}
        </div>
      </div>

      {showCreateModal ? (
        <CompanyRowModal
          table={personelTable}
          title="Yeni personel kaydı"
          onClose={() => setShowCreateModal(false)}
          onSave={(payload) => addMutation.mutate(payload)}
        />
      ) : null}

      {editingRow ? (
        <CompanyRowModal
          table={personelTable}
          title="Personel kaydını düzenle"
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
