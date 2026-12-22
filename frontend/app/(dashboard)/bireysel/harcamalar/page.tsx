"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Plus } from "lucide-react";
import { useState } from "react";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { RowModal } from "@/components/finance/RowModal";
import { money, shortDate, useFinance } from "@/components/finance/shared";
import { financeApi, tablesApi, type RecurringItem } from "@/lib/api";
import { moneyAxis } from "@/lib/utils";

const card = "rounded-xl border border-gray-800 bg-gray-900/60 p-5";

// Yerel tarih (toISOString UTC verir ve gece yarısından sonra bir gün geri kalır)
const todayIso = () => new Date().toLocaleDateString("sv-SE");

export default function HarcamalarPage() {
  const [month, setMonth] = useState(() => todayIso().slice(0, 7));
  const [editing, setEditing] = useState<{ id: string; data: Record<string, any> } | "new" | null>(null);
  const [budgetDraft, setBudgetDraft] = useState<string | null>(null);
  const [showAll, setShowAll] = useState(false);
  const queryClient = useQueryClient();
  const { summary, table, remove } = useFinance(month);
  const movements = table("gelir_gider");
  const addRecurring = useMutation({
    mutationFn: (item: RecurringItem) => tablesApi.addRow(movements!.id, item),
    onSuccess: () =>
      Promise.all(["finance", "rows", "dashboard"].map((key) => queryClient.invalidateQueries({ queryKey: [key] }))),
  });

  const saveBudget = useMutation({
    mutationFn: (value: number) => financeApi.setBudget(value),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["finance"] });
      setBudgetDraft(null);
    },
  });

  if (summary.isError) {
    return <p className="p-6 text-red-400">{(summary.error as Error).message}</p>;
  }
  if (!summary.data) {
    return <div className="m-6 h-64 animate-pulse rounded-xl bg-gray-800/50" />;
  }

  const { harcama, son_harcamalar: expenses, abonelik_uyarisi: unused } = summary.data;
  const spentRatio = harcama.butce > 0 ? Math.min(100, (harcama.harcanan / harcama.butce) * 100) : 0;
  const maxCategory = Math.max(1, ...harcama.kategoriler.map((c) => c.tutar));

  return (
    <div className="space-y-5 p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white">Param nereye gidiyor?</h1>
          <p className="mt-1 text-sm text-gray-400">Bütçeni aşmadan ay sonunu gör</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            className="rounded-lg border border-gray-700 px-3 py-2 text-sm text-gray-300 hover:text-white"
            onClick={() => financeApi.downloadCsv().catch((error: Error) => alert(error.message))}
            type="button"
          >
            CSV indir
          </button>
          <input
            aria-label="Ay"
            className="rounded-lg border border-gray-700 bg-gray-900 px-3 py-2 text-sm text-white [color-scheme:dark]"
            onChange={(e) => e.target.value && setMonth(e.target.value)}
            type="month"
            value={month}
          />
          <button
            className="flex items-center gap-1.5 rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-500 disabled:opacity-50"
            disabled={!movements}
            onClick={() => setEditing("new")}
            type="button"
          >
            <Plus className="h-4 w-4" /> Harcama ekle
          </button>
        </div>
      </div>

      {summary.data.bekleyen_tekrarlar.length > 0 && (
        <div className="rounded-xl border border-blue-500/30 bg-blue-500/10 p-4">
          <p className="mb-2 text-sm font-semibold text-blue-200">Bu ay henüz eklemediğin düzenli kayıtlar</p>
          <ul className="space-y-2">
            {summary.data.bekleyen_tekrarlar.map((item) => (
              <li className="flex flex-wrap items-center gap-3 text-sm" key={`${item.tur}-${item.aciklama}`}>
                <span className="w-16 text-xs text-gray-400">{shortDate(item.tarih)}</span>
                <span className="min-w-0 flex-1 truncate text-white">{item.aciklama}</span>
                <span className="text-xs text-gray-400">{item.tur}</span>
                <span className="font-semibold text-white">{money(item.tutar)}</span>
                <button
                  className="rounded-lg bg-blue-600 px-3 py-1 text-xs font-medium text-white hover:bg-blue-500 disabled:opacity-50"
                  disabled={!movements || addRecurring.isPending}
                  onClick={() => addRecurring.mutate(item)}
                  type="button"
                >
                  Ekle
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-3">
        <div className={`${card} border-l-4 border-l-red-500`}>
          <p className="text-xs text-gray-400">Harcanan</p>
          <p className="mt-1 text-2xl font-bold text-white">{money(harcama.harcanan)}</p>
          {harcama.degisim_pct != null && (
            <p className={`mt-1 text-xs ${harcama.degisim_pct <= 0 ? "text-emerald-400" : "text-red-400"}`}>
              geçen aydan %{Math.abs(harcama.degisim_pct).toLocaleString("tr-TR")} {harcama.degisim_pct <= 0 ? "az" : "fazla"}
            </p>
          )}
        </div>
        <div className={card}>
          <p className="text-xs text-gray-400">Aylık bütçe</p>
          {budgetDraft === null ? (
            <>
              <p className="mt-1 text-2xl font-bold text-white">{harcama.butce > 0 ? money(harcama.butce) : "—"}</p>
              <button
                className="mt-1 text-xs text-blue-400 hover:underline"
                onClick={() => setBudgetDraft(harcama.butce > 0 ? String(harcama.butce) : "")}
                type="button"
              >
                {harcama.butce > 0 ? "sen belirledin · değiştir" : "bütçe belirle"}
              </button>
            </>
          ) : (
            <form
              className="mt-2 flex gap-2"
              onSubmit={(e) => {
                e.preventDefault();
                saveBudget.mutate(Number(budgetDraft) || 0);
              }}
            >
              <input
                aria-label="Aylık bütçe"
                autoFocus
                className="w-full rounded-lg border border-gray-600 bg-gray-800 px-3 py-1.5 text-sm text-white"
                min={0}
                onChange={(e) => setBudgetDraft(e.target.value)}
                type="number"
                value={budgetDraft}
              />
              <button className="rounded-lg bg-blue-600 px-3 text-sm text-white" type="submit">
                Kaydet
              </button>
            </form>
          )}
        </div>
        <div className={card}>
          <p className="text-xs text-gray-400">Kalan</p>
          <p className={`mt-1 text-2xl font-bold ${(harcama.kalan ?? 0) < 0 ? "text-red-400" : "text-white"}`}>
            {harcama.kalan == null ? "—" : money(harcama.kalan)}
          </p>
          <div className="mt-3 h-2 rounded-full bg-gray-800">
            <div className="h-2 rounded-full bg-red-500" style={{ width: `${spentRatio}%` }} />
          </div>
        </div>
      </div>

      <div className="grid gap-4 2xl:grid-cols-5">
        <div className={`${card} 2xl:col-span-3`}>
          <p className="mb-3 text-sm font-semibold text-gray-200">Ay içindeki gidiş</p>
          {harcama.harcanan === 0 ? (
            <p className="py-6 text-sm text-gray-400">İlk harcamanı eklediğinde ay içindeki gidiş burada çizilir.</p>
          ) : (
          <ResponsiveContainer height={200} width="100%">
            <AreaChart data={harcama.seri}>
              <CartesianGrid stroke="#374151" strokeDasharray="3 3" />
              <XAxis dataKey="gun" tick={{ fill: "#9CA3AF", fontSize: 11 }} />
              <YAxis tick={{ fill: "#9CA3AF", fontSize: 11 }} tickFormatter={moneyAxis} width={72} />
              <Tooltip
                contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155", borderRadius: 12 }}
                formatter={(v: number) => [money(v), "Toplam"]}
                labelFormatter={(day) => `${day}. gün`}
              />
              <Area dataKey="toplam" fill="#ef444433" stroke="#ef4444" strokeWidth={2} type="monotone" />
            </AreaChart>
          </ResponsiveContainer>
          )}
        </div>
        <div className={`${card} 2xl:col-span-2`}>
          <p className="mb-3 text-sm font-semibold text-gray-200">Kategoriler</p>
          {harcama.kategoriler.length === 0 && <p className="text-sm text-gray-400">Bu ay harcama yok.</p>}
          <ul className="space-y-3">
            {harcama.kategoriler.map((category) => (
              <li className="flex items-center gap-3 text-sm" key={category.ad}>
                <span className="w-24 shrink-0 truncate text-gray-300">{category.ad}</span>
                <span className="h-2 flex-1 rounded-full bg-gray-800">
                  <span className="block h-2 rounded-full bg-red-500" style={{ width: `${(category.tutar / maxCategory) * 100}%` }} />
                </span>
                <span className="w-24 shrink-0 text-right font-medium text-white">{money(category.tutar)}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {unused.adet > 0 && (
        <div className="flex items-start gap-3 rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-sm text-amber-200">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <p>
            <strong>{unused.adet} aboneliği iki aydır kullanmıyorsun</strong> ({unused.adlar.join(", ")}). İptal edersen
            ayda {money(unused.aylik_tasarruf)} cebinde kalır.
          </p>
        </div>
      )}

      <div className="rounded-xl border border-gray-800 bg-gray-900/60">
        <div className="flex items-center justify-between border-b border-gray-800 px-5 py-3">
          <p className="text-sm font-semibold text-gray-200">Son harcamalar</p>
          {expenses.length > 6 && (
            <button className="text-xs text-red-400 hover:underline" onClick={() => setShowAll(!showAll)} type="button">
              {showAll ? "Daha az" : `Tümü (${expenses.length})`}
            </button>
          )}
        </div>
        {expenses.length === 0 ? (
          <p className="p-5 text-sm text-gray-400">Henüz harcama yok. “Harcama ekle” ile başla.</p>
        ) : (
          <ul>
            {(showAll ? expenses : expenses.slice(0, 6)).map((row) => (
              <li className="flex flex-wrap items-center gap-3 border-b border-gray-800/60 px-5 py-3 text-sm" key={row.id}>
                <span className="w-16 text-xs text-gray-400">{shortDate(row.tarih)}</span>
                <span className="min-w-0 flex-1 truncate text-white">{row.aciklama}</span>
                <span className="text-xs text-gray-400">{row.odeme_kaynagi}</span>
                <span className="rounded bg-red-500/15 px-2 py-0.5 text-xs text-red-300">{row.kategori || "Diğer"}</span>
                <span className="w-24 text-right font-semibold text-white">{money(row.tutar)}</span>
                <button className="text-xs text-gray-400 hover:text-blue-400" onClick={() => setEditing({ id: row.id, data: row })} type="button">
                  Düzenle
                </button>
                <button
                  className="text-xs text-gray-400 hover:text-red-400"
                  onClick={() =>
                    movements && confirm("Bu harcama silinsin mi?") && remove.mutate({ tableId: movements.id, rowId: row.id })
                  }
                  type="button"
                >
                  Sil
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>

      {editing && movements && (
        <RowModal
          defaults={{ tur: "Gider", tarih: todayIso(), tekrar: "Tek Seferlik", bakiyeye_isle: true }}
          hidden={["tur"]}
          onClose={() => setEditing(null)}
          row={editing === "new" ? null : editing}
          table={movements}
          title={editing === "new" ? "Harcama ekle" : "Harcamayı düzenle"}
        />
      )}
    </div>
  );
}
