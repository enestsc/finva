"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Plus } from "lucide-react";
import { useState } from "react";

import { RowModal } from "@/components/finance/RowModal";
import { daysLeft, money, shortDate, useFinance, useRows } from "@/components/finance/shared";
import { financeApi, tablesApi, type WorkspaceTable } from "@/lib/api";

const card = "rounded-xl border border-gray-800 bg-gray-900/60";

type Row = { id: string; data: Record<string, any> };
type Editing = { table: WorkspaceTable; row: Row | null };

const PAYMENT_LABELS = { kart: "Kart ödemesi", kesim: "Hesap kesimi", kredi: "Kredi taksiti", abonelik: "Abonelik" };

export default function HesaplarPage() {
  const [editing, setEditing] = useState<Editing | null>(null);
  const queryClient = useQueryClient();
  const { summary, table, remove } = useFinance();
  const accountsTable = table("banka_hesaplari");
  const cardsTable = table("kredi_kartlari");
  const subscriptionsTable = table("abonelikler");
  const accounts = useRows(accountsTable?.id);
  const cards = useRows(cardsTable?.id);
  const subscriptions = useRows(subscriptionsTable?.id);

  const markUsed = useMutation({
    mutationFn: (rowId: string) =>
      tablesApi.updateRow(subscriptionsTable!.id, rowId, { son_kullanim: new Date().toLocaleDateString("sv-SE") }),
    onSuccess: () =>
      Promise.all(["finance", "rows"].map((key) => queryClient.invalidateQueries({ queryKey: [key] }))),
  });

  const [paying, setPaying] = useState<{ cardId: string; accountId: string; amount: string } | null>(null);
  const pay = useMutation({
    mutationFn: () => financeApi.payCard(paying!.cardId, paying!.accountId, Number(paying!.amount)),
    onSuccess: async () => {
      await Promise.all(["finance", "rows", "dashboard"].map((key) => queryClient.invalidateQueries({ queryKey: [key] })));
      setPaying(null);
    },
  });

  if (summary.isError) {
    return <p className="p-6 text-red-400">{(summary.error as Error).message}</p>;
  }
  if (!summary.data) {
    return <div className="m-6 h-64 animate-pulse rounded-xl bg-gray-800/50" />;
  }

  const { varlik, banka, kartlar, yaklasan } = summary.data;

  const section = (title: string, target: WorkspaceTable | undefined, addLabel: string, children: React.ReactNode) => (
    <section className={card}>
      <div className="flex items-center justify-between border-b border-gray-800 px-5 py-3">
        <h2 className="text-sm font-semibold text-gray-200">{title}</h2>
        {addLabel && <button
          className="flex items-center gap-1 rounded-lg bg-blue-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-blue-500 disabled:opacity-50"
          disabled={!target}
          onClick={() => target && setEditing({ table: target, row: null })}
          type="button"
        >
          <Plus className="h-3.5 w-3.5" /> {addLabel}
        </button>}
      </div>
      {children}
    </section>
  );

  const actions = (target: WorkspaceTable, row: Row) => (
    <span className="flex gap-3">
      <button className="text-xs text-gray-400 hover:text-blue-400" onClick={() => setEditing({ table: target, row })} type="button">
        Düzenle
      </button>
      <button
        className="text-xs text-gray-400 hover:text-red-400"
        onClick={() => confirm("Bu kayıt silinsin mi?") && remove.mutate({ tableId: target.id, rowId: row.id })}
        type="button"
      >
        Sil
      </button>
    </span>
  );

  const empty = (text: string) => <p className="p-5 text-sm text-gray-400">{text}</p>;

  return (
    <div className="space-y-5 p-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Hesaplar & Kartlar</h1>
        <p className="mt-1 text-sm text-gray-400">Hangi bankada ne kadar, hangi ödeme ne zaman</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 2xl:grid-cols-4">
        {[
          ["Bankalarda toplam", varlik.banka, "text-white"],
          ["Yatırımlar", varlik.yatirim, "text-white"],
          ["Toplam borç (kart + kredi)", varlik.kart_borcu + varlik.kredi_borcu, "text-red-400"],
          ["Net varlık", varlik.net, varlik.net < 0 ? "text-red-400" : "text-emerald-400"],
        ].map(([label, value, color]) => (
          <div className={`${card} p-5`} key={label as string}>
            <p className="text-xs text-gray-400">{label}</p>
            <p className={`mt-1 text-2xl font-bold ${color}`}>{money(value as number)}</p>
          </div>
        ))}
      </div>

      {section(
        "Yaklaşan ödemeler ve kesim tarihleri (45 gün)",
        undefined,
        "",
        yaklasan.length === 0 ? (
          empty("Kart kesim/son ödeme günü, kredi ödeme günü veya abonelik ekledikçe burada görünür.")
        ) : (
          <ul>
            {yaklasan.map((item, index) => (
              <li className="flex flex-wrap items-center gap-3 border-b border-gray-800/60 px-5 py-2.5 text-sm" key={index}>
                <span className="w-16 font-semibold text-white sm:w-24 sm:whitespace-nowrap">{shortDate(item.tarih)}</span>
                <span className="hidden w-28 text-xs text-gray-400 sm:inline">{PAYMENT_LABELS[item.tip]}</span>
                <span className="min-w-0 flex-1 text-gray-200 sm:truncate">
                  {item.ad}
                  <span className="block text-xs text-gray-400 sm:hidden">
                    {PAYMENT_LABELS[item.tip]} · <span className={item.kalan_gun <= 5 ? "text-red-400" : ""}>{daysLeft(item.kalan_gun)}</span>
                  </span>
                </span>
                <span className={`hidden text-xs sm:inline ${item.kalan_gun <= 5 ? "text-red-400" : "text-gray-400"}`}>{daysLeft(item.kalan_gun)}</span>
                <span className="whitespace-nowrap text-right font-semibold text-white sm:w-28">{item.tip === "kesim" ? "—" : money(item.tutar)}</span>
              </li>
            ))}
          </ul>
        ),
      )}

      {section(
        "Banka hesapları",
        accountsTable,
        "Hesap ekle",
        <>
          {banka.bankalar.length > 0 && (
            <div className="flex flex-wrap gap-3 px-5 pt-4">
              {banka.bankalar.map((item) => (
                <div className="rounded-lg border border-gray-800 bg-gray-800/40 px-4 py-2" key={item.banka}>
                  <p className="text-xs text-gray-400">{item.banka}</p>
                  <p className="text-lg font-semibold text-white">{money(item.bakiye)}</p>
                </div>
              ))}
            </div>
          )}
          {!accounts.data?.rows.length ? (
            empty("Henüz hesap yok. Her banka hesabını ve güncel bakiyesini ekle.")
          ) : (
            <ul className="pt-2">
              {accounts.data.rows.map((row) => (
                <li className="flex flex-wrap items-center gap-3 border-b border-gray-800/60 px-5 py-2.5 text-sm" key={row.id}>
                  <span className="w-32 truncate font-medium text-white">{row.data.banka}</span>
                  <span className="min-w-0 flex-1 truncate text-gray-400">
                    {[row.data.hesap_adi, row.data.hesap_turu].filter(Boolean).join(" · ")}
                  </span>
                  <span className="font-semibold text-white">{money(row.data.bakiye)}</span>
                  {actions(accountsTable!, row)}
                </li>
              ))}
            </ul>
          )}
        </>,
      )}

      {section(
        "Kredi kartları",
        cardsTable,
        "Kart ekle",
        !cards.data?.rows.length ? (
          empty("Kartlarını kesim ve son ödeme günüyle ekle; tarihler her ay kendiliğinden hesaplanır.")
        ) : (
          <div className="grid gap-4 p-5 2xl:grid-cols-2">
            {cards.data.rows.map((row) => {
              const status = kartlar.find((k) => k.id === row.id);
              return (
                <div className="rounded-lg border border-gray-800 bg-gray-800/30 p-4" key={row.id}>
                  <div className="flex items-start justify-between">
                    <div>
                      <p className="font-semibold text-white">{row.data.kart_adi}</p>
                      <p className="text-xs text-gray-400">{row.data.banka}</p>
                    </div>
                    {actions(cardsTable!, row)}
                  </div>
                  <dl className="mt-3 grid grid-cols-2 gap-2 text-sm">
                    <dt className="text-gray-400">Güncel borç</dt>
                    <dd className="text-right font-semibold text-red-400">{money(row.data.guncel_borc)}</dd>
                    <dt className="text-gray-400">Kullanılabilir limit</dt>
                    <dd className="text-right text-white">{status?.kullanilabilir == null ? "—" : money(status.kullanilabilir)}</dd>
                    <dt className="text-gray-400">Asgari ödeme</dt>
                    <dd className="text-right text-white">{money(row.data.asgari_odeme)}</dd>
                    <dt className="text-gray-400">Sonraki hesap kesimi</dt>
                    <dd className="text-right text-white">{shortDate(status?.kesim_tarihi)}</dd>
                    <dt className="text-gray-400">Son ödeme</dt>
                    <dd className="text-right text-white">
                      {status?.son_odeme ? shortDate(status.son_odeme) : "Son ödeme gününü girin"} <span className="text-xs text-gray-400">{daysLeft(status?.kalan_gun ?? null)}</span>
                    </dd>
                  </dl>
                  {paying?.cardId === row.id ? (
                    <form
                      className="mt-3 flex flex-wrap gap-2"
                      onSubmit={(e) => {
                        e.preventDefault();
                        pay.mutate();
                      }}
                    >
                      <select
                        aria-label="Hangi hesaptan"
                        className="min-w-0 flex-1 rounded-lg border border-gray-600 bg-gray-800 px-2 py-1.5 text-sm text-white"
                        onChange={(e) => setPaying({ ...paying, accountId: e.target.value })}
                        required
                        value={paying.accountId}
                      >
                        <option value="">Hangi hesaptan?</option>
                        {accounts.data?.rows.map((account) => (
                          <option key={account.id} value={account.id}>
                            {[account.data.banka, account.data.hesap_adi].filter(Boolean).join(" · ")}
                          </option>
                        ))}
                      </select>
                      <input
                        aria-label="Ödenen tutar"
                        className="w-28 rounded-lg border border-gray-600 bg-gray-800 px-2 py-1.5 text-sm text-white"
                        min="0.01"
                        onChange={(e) => setPaying({ ...paying, amount: e.target.value })}
                        required
                        step="any"
                        type="number"
                        value={paying.amount}
                      />
                      <button className="rounded-lg bg-blue-600 px-3 py-1.5 text-sm text-white disabled:opacity-50" disabled={pay.isPending} type="submit">
                        Ödendi
                      </button>
                      <button className="text-sm text-gray-400" onClick={() => setPaying(null)} type="button">
                        Vazgeç
                      </button>
                      {pay.isError && <p className="w-full text-sm text-red-400">{(pay.error as Error).message}</p>}
                    </form>
                  ) : (
                    <button
                      className="mt-3 text-xs text-emerald-400 hover:underline"
                      onClick={() => setPaying({ cardId: row.id, accountId: "", amount: String(row.data.guncel_borc ?? "") })}
                      type="button"
                    >
                      Borç ödemesi gir
                    </button>
                  )}
                </div>
              );
            })}
          </div>
        ),
      )}

      {section(
        "Abonelikler",
        subscriptionsTable,
        "Abonelik ekle",
        !subscriptions.data?.rows.length ? (
          empty("Netflix, spor salonu gibi düzenli ödemelerini ekle.")
        ) : (
          <ul>
            {subscriptions.data.rows.map((row) => (
              <li className="flex flex-wrap items-center gap-3 border-b border-gray-800/60 px-5 py-2.5 text-sm" key={row.id}>
                <span className="min-w-0 flex-1 truncate text-white">
                  {row.data.ad}
                  {row.data.durum === "İptal" && <span className="ml-2 text-xs text-gray-400">(iptal)</span>}
                </span>
                <span className="text-xs text-gray-400">son kullanım {shortDate(row.data.son_kullanim)}</span>
                <span className="font-semibold text-white">{money(row.data.aylik_tutar)}/ay</span>
                <button className="text-xs text-emerald-400 hover:underline" onClick={() => markUsed.mutate(row.id)} type="button">
                  Bugün kullandım
                </button>
                {actions(subscriptionsTable!, row)}
              </li>
            ))}
          </ul>
        ),
      )}

      {editing && <RowModal onClose={() => setEditing(null)} row={editing.row} table={editing.table} />}
    </div>
  );
}
