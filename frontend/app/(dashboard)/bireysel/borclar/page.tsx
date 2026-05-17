"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { tablesApi, toolsApi } from "@/lib/api";
import { useState } from "react";
import {
  Plus,
  Search,
  CreditCard,
  TrendingDown,
  Calculator,
  ChevronDown,
  AlertCircle,
  CheckCircle2,
  Clock,
  X,
} from "lucide-react";

// ─── Formatlayıcılar ──────────────────────────────────────────────────────────

function formatCurrency(value: number | string | null | undefined) {
  const num = parseFloat(String(value || 0));
  if (isNaN(num)) return "₺0";
  return new Intl.NumberFormat("tr-TR", {
    style: "currency",
    currency: "TRY",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(num);
}

function formatPct(value: number | string | null | undefined) {
  const num = parseFloat(String(value || 0));
  if (isNaN(num)) return "%0";
  return `%${num.toFixed(2).replace(".", ",")}`;
}

// ─── Durum Badge ─────────────────────────────────────────────────────────────

function StatusBadge({ status }: { status: string }) {
  const map: Record<string, { cls: string; icon: React.ElementType }> = {
    Aktif: { cls: "bg-green-500/20 text-green-400 border-green-500/30", icon: CheckCircle2 },
    Gecikmiş: { cls: "bg-red-500/20 text-red-400 border-red-500/30", icon: AlertCircle },
    Ödendi: { cls: "bg-gray-500/20 text-gray-400 border-gray-500/30", icon: CheckCircle2 },
  };
  const conf = map[status] || { cls: "bg-gray-500/20 text-gray-400", icon: Clock };
  const Icon = conf.icon;
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs border ${conf.cls}`}>
      <Icon className="w-3 h-3" />
      {status}
    </span>
  );
}

// ─── Satır Ekleme Modal ───────────────────────────────────────────────────────

function AddRowModal({
  table,
  onClose,
  onSave,
}: {
  table: any;
  onClose: () => void;
  onSave: (data: Record<string, any>) => void;
}) {
  const [formData, setFormData] = useState<Record<string, any>>({});

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSave(formData);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="w-full max-w-lg bg-gray-900 border border-gray-700 rounded-2xl p-6 shadow-2xl">
        <div className="flex items-center justify-between mb-5">
          <h3 className="text-lg font-semibold text-white flex items-center gap-2">
            <span>{table.icon}</span> Yeni {table.display_name} Ekle
          </h3>
          <button onClick={onClose} className="text-gray-400 hover:text-white">
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3">
          {table.columns.map((col: any) => (
            <div key={col.id}>
              <label className="block text-xs text-gray-400 mb-1">
                {col.display_name}
                {col.is_required && <span className="text-red-400 ml-1">*</span>}
              </label>
              {col.data_type === "select" && col.options ? (
                <select
                  className="w-full px-3 py-2 rounded-lg bg-gray-800 border border-gray-600 text-white text-sm focus:outline-none focus:border-blue-500"
                  value={formData[col.name] || ""}
                  onChange={(e) => setFormData({ ...formData, [col.name]: e.target.value })}
                  required={col.is_required}
                >
                  <option value="">Seçin...</option>
                  {col.options.map((opt: string) => (
                    <option key={opt} value={opt}>{opt}</option>
                  ))}
                </select>
              ) : col.data_type === "boolean" ? (
                <div className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    id={col.name}
                    checked={!!formData[col.name]}
                    onChange={(e) => setFormData({ ...formData, [col.name]: e.target.checked })}
                    className="rounded"
                  />
                  <label htmlFor={col.name} className="text-sm text-gray-300">Evet</label>
                </div>
              ) : (
                <input
                  type={
                    col.data_type === "date" ? "date" :
                    col.data_type === "integer" || col.data_type === "currency" ||
                    col.data_type === "decimal" || col.data_type === "percentage" ? "number" :
                    "text"
                  }
                  step={col.data_type === "decimal" || col.data_type === "percentage" ? "0.01" : undefined}
                  className="w-full px-3 py-2 rounded-lg bg-gray-800 border border-gray-600 text-white text-sm focus:outline-none focus:border-blue-500"
                  value={formData[col.name] || ""}
                  onChange={(e) => setFormData({
                    ...formData,
                    [col.name]: col.data_type === "integer" || col.data_type === "currency" ||
                      col.data_type === "decimal" || col.data_type === "percentage"
                      ? parseFloat(e.target.value) || 0
                      : e.target.value
                  })}
                  required={col.is_required}
                  placeholder={col.display_name}
                />
              )}
            </div>
          ))}

          <div className="flex justify-end gap-3 pt-3">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 text-sm text-gray-400 hover:text-white transition-colors"
            >
              İptal
            </button>
            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-medium hover:bg-blue-500 transition-colors"
            >
              Kaydet
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

// ─── Tablo Kartı ─────────────────────────────────────────────────────────────

function TableCard({ table }: { table: any }) {
  const [search, setSearch] = useState("");
  const [showModal, setShowModal] = useState(false);
  const [expanded, setExpanded] = useState(true);
  const queryClient = useQueryClient();

  const { data: rowsData, isLoading } = useQuery({
    queryKey: ["rows", table.id, search],
    queryFn: () => tablesApi.getRows(table.id, { search: search || undefined }),
    enabled: !!table.id,
  });

  const addRowMutation = useMutation({
    mutationFn: (data: Record<string, any>) => tablesApi.addRow(table.id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["rows", table.id] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      setShowModal(false);
    },
  });

  const deleteRowMutation = useMutation({
    mutationFn: (rowId: string) => tablesApi.deleteRow(table.id, rowId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["rows", table.id] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });

  const visibleCols = table.columns.filter((c: any) => !c.is_hidden).slice(0, 6);
  const rows = rowsData?.rows || [];

  return (
    <>
      <div className="rounded-xl bg-gray-900/60 border border-gray-800 overflow-hidden">
        {/* Kart Başlığı */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-gray-800">
          <button
            className="flex items-center gap-2 text-left"
            onClick={() => setExpanded(!expanded)}
          >
            <span className="text-xl">{table.icon}</span>
            <div>
              <h2 className="text-sm font-semibold text-white">{table.display_name}</h2>
              <p className="text-xs text-gray-400">{rowsData?.total || 0} kayıt</p>
            </div>
            <ChevronDown className={`w-4 h-4 text-gray-500 transition-transform ${expanded ? "rotate-180" : ""}`} />
          </button>

          <div className="flex items-center gap-2">
            <div className="relative">
              <Search className="w-3.5 h-3.5 absolute left-2.5 top-1/2 -translate-y-1/2 text-gray-500" />
              <input
                type="text"
                placeholder="Ara..."
                className="pl-8 pr-3 py-1.5 text-xs bg-gray-800 border border-gray-700 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:border-blue-500 w-32"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>
            <button
              onClick={() => setShowModal(true)}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-600 text-white text-xs font-medium hover:bg-blue-500 transition-colors"
            >
              <Plus className="w-3.5 h-3.5" />
              Ekle
            </button>
          </div>
        </div>

        {/* Tablo İçeriği */}
        {expanded && (
          <div className="overflow-x-auto">
            {isLoading ? (
              <div className="py-8 text-center text-gray-500 text-sm">Yükleniyor...</div>
            ) : rows.length === 0 ? (
              <div className="py-8 text-center">
                <p className="text-gray-500 text-sm mb-3">Henüz kayıt yok</p>
                <button
                  onClick={() => setShowModal(true)}
                  className="text-blue-400 text-sm hover:text-blue-300"
                >
                  + İlk kaydı ekle
                </button>
              </div>
            ) : (
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-gray-800">
                    {visibleCols.map((col: any) => (
                      <th key={col.id} className="px-4 py-2.5 text-left text-xs font-medium text-gray-400">
                        {col.display_name}
                      </th>
                    ))}
                    <th className="px-4 py-2.5 text-right text-xs font-medium text-gray-400">İşlem</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((row: any) => (
                    <tr key={row.id} className="border-b border-gray-800/50 hover:bg-gray-800/30 transition-colors">
                      {visibleCols.map((col: any) => {
                        const val = row.data[col.name];
                        return (
                          <td key={col.id} className="px-4 py-2.5 text-gray-300">
                            {col.data_type === "currency" ? (
                              <span className={parseFloat(val) < 0 ? "text-red-400" : ""}>
                                {formatCurrency(val)}
                              </span>
                            ) : col.data_type === "percentage" ? (
                              formatPct(val)
                            ) : col.name === "durum" ? (
                              <StatusBadge status={val || "Bilinmiyor"} />
                            ) : col.data_type === "boolean" ? (
                              val ? "✓" : "✗"
                            ) : (
                              String(val ?? "-")
                            )}
                          </td>
                        );
                      })}
                      <td className="px-4 py-2.5 text-right">
                        <button
                          onClick={() => {
                            if (confirm("Bu kaydı silmek istediğinizden emin misiniz?")) {
                              deleteRowMutation.mutate(row.id);
                            }
                          }}
                          className="text-xs text-gray-500 hover:text-red-400 transition-colors"
                        >
                          Sil
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        )}
      </div>

      {showModal && (
        <AddRowModal
          table={table}
          onClose={() => setShowModal(false)}
          onSave={(data) => addRowMutation.mutate(data)}
        />
      )}
    </>
  );
}

// ─── Ana Sayfa ────────────────────────────────────────────────────────────────

export default function BorclarPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["tables"],
    queryFn: tablesApi.list,
  });

  const borcTablolari = data?.tables?.filter((t: any) =>
    ["krediler", "kredi_kartlari"].includes(t.name)
  ) || [];

  if (isLoading) {
    return (
      <div className="p-6 space-y-4">
        {[1, 2].map((i) => (
          <div key={i} className="h-48 rounded-xl bg-gray-800/50 animate-pulse" />
        ))}
      </div>
    );
  }

  return (
    <div className="p-6 space-y-5 max-w-full">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <CreditCard className="w-6 h-6 text-blue-400" />
            Borçlarım
          </h1>
          <p className="text-sm text-gray-400 mt-1">Kredi ve kredi kartı takibi</p>
        </div>
      </div>

      {borcTablolari.length === 0 ? (
        <div className="p-8 rounded-xl bg-gray-900/40 border border-dashed border-gray-700 text-center">
          <TrendingDown className="w-10 h-10 text-gray-600 mx-auto mb-3" />
          <h3 className="text-lg font-semibold text-white mb-2">Borç tablosu bulunamadı</h3>
          <p className="text-sm text-gray-400">
            Onboarding sırasında "Borç & Kredi Takibi" modülünü seçmediyseniz,
            sol menüden tekrar yapılandırabilirsiniz.
          </p>
        </div>
      ) : (
        borcTablolari.map((table: any) => (
          <TableCard key={table.id} table={table} />
        ))
      )}
    </div>
  );
}
