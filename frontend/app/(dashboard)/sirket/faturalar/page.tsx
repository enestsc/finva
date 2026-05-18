"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Receipt, Search } from "lucide-react";
import { useMemo, useState } from "react";

import { CompanyRowModal, formatCurrency, formatShortDate, getStatusClasses } from "@/components/sirket/shared";
import { tablesApi } from "@/lib/api";

const STATUS_TABS = ["Tümü", "Bekliyor", "Kısmi Ödendi", "Gecikmiş", "Ödendi"];

export default function FaturalarPage() {
  const [activeStatus, setActiveStatus] = useState("Tümü");
  const [search, setSearch] = useState("");
  const [showModal, setShowModal] = useState(false);
  const queryClient = useQueryClient();

  const { data: tablesData } = useQuery({
    queryKey: ["tables"],
    queryFn: tablesApi.list,
  });

  const faturalarTable = tablesData?.tables?.find((table: any) => table.name === "faturalar");

  const { data: rowsData, isLoading } = useQuery({
    queryKey: ["rows", faturalarTable?.id, search],
    queryFn: () => tablesApi.getRows(faturalarTable!.id, { limit: 200, search: search || undefined }),
    enabled: Boolean(faturalarTable?.id),
  });

  const addRowMutation = useMutation({
    mutationFn: (payload: Record<string, any>) => tablesApi.addRow(faturalarTable!.id, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["rows", faturalarTable?.id] });
      queryClient.invalidateQueries({ queryKey: ["dashboard", "sirket"] });
      setShowModal(false);
    },
  });

  const deleteRowMutation = useMutation({
    mutationFn: (rowId: string) => tablesApi.deleteRow(faturalarTable!.id, rowId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["rows", faturalarTable?.id] });
      queryClient.invalidateQueries({ queryKey: ["dashboard", "sirket"] });
    },
  });

  const rows = rowsData?.rows || [];
  const filteredRows = useMemo(() => {
    const today = new Date();
    return rows
      .map((row: any) => {
        const dueDate = row.data.vade_tarihi ? new Date(row.data.vade_tarihi) : null;
        const overdueDays =
          dueDate && !Number.isNaN(dueDate.getTime())
            ? Math.max(0, Math.floor((today.getTime() - dueDate.getTime()) / 86_400_000))
            : 0;
        return { ...row, overdueDays };
      })
      .filter((row: any) => (activeStatus === "Tümü" ? true : row.data.durum === activeStatus));
  }, [activeStatus, rows]);

  const totals = filteredRows.reduce(
    (acc, row: any) => {
      const amount = parseFloat(row.data.tutar) || 0;
      if (row.data.durum === "Gecikmiş") acc.overdue += amount;
      if (row.data.durum !== "Ödendi") acc.pending += amount;
      return acc;
    },
    { pending: 0, overdue: 0 },
  );

  if (!faturalarTable && !tablesData) {
    return <div className="p-6 text-sm text-gray-400">Yükleniyor...</div>;
  }

  if (!faturalarTable) {
    return (
      <div className="p-6">
        <div className="rounded-2xl border border-dashed border-gray-700 bg-gray-950/60 p-8 text-center">
          <Receipt className="mx-auto mb-3 h-10 w-10 text-gray-600" />
          <h2 className="text-lg font-semibold text-white">Fatura tablosu bulunamadı</h2>
          <p className="mt-2 text-sm text-gray-400">Onboarding sırasında fatura modülünü açtığınızda bu alan dolacak.</p>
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
          <p className="mt-1 text-sm text-gray-400">Tahsilat sürecinizi ve gecikmeleri yönetin.</p>
        </div>
        <button
          className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-500"
          onClick={() => setShowModal(true)}
        >
          <Plus className="h-4 w-4" />
          Yeni Fatura
        </button>
      </div>

      <div className="rounded-2xl border border-gray-800 bg-gray-950/70 p-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap gap-2">
            {STATUS_TABS.map((tab) => (
              <button
                key={tab}
                className={`rounded-full px-3 py-1 text-xs font-medium transition-colors ${
                  activeStatus === tab ? "bg-blue-600 text-white" : "bg-gray-900 text-gray-300 hover:bg-gray-800"
                }`}
                onClick={() => setActiveStatus(tab)}
              >
                {tab}
              </button>
            ))}
          </div>
          <label className="relative block">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-500" />
            <input
              className="w-full rounded-lg border border-gray-700 bg-gray-900 py-2 pl-10 pr-3 text-sm text-white focus:border-blue-500 focus:outline-none lg:w-64"
              placeholder="Müşteri veya fatura ara..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
          </label>
        </div>
        <div className="mt-4 flex flex-wrap gap-4 text-sm">
          <span className="text-gray-300">Toplam bekleyen: <strong className="text-white">{formatCurrency(totals.pending)}</strong></span>
          <span className="text-gray-300">Gecikmiş: <strong className="text-red-300">{formatCurrency(totals.overdue)}</strong></span>
        </div>
      </div>

      <div className="overflow-hidden rounded-2xl border border-gray-800 bg-gray-950/70">
        <div className="overflow-x-auto">
          {isLoading ? (
            <div className="p-8 text-center text-sm text-gray-500">Faturalar yükleniyor...</div>
          ) : filteredRows.length > 0 ? (
            <table className="w-full min-w-[820px] text-sm">
              <thead className="border-b border-gray-800 bg-gray-900/70 text-left text-xs uppercase tracking-wide text-gray-400">
                <tr>
                  <th className="px-4 py-3">Fatura No</th>
                  <th className="px-4 py-3">Müşteri</th>
                  <th className="px-4 py-3">Tutar</th>
                  <th className="px-4 py-3">Vade</th>
                  <th className="px-4 py-3">Gecikme</th>
                  <th className="px-4 py-3">Durum</th>
                  <th className="px-4 py-3 text-right">İşlem</th>
                </tr>
              </thead>
              <tbody>
                {filteredRows.map((row: any) => (
                  <tr key={row.id} className="border-b border-gray-900/80 last:border-b-0 hover:bg-gray-900/50">
                    <td className="px-4 py-3 font-medium text-white">{row.data.fatura_no || "-"}</td>
                    <td className="px-4 py-3 text-gray-300">{row.data.musteri_adi || "-"}</td>
                    <td className="px-4 py-3 text-white">{formatCurrency(row.data.tutar)}</td>
                    <td className="px-4 py-3 text-gray-300">{formatShortDate(row.data.vade_tarihi)}</td>
                    <td className={`px-4 py-3 ${row.overdueDays > 0 ? "text-red-300" : "text-gray-500"}`}>
                      {row.overdueDays > 0 ? `${row.overdueDays} gün` : "-"}
                    </td>
                    <td className="px-4 py-3">
                      <span className={`rounded-full border px-2 py-1 text-xs ${getStatusClasses(row.data.durum || "Bekliyor")}`}>
                        {row.data.durum || "Bekliyor"}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button
                        className="text-xs text-gray-500 transition-colors hover:text-red-300"
                        onClick={() => {
                          if (confirm("Bu faturayı silmek istediğinize emin misiniz?")) {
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
            <div className="p-8 text-center text-sm text-gray-500">Filtreye uygun fatura bulunamadı.</div>
          )}
        </div>
      </div>

      {showModal ? (
        <CompanyRowModal
          table={faturalarTable}
          title="Yeni Fatura Oluştur"
          onClose={() => setShowModal(false)}
          onSave={(payload) => addRowMutation.mutate(payload)}
        />
      ) : null}
    </div>
  );
}
