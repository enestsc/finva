"use client";

import { useState } from "react";
import { X } from "lucide-react";

export function formatCurrency(value: number | string | null | undefined) {
  const num = parseFloat(String(value || 0));
  if (Number.isNaN(num)) return "₺0";
  return new Intl.NumberFormat("tr-TR", {
    style: "currency",
    currency: "TRY",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(num);
}

export function formatPercent(value: number | string | null | undefined) {
  const num = parseFloat(String(value || 0));
  if (Number.isNaN(num)) return "%0";
  return `%${num.toFixed(1).replace(".", ",")}`;
}

export function formatShortDate(value: string | null | undefined) {
  if (!value) return "-";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString("tr-TR", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export function formatMonthLabel(value: string) {
  if (!value) return "-";
  const date = new Date(`${value}-01`);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString("tr-TR", {
    month: "short",
    year: "2-digit",
  });
}

export function getRiskClasses(risk: string) {
  if (risk === "kritik") return "bg-red-500/15 text-red-300 border-red-500/30";
  if (risk === "yuksek") return "bg-orange-500/15 text-orange-300 border-orange-500/30";
  return "bg-amber-500/15 text-amber-200 border-amber-500/30";
}

export function getStatusClasses(status: string) {
  if (status === "Ödendi") return "bg-green-500/15 text-green-300 border-green-500/30";
  if (status === "Gecikmiş") return "bg-red-500/15 text-red-300 border-red-500/30";
  if (status === "Kısmi Ödendi") return "bg-orange-500/15 text-orange-300 border-orange-500/30";
  return "bg-blue-500/15 text-blue-300 border-blue-500/30";
}

export function CompanyRowModal({
  table,
  title,
  onClose,
  onSave,
}: {
  table: any;
  title: string;
  onClose: () => void;
  onSave: (data: Record<string, any>) => void;
}) {
  const [formData, setFormData] = useState<Record<string, any>>({});

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 px-4 backdrop-blur-sm">
      <div className="w-full max-w-xl rounded-2xl border border-gray-700 bg-gray-950 p-6 shadow-2xl">
        <div className="mb-5 flex items-center justify-between">
          <h3 className="text-lg font-semibold text-white">{title}</h3>
          <button onClick={onClose} className="text-gray-400 transition-colors hover:text-white">
            <X className="h-5 w-5" />
          </button>
        </div>

        <form
          className="space-y-3"
          onSubmit={(event) => {
            event.preventDefault();
            onSave(formData);
          }}
        >
          {table.columns
            .filter((column: any) => !column.is_hidden)
            .map((column: any) => (
              <div key={column.id}>
                <label className="mb-1 block text-xs text-gray-400">
                  {column.display_name}
                  {column.is_required ? <span className="ml-1 text-red-400">*</span> : null}
                </label>

                {column.data_type === "select" && column.options ? (
                  <select
                    className="w-full rounded-lg border border-gray-700 bg-gray-900 px-3 py-2 text-sm text-white focus:border-blue-500 focus:outline-none"
                    required={column.is_required}
                    value={formData[column.name] || ""}
                    onChange={(event) =>
                      setFormData((current) => ({ ...current, [column.name]: event.target.value }))
                    }
                  >
                    <option value="">Seçin...</option>
                    {column.options.map((option: string) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </select>
                ) : column.data_type === "boolean" ? (
                  <label className="flex items-center gap-2 rounded-lg border border-gray-700 bg-gray-900 px-3 py-2 text-sm text-white">
                    <input
                      checked={Boolean(formData[column.name])}
                      type="checkbox"
                      onChange={(event) =>
                        setFormData((current) => ({ ...current, [column.name]: event.target.checked }))
                      }
                    />
                    Evet
                  </label>
                ) : (
                  <input
                    className="w-full rounded-lg border border-gray-700 bg-gray-900 px-3 py-2 text-sm text-white focus:border-blue-500 focus:outline-none"
                    placeholder={column.display_name}
                    required={column.is_required}
                    step={["decimal", "percentage", "currency"].includes(column.data_type) ? "0.01" : undefined}
                    type={
                      column.data_type === "date"
                        ? "date"
                        : ["integer", "decimal", "percentage", "currency"].includes(column.data_type)
                          ? "number"
                          : "text"
                    }
                    value={formData[column.name] ?? ""}
                    onChange={(event) =>
                      setFormData((current) => ({
                        ...current,
                        [column.name]: ["integer", "decimal", "percentage", "currency"].includes(column.data_type)
                          ? parseFloat(event.target.value) || 0
                          : event.target.value,
                      }))
                    }
                  />
                )}
              </div>
            ))}

          <div className="flex justify-end gap-3 pt-3">
            <button
              className="px-4 py-2 text-sm text-gray-400 transition-colors hover:text-white"
              type="button"
              onClick={onClose}
            >
              İptal
            </button>
            <button
              className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-500"
              type="submit"
            >
              Kaydet
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
