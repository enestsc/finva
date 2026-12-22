"use client";

import * as Dialog from "@radix-ui/react-dialog";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { X } from "lucide-react";
import { useState } from "react";

import { tablesApi, type RowData } from "@/lib/api";
import { money, priceDate, shortDate } from "@/lib/utils";

/** Fiyatlar elle girilir; hepsini tek pencerede guncellemek icin. */
export function PriceUpdateModal({ tableId, rows, onClose }: { tableId: string; rows: RowData[]; onClose: () => void }) {
  const queryClient = useQueryClient();
  const [prices, setPrices] = useState<Record<string, string>>(() =>
    Object.fromEntries(rows.map((row) => [row.id, String(row.data.guncel_fiyat ?? "")])),
  );

  const [checked, setChecked] = useState(false);

  const save = useMutation({
    mutationFn: async () => {
      const today = new Date().toLocaleDateString("sv-SE");
      for (const row of rows) {
        if (prices[row.id].trim() === "") continue;
        const price = Number(prices[row.id]);
        // Degismeyen fiyat ancak kullanici dogruladiginda yeni tarih alir.
        if (price === Number(row.data.guncel_fiyat) && !checked) continue;
        const amount = Number(row.data.miktar) || 0;
        const cost = amount * (Number(row.data.alis_fiyati) || 0);
        await tablesApi.updateRow(tableId, row.id, {
          guncel_fiyat: price,
          fiyat_tarihi: today,
          toplam_maliyet: cost,
          guncel_deger: amount * price,
          kar_zarar: amount * price - cost,
        });
      }
    },
    onSuccess: onClose,
    onSettled: () =>
      Promise.all(["rows", "finance", "dashboard"].map((key) => queryClient.invalidateQueries({ queryKey: [key] }))),
  });

  return (
    <Dialog.Root onOpenChange={(open) => !open && onClose()} open>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm" />
        <Dialog.Content
          aria-describedby={undefined}
          className="fixed left-1/2 top-1/2 z-50 max-h-[92vh] w-[calc(100%-2rem)] max-w-lg -translate-x-1/2 -translate-y-1/2 overflow-y-auto rounded-2xl border border-gray-700 bg-gray-900 p-6 shadow-2xl"
          onInteractOutside={(e) => e.preventDefault()}
        >
          <div className="mb-4 flex items-center justify-between">
            <Dialog.Title className="text-lg font-semibold text-white">Fiyatları güncelle</Dialog.Title>
            <button aria-label="Kapat" className="text-gray-400 hover:text-white" onClick={onClose} type="button">
              <X className="h-5 w-5" />
            </button>
          </div>
          <form
            className="space-y-3"
            onSubmit={(e) => {
              e.preventDefault();
              save.mutate();
            }}
          >
            {rows.map((row) => (
              <label className="flex items-center justify-between gap-3 text-sm" key={row.id}>
                <span className="min-w-0">
                  <span className="block truncate font-medium text-white">{row.data.varlik_adi}</span>
                  <span className="block text-xs text-gray-400">
                    {money(row.data.guncel_fiyat)} · {shortDate(priceDate(row))}
                  </span>
                </span>
                <input
                  className="w-36 rounded-lg border border-gray-600 bg-gray-800 px-3 py-2 text-right text-white focus:border-blue-500 focus:outline-none"
                  min="0"
                  name={row.id}
                  onChange={(e) => setPrices({ ...prices, [row.id]: e.target.value })}
                  step="any"
                  type="number"
                  value={prices[row.id]}
                />
              </label>
            ))}
            <label className="flex items-start gap-2 text-sm text-gray-300">
              <input checked={checked} className="mt-1" name="checked" onChange={(e) => setChecked(e.target.checked)} type="checkbox" />
              Değiştirmediğim fiyatları da bugün kontrol ettim
            </label>
            {save.isError && <p className="text-sm text-red-400">{(save.error as Error).message}</p>}
            <div className="flex justify-end gap-3 pt-2">
              <button className="px-4 py-2 text-sm text-gray-400 hover:text-white" onClick={onClose} type="button">
                İptal
              </button>
              <button className="btn-primary text-sm" disabled={save.isPending} type="submit">
                {save.isPending ? "Kaydediliyor..." : "Hepsini kaydet"}
              </button>
            </div>
          </form>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
