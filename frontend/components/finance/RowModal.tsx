"use client";

import * as Dialog from "@radix-ui/react-dialog";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { X } from "lucide-react";
import { useState } from "react";

import { tablesApi, type TableColumn, type WorkspaceTable } from "@/lib/api";

const NUMERIC = ["integer", "currency", "decimal", "percentage"];
/** Gelir/gider kaynağı: sunucunun bakiyeye işlerken eşleştirdiği adlarla birebir aynı olmalı. */
function usePaymentSources(enabled: boolean) {
  return useQuery({
    queryKey: ["rows", "payment-sources"],
    enabled,
    queryFn: async () => {
      const { tables } = await tablesApi.list();
      const rows = async (name: string) => {
        const found = tables.find((t) => t.name === name);
        return found ? (await tablesApi.getRows(found.id, { limit: 200 })).rows : [];
      };
      const [cards, accounts] = await Promise.all([rows("kredi_kartlari"), rows("banka_hesaplari")]);
      return [
        ...cards.map((r) => String(r.data.kart_adi ?? "")),
        ...accounts.map((r) => [r.data.banka, r.data.hesap_adi].filter(Boolean).join(" · ")),
        "Nakit",
      ].filter(Boolean);
    },
  });
}

const PORTFOLIO_DERIVED = ["toplam_maliyet", "guncel_deger", "kar_zarar"];

interface RowModalProps {
  table: WorkspaceTable;
  row?: { id: string; data: Record<string, any> } | null;
  title?: string;
  defaults?: Record<string, any>;
  hidden?: string[];
  onClose: () => void;
}

/** Her dinamik tablo için ortak ekleme / düzenleme penceresi. */
export function RowModal({ table, row, title, defaults, hidden = [], onClose }: RowModalProps) {
  const queryClient = useQueryClient();
  const sources = usePaymentSources(table.name === "gelir_gider");
  const derived = table.name === "portfoy" ? PORTFOLIO_DERIVED : [];
  const columns = table.columns
    .filter((c) => !c.is_hidden && !hidden.includes(c.name) && !derived.includes(c.name))
    .sort((a, b) => a.position - b.position);

  const [form, setForm] = useState<Record<string, string>>(() => {
    // Varsayilanlar yalnizca yeni kayitta: eski kaydi duzenlemek bakiyeye isletmemeli.
    const source: Record<string, any> = row ? row.data : { ...defaults };
    return Object.fromEntries(columns.map((c) => [c.name, source[c.name] == null ? "" : String(source[c.name])]));
  });

  const [initial] = useState(form);

  const save = useMutation({
    mutationFn: () => {
      const data: Record<string, any> = row ? {} : { ...defaults };
      for (const column of columns) {
        // Duzenlemede yalnizca degisen alanlar: acik kalmis pencere guncel bakiyeyi ezmesin.
        if (row && form[column.name] === initial[column.name]) continue;
        const value = form[column.name].trim();
        if (column.data_type === "boolean") {
          data[column.name] = value === "true";
        } else if (value === "") {
          if (row) data[column.name] = null;
        } else {
          data[column.name] = NUMERIC.includes(column.data_type) ? Number(value) : value;
        }
      }
      if (table.name === "portfoy" && (!row || Object.keys(data).length > 0)) {
        const amount = Number(form.miktar) || 0;
        data.toplam_maliyet = amount * (Number(form.alis_fiyati) || 0);
        data.guncel_deger = amount * (Number(form.guncel_fiyat) || 0);
        data.kar_zarar = data.guncel_deger - data.toplam_maliyet;
        if (!row || "guncel_fiyat" in data) data.fiyat_tarihi = new Date().toLocaleDateString("sv-SE");
      }
      return row ? tablesApi.updateRow(table.id, row.id, data) : tablesApi.addRow(table.id, data);
    },
    onSuccess: async () => {
      await Promise.all(
        ["rows", "tables", "dashboard", "finance"].map((key) => queryClient.invalidateQueries({ queryKey: [key] })),
      );
      onClose();
    },
  });

  const inputClass =
    "w-full rounded-lg border border-gray-600 bg-gray-800 px-3 py-2 text-sm text-white focus:border-blue-500 focus:outline-none";

  const field = (column: TableColumn) => {
    const common = {
      id: `field-${column.name}`,
      name: column.name,
      className: inputClass,
      required: column.is_required,
      value: form[column.name],
      onChange: (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
        setForm({ ...form, [column.name]: e.target.value }),
    };
    if (column.data_type === "boolean") {
      return (
        <input
          checked={form[column.name] === "true"}
          className="h-4 w-4 accent-blue-600"
          id={common.id}
          name={column.name}
          onChange={(e) => setForm({ ...form, [column.name]: String(e.target.checked) })}
          type="checkbox"
        />
      );
    }
    const options =
      table.name === "gelir_gider" && column.name === "odeme_kaynagi"
        ? Array.from(new Set([...(sources.data ?? []), form[column.name]].filter(Boolean)))
        : column.data_type === "select"
          ? column.options
          : null;
    if (options) {
      return (
        <select {...common}>
          <option value="">Seçin...</option>
          {options.map((option) => (
            <option key={option}>{option}</option>
          ))}
        </select>
      );
    }
    const numeric = NUMERIC.includes(column.data_type);
    const isDay = column.name.endsWith("_gunu");
    return (
      <input
        {...common}
        max={isDay ? 31 : undefined}
        min={isDay ? 1 : undefined}
        step={numeric ? (column.data_type === "integer" ? 1 : "any") : undefined}
        type={column.data_type === "date" ? "date" : numeric ? "number" : "text"}
      />
    );
  };

  return (
    <Dialog.Root onOpenChange={(open) => !open && onClose()} open>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm" />
        <Dialog.Content
          aria-describedby={undefined}
          // Disari tiklamak yarim formu silmesin; Esc, X ve Iptal kapatir.
          onInteractOutside={(e) => e.preventDefault()}
          onOpenAutoFocus={(e) => {
            e.preventDefault();
            (e.currentTarget as HTMLElement).querySelector<HTMLElement>("form input, form select")?.focus();
          }}
          className="fixed left-1/2 top-1/2 z-50 max-h-[92vh] w-[calc(100%-2rem)] max-w-lg -translate-x-1/2 -translate-y-1/2 overflow-y-auto rounded-2xl border border-gray-700 bg-gray-900 p-6 shadow-2xl"
        >
        <div className="mb-5 flex items-center justify-between">
          <Dialog.Title className="text-lg font-semibold text-white">{title ?? `${row ? "Düzenle" : "Yeni kayıt"} · ${table.display_name}`}</Dialog.Title>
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
          {columns.map((column) => (
            <div key={column.id}>
              <label className="mb-1 block text-xs text-gray-400" htmlFor={`field-${column.name}`}>
                {column.display_name}
                {column.is_required && <span className="ml-1 text-red-400">*</span>}
              </label>
              {field(column)}
            </div>
          ))}
          {save.isError && <p className="text-sm text-red-400">{(save.error as Error).message}</p>}
          <div className="flex justify-end gap-3 pt-2">
            <button className="px-4 py-2 text-sm text-gray-400 hover:text-white" onClick={onClose} type="button">
              İptal
            </button>
            <button
              className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-500 disabled:opacity-50"
              disabled={save.isPending}
              type="submit"
            >
              {save.isPending ? "Kaydediliyor..." : "Kaydet"}
            </button>
          </div>
        </form>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
