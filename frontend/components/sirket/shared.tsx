"use client";

import * as Dialog from "@radix-ui/react-dialog";
import { motion } from "framer-motion";
import { useEffect, useMemo, useState } from "react";
import { CheckCircle2, Clock3, X } from "lucide-react";

import type { TableColumn, WorkspaceTable } from "@/lib/api";
import { money } from "@/lib/utils";

export const formatCurrency = money;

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
  if (risk === "kritik" || risk === "yuksek") return "bg-red-500/15 text-red-300 border-red-500/30";
  if (risk === "orta") return "bg-orange-500/15 text-orange-300 border-orange-500/30";
  return "bg-emerald-500/15 text-emerald-300 border-emerald-500/30";
}

export function getStatusClasses(status: string) {
  if (status === "Ödendi") return "bg-green-500/15 text-green-300 border-green-500/30";
  if (status === "Gecikmiş") return "bg-red-500/15 text-red-300 border-red-500/30";
  if (status === "Kısmi Ödendi") return "bg-orange-500/15 text-orange-300 border-orange-500/30";
  return "bg-blue-500/15 text-blue-300 border-blue-500/30";
}

export function getOverdueClasses(days: number) {
  if (days >= 15) return "text-red-300";
  if (days >= 8) return "text-orange-300";
  if (days >= 1) return "text-amber-300";
  return "text-emerald-300";
}

function getInitialValue(column: TableColumn, value: any) {
  if (value !== undefined) return value;
  if (column.data_type === "boolean") return false;
  return "";
}

function normalizeInputValue(column: TableColumn, value: string) {
  if (["integer", "decimal", "percentage", "currency"].includes(column.data_type)) {
    return value === "" ? "" : Number(value);
  }
  return value;
}

export function CompanyRowModal({
  table,
  title,
  onClose,
  onSave,
  initialData,
  submitLabel = "Kaydet",
}: {
  table: WorkspaceTable;
  title: string;
  onClose: () => void;
  onSave: (data: Record<string, any>) => void;
  initialData?: Record<string, any>;
  submitLabel?: string;
}) {
  const [formData, setFormData] = useState<Record<string, any>>({});

  useEffect(() => {
    const nextState = Object.fromEntries(
      table.columns
        .filter((column) => !column.is_hidden)
        .map((column) => [column.name, getInitialValue(column, initialData?.[column.name])]),
    );
    setFormData(nextState);
  }, [initialData, table.columns]);

  const visibleColumns = useMemo(
    () => table.columns.filter((column) => !column.is_hidden),
    [table.columns],
  );

  return (
    <Dialog.Root onOpenChange={(open) => !open && onClose()} open>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm" />
        <Dialog.Content
          aria-describedby={undefined}
          className="fixed left-1/2 top-1/2 z-50 max-h-[92vh] w-[calc(100%-2rem)] max-w-2xl -translate-x-1/2 -translate-y-1/2 overflow-y-auto rounded-2xl border border-gray-700 bg-gray-950 p-6 shadow-2xl"
          onInteractOutside={(e) => e.preventDefault()}
        >
        <div className="mb-5 flex items-center justify-between">
          <Dialog.Title className="text-lg font-semibold text-white">{title}</Dialog.Title>
          <button aria-label="Kapat" className="text-gray-400 transition-colors hover:text-white" onClick={onClose} type="button">
            <X className="h-5 w-5" />
          </button>
        </div>

        <form
          className="grid gap-4 md:grid-cols-2"
          onSubmit={(event) => {
            event.preventDefault();
            onSave(formData);
          }}
        >
          {visibleColumns.map((column) => (
            <div key={column.id} className={column.data_type === "boolean" ? "md:col-span-2" : ""}>
              <label className="mb-1 block text-xs text-gray-400">
                {column.display_name}
                {column.is_required ? <span className="ml-1 text-red-400">*</span> : null}
              </label>

              {column.data_type === "select" && column.options ? (
                <select
                  className="w-full rounded-lg border border-gray-700 bg-gray-900 px-3 py-2 text-sm text-white focus:border-blue-500 focus:outline-none"
                  required={column.is_required}
                  value={formData[column.name] ?? ""}
                  onChange={(event) =>
                    setFormData((current) => ({ ...current, [column.name]: event.target.value }))
                  }
                >
                  <option value="">Seçin...</option>
                  {column.options.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              ) : column.data_type === "boolean" ? (
                <label className="flex items-center gap-3 rounded-lg border border-gray-700 bg-gray-900 px-3 py-3 text-sm text-white">
                  <input
                    checked={Boolean(formData[column.name])}
                    type="checkbox"
                    onChange={(event) =>
                      setFormData((current) => ({ ...current, [column.name]: event.target.checked }))
                    }
                  />
                  Bu alan aktif olsun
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
                      [column.name]: normalizeInputValue(column, event.target.value),
                    }))
                  }
                />
              )}
            </div>
          ))}

          <div className="md:col-span-2 flex justify-end gap-3 pt-2">
            <button className="px-4 py-2 text-sm text-gray-400 transition-colors hover:text-white" onClick={onClose} type="button">
              İptal
            </button>
            <button className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-500" type="submit">
              {submitLabel}
            </button>
          </div>
        </form>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}

export function ApprovalModal({
  title,
  explanation,
  currentData,
  nextData,
  onApprove,
  onReject,
  isProcessing = false,
}: {
  title: string;
  explanation: string;
  currentData?: Record<string, any>;
  nextData?: Record<string, any>;
  onApprove: () => void;
  onReject: () => void;
  isProcessing?: boolean;
}) {
  const previewEntries = Object.entries(nextData || {});

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 px-4 backdrop-blur-sm">
      <motion.div
        animate={{ opacity: 1, y: 0, scale: 1 }}
        className="w-full max-w-xl rounded-2xl border border-blue-500/20 bg-slate-950 p-6 shadow-2xl"
        initial={{ opacity: 0, y: 24, scale: 0.98 }}
        transition={{ duration: 0.2 }}
      >
        <div className="mb-5 flex items-start justify-between gap-4">
          <div>
            <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-blue-500/30 bg-blue-500/10 px-3 py-1 text-xs text-blue-200">
              <Clock3 className="h-3.5 w-3.5" />
              Onay gerekli
            </div>
            <h3 className="text-lg font-semibold text-white">{title}</h3>
            <p className="mt-2 text-sm text-gray-300">{explanation}</p>
          </div>
          <button className="text-gray-400 transition-colors hover:text-white" onClick={onReject} type="button">
            <X className="h-5 w-5" />
          </button>
        </div>

        {currentData ? (
          <div className="mb-4 rounded-xl border border-gray-800 bg-gray-900/70 p-4">
            <p className="mb-2 text-xs uppercase tracking-wide text-gray-400">Mevcut kayıt</p>
            <div className="grid gap-2 text-sm text-gray-300 md:grid-cols-2">
              {Object.entries(currentData).map(([key, value]) => (
                <div key={key}>
                  <span className="text-gray-400">{key}</span>
                  <div className="text-white">{String(value ?? "-")}</div>
                </div>
              ))}
            </div>
          </div>
        ) : null}

        {previewEntries.length > 0 ? (
          <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/10 p-4">
            <p className="mb-2 text-xs uppercase tracking-wide text-emerald-200">Uygulanacak değişiklik</p>
            <div className="grid gap-2 text-sm md:grid-cols-2">
              {previewEntries.map(([key, value]) => (
                <div key={key}>
                  <span className="text-emerald-200/70">{key}</span>
                  <div className="text-white">{String(value ?? "-")}</div>
                </div>
              ))}
            </div>
          </div>
        ) : null}

        <div className="mt-6 flex justify-end gap-3">
          <button
            className="rounded-lg px-4 py-2 text-sm text-gray-300 transition-colors hover:bg-gray-900"
            disabled={isProcessing}
            onClick={onReject}
            type="button"
          >
            Vazgeç
          </button>
          <button
            className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-emerald-500 disabled:cursor-not-allowed disabled:opacity-60"
            disabled={isProcessing}
            onClick={onApprove}
            type="button"
          >
            <CheckCircle2 className="h-4 w-4" />
            Onayla ve uygula
          </button>
        </div>
      </motion.div>
    </div>
  );
}
