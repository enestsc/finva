import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { financeApi, tablesApi } from "@/lib/api";

export const money = (value: number | string | null | undefined) =>
  `${new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 2 }).format(Number(value) || 0)} ₺`;

export const shortDate = (iso: string | null | undefined) =>
  iso ? new Date(`${iso}T00:00:00`).toLocaleDateString("tr-TR", { day: "numeric", month: "short" }) : "—";

export const daysLeft = (days: number | null) =>
  days == null ? "" : days === 0 ? "bugün" : `${days} gün kaldı`;

/** Özet + tablo tanımları. Özet isteği eksik tabloları oluşturduğu için önce o çalışır. */
export function useFinance(month?: string) {
  const queryClient = useQueryClient();
  const summary = useQuery({
    queryKey: ["finance", month ?? "current"],
    queryFn: () => financeApi.summary(month),
  });
  const tables = useQuery({
    queryKey: ["tables", "finance"],
    queryFn: tablesApi.list,
    enabled: summary.isSuccess,
  });
  const remove = useMutation({
    mutationFn: ({ tableId, rowId }: { tableId: string; rowId: string }) => tablesApi.deleteRow(tableId, rowId),
    onSuccess: () =>
      Promise.all(["finance", "rows", "dashboard"].map((key) => queryClient.invalidateQueries({ queryKey: [key] }))),
  });
  const table = (name: string) => tables.data?.tables.find((t) => t.name === name);

  return { summary, table, remove };
}

/** Bir tablonun satırları (düzenleme için ham veri). */
export function useRows(tableId: string | undefined) {
  return useQuery({
    queryKey: ["rows", tableId, "all"],
    queryFn: () => tablesApi.getRows(tableId!, { limit: 200 }),
    enabled: Boolean(tableId),
  });
}
