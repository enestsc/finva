"use client";

import { useMutation, useQueries, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Users } from "lucide-react";

import { CompanyRowModal, formatCurrency, formatShortDate } from "@/components/sirket/shared";
import { tablesApi, toolsApi } from "@/lib/api";
import { useMemo, useState } from "react";

export default function PersonelPage() {
  const [showModal, setShowModal] = useState(false);
  const queryClient = useQueryClient();

  const { data: tablesData } = useQuery({
    queryKey: ["tables"],
    queryFn: tablesApi.list,
  });

  const personelTable = tablesData?.tables?.find((table: any) => table.name === "personel");

  const { data: rowsData, isLoading } = useQuery({
    queryKey: ["rows", personelTable?.id],
    queryFn: () => tablesApi.getRows(personelTable!.id, { limit: 200 }),
    enabled: Boolean(personelTable?.id),
  });

  const addRowMutation = useMutation({
    mutationFn: (payload: Record<string, any>) => tablesApi.addRow(personelTable!.id, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["rows", personelTable?.id] });
      queryClient.invalidateQueries({ queryKey: ["dashboard", "sirket"] });
      setShowModal(false);
    },
  });

  const deleteRowMutation = useMutation({
    mutationFn: (rowId: string) => tablesApi.deleteRow(personelTable!.id, rowId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["rows", personelTable?.id] });
      queryClient.invalidateQueries({ queryKey: ["dashboard", "sirket"] });
    },
  });

  const rows = rowsData?.rows || [];
  const activeRows = rows.filter((row: any) => row.data.durum !== "Ayrıldı");

  const salaryQueries = useQueries({
    queries: activeRows.map((row: any) => ({
      queryKey: ["salary", row.id, row.data.brut_maas],
      queryFn: () => toolsApi.maasHesapla({ brut_maas: parseFloat(row.data.brut_maas) || 0 }),
      enabled: Boolean(row.data.brut_maas),
    })),
  });

  const salaryMap = useMemo(
    () =>
      Object.fromEntries(
        activeRows.map((row: any, index: number) => [row.id, salaryQueries[index]?.data]),
      ),
    [activeRows, salaryQueries],
  );

  const totals = activeRows.reduce(
    (acc, row: any) => {
      const salary = salaryMap[row.id];
      if (!salary) return acc;
      acc.net += salary.net_maas;
      acc.employer += salary.toplam_isveren_maliyeti;
      acc.tax += salary.gelir_vergisi + salary.sgk_isci + salary.sgk_isveren + salary.issizlik_isci + salary.issizlik_isveren;
      return acc;
    },
    { net: 0, employer: 0, tax: 0 },
  );

  if (!personelTable && !tablesData) {
    return <div className="p-6 text-sm text-gray-400">Yükleniyor...</div>;
  }

  return (
    <div className="space-y-5 p-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-white">
            <Users className="h-6 w-6 text-purple-300" />
            Personel
          </h1>
          <p className="mt-1 text-sm text-gray-400">Brüt maaştan net maliyete kadar personel yükünüzü görün.</p>
        </div>
        {personelTable ? (
          <button
            className="inline-flex items-center gap-2 rounded-lg bg-purple-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-purple-500"
            onClick={() => setShowModal(true)}
          >
            <Plus className="h-4 w-4" />
            Personel Ekle
          </button>
        ) : null}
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
        <div className="overflow-x-auto">
          {isLoading ? (
            <div className="p-8 text-center text-sm text-gray-500">Personel listesi yükleniyor...</div>
          ) : activeRows.length > 0 ? (
            <table className="w-full min-w-[980px] text-sm">
              <thead className="border-b border-gray-800 bg-gray-900/70 text-left text-xs uppercase tracking-wide text-gray-400">
                <tr>
                  <th className="px-4 py-3">Ad Soyad</th>
                  <th className="px-4 py-3">Pozisyon</th>
                  <th className="px-4 py-3">Brüt</th>
                  <th className="px-4 py-3">Net</th>
                  <th className="px-4 py-3">İşveren Maliyeti</th>
                  <th className="px-4 py-3">Başlangıç</th>
                  <th className="px-4 py-3">Durum</th>
                  <th className="px-4 py-3 text-right">İşlem</th>
                </tr>
              </thead>
              <tbody>
                {activeRows.map((row: any) => {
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
                      <td className="px-4 py-3 text-right">
                        <button
                          className="text-xs text-gray-500 transition-colors hover:text-red-300"
                          onClick={() => {
                            if (confirm("Bu personel kaydını silmek istediğinize emin misiniz?")) {
                              deleteRowMutation.mutate(row.id);
                            }
                          }}
                        >
                          Sil
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          ) : (
            <div className="p-8 text-center text-sm text-gray-500">Henüz personel kaydı yok.</div>
          )}
        </div>
      </div>

      {showModal && personelTable ? (
        <CompanyRowModal
          table={personelTable}
          title="Yeni Personel Kaydı"
          onClose={() => setShowModal(false)}
          onSave={(payload) => addRowMutation.mutate(payload)}
        />
      ) : null}
    </div>
  );
}
