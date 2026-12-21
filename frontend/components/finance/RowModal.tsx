"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { X } from "lucide-react";
import { useState } from "react";

import { tablesApi, type TableColumn, type WorkspaceTable } from "@/lib/api";

const NUMERIC = ["integer", "currency", "decimal", "percentage"];
const PORTFOLIO_DERIVED = ["toplam_maliyet", "guncel_deger", "kar_zarar"];

interface RowModalProps {
  table: WorkspaceTable;
  row?: { id: string; data: Record<string, any> } | null;
  title?: string;
  defaults?: Record<string, any>;
  hidden?: string[];
  suggestions?: Record<string, string[]>;
  onClose: () => void;
}

/** Her dinamik tablo için ortak ekleme / düzenleme penceresi. */
export function RowModal({ table, row, title, defaults, hidden = [], suggestions, onClose }: RowModalProps) {
  const queryClient = useQueryClient();
  const derived = table.name === "portfoy" ? PORTFOLIO_DERIVED : [];
  const columns = table.columns
    .filter((c) => !c.is_hidden && !hidden.includes(c.name) && !derived.includes(c.name))
    .sort((a, b) => a.position - b.position);

  const [form, setForm] = useState<Record<string, string>>(() => {
    const source = { ...defaults, ...row?.data };
    return Object.fromEntries(columns.map((c) => [c.name, source[c.name] == null ? "" : String(source[c.name])]));
  });

  const save = useMutation({
    mutationFn: () => {
      const data: Record<string, any> = { ...defaults };
      for (const column of columns) {
        const value = form[column.name].trim();
        if (value === "") {
          if (row) data[column.name] = null;
        } else {
          data[column.name] = NUMERIC.includes(column.data_type) ? Number(value) : value;
        }
      }
      if (table.name === "portfoy") {
        const amount = Number(form.miktar) || 0;
        data.toplam_maliyet = amount * (Number(form.alis_fiyati) || 0);
        data.guncel_deger = amount * (Number(form.guncel_fiyat) || 0);
        data.kar_zarar = data.guncel_deger - data.toplam_maliyet;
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
    if (column.data_type === "select" && column.options) {
      return (
        <select {...common}>
          <option value="">Seçin...</option>
          {column.options.map((option) => (
            <option key={option}>{option}</option>
          ))}
        </select>
      );
    }
    const numeric = NUMERIC.includes(column.data_type);
    const isDay = column.name.endsWith("_gunu");
    return (
      <>
        <input
          {...common}
          list={suggestions?.[column.name] ? `list-${column.name}` : undefined}
          max={isDay ? 31 : undefined}
          min={isDay ? 1 : undefined}
          step={numeric ? (column.data_type === "integer" ? 1 : "any") : undefined}
          type={column.data_type === "date" ? "date" : numeric ? "number" : "text"}
        />
        {suggestions?.[column.name] && (
          <datalist id={`list-${column.name}`}>
            {suggestions[column.name].map((option) => (
              <option key={option} value={option} />
            ))}
          </datalist>
        )}
      </>
    );
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm">
      <div className="max-h-full w-full max-w-lg overflow-y-auto rounded-2xl border border-gray-700 bg-gray-900 p-6 shadow-2xl">
        <div className="mb-5 flex items-center justify-between">
          <h3 className="text-lg font-semibold text-white">{title ?? `${row ? "Düzenle" : "Yeni kayıt"} · ${table.display_name}`}</h3>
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
      </div>
    </div>
  );
}
