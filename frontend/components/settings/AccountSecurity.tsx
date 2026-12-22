"use client";

import { useMutation } from "@tanstack/react-query";
import { Download, KeyRound, Trash2 } from "lucide-react";
import { useState } from "react";

import { authApi } from "@/lib/api";
import { useAuthStore } from "@/lib/store";

const panel = "overflow-hidden rounded-xl border border-gray-800 bg-gray-900/60";
const head = "flex items-center gap-2 border-b border-gray-800 px-5 py-3 text-sm font-semibold text-gray-300";
const input =
  "w-full rounded-lg border border-gray-600 bg-gray-800 px-3 py-2 text-sm text-white focus:border-blue-500 focus:outline-none";

export function AccountSecurity() {
  const { logout } = useAuthStore();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [deleting, setDeleting] = useState(false);
  const [deletePassword, setDeletePassword] = useState("");
  const [understood, setUnderstood] = useState(false);

  const change = useMutation({
    mutationFn: () => authApi.changePassword(current, next),
    onSuccess: () => {
      setCurrent("");
      setNext("");
    },
  });
  const download = useMutation({ mutationFn: authApi.exportData });
  const remove = useMutation({
    mutationFn: () => authApi.deleteAccount(deletePassword),
    onSuccess: () => {
      logout();
      window.location.assign("/");
    },
  });

  return (
    <>
      <section className={panel}>
        <h2 className={head}>
          <KeyRound className="h-4 w-4 text-gray-400" /> Şifre
        </h2>
        <form
          className="space-y-3 p-5"
          onSubmit={(e) => {
            e.preventDefault();
            change.mutate();
          }}
        >
          <label className="block text-xs text-gray-400">
            Mevcut şifre
            <input autoComplete="current-password" className={`${input} mt-1`} name="current" onChange={(e) => setCurrent(e.target.value)} required type="password" value={current} />
          </label>
          <label className="block text-xs text-gray-400">
            Yeni şifre (en az 8 karakter; büyük ve küçük harf, rakam, özel karakter)
            <input autoComplete="new-password" className={`${input} mt-1`} minLength={8} name="next" onChange={(e) => setNext(e.target.value)} required type="password" value={next} />
          </label>
          {change.isError && <p className="text-sm text-red-400">{(change.error as Error).message}</p>}
          {change.isSuccess && <p className="text-sm text-emerald-400">{change.data.message}</p>}
          <button className="btn-primary text-sm" disabled={change.isPending} type="submit">
            Şifreyi değiştir
          </button>
        </form>
      </section>

      <section className={panel}>
        <h2 className={head}>
          <Download className="h-4 w-4 text-gray-400" /> Verilerim
        </h2>
        <div className="space-y-3 p-5">
          <p className="text-sm text-gray-400">
            Hesabındaki her şeyi (tablolar, kayıtlar, bildirimler) tek bir JSON dosyası olarak indir.
          </p>
          {download.isError && <p className="text-sm text-red-400">{(download.error as Error).message}</p>}
          <button
            className="rounded-lg border border-gray-600 px-4 py-2 text-sm text-white hover:bg-gray-800 disabled:opacity-50"
            disabled={download.isPending}
            onClick={() => download.mutate()}
            type="button"
          >
            Tüm verilerimi indir
          </button>
        </div>
      </section>

      <section className="overflow-hidden rounded-xl border border-red-500/30 bg-red-500/5">
        <h2 className="flex items-center gap-2 border-b border-red-500/20 px-5 py-3 text-sm font-semibold text-red-300">
          <Trash2 className="h-4 w-4" /> Hesabı sil
        </h2>
        <div className="space-y-3 p-5">
          <p className="text-sm text-gray-400">Hesabın ve bütün verilerin kalıcı olarak silinir. Geri alınamaz.</p>
          {!deleting ? (
            <button className="rounded-lg border border-red-500/40 px-4 py-2 text-sm text-red-300 hover:bg-red-500/10" onClick={() => setDeleting(true)} type="button">
              Hesabımı silmek istiyorum
            </button>
          ) : (
            <form
              className="space-y-3"
              onSubmit={(e) => {
                e.preventDefault();
                remove.mutate();
              }}
            >
              <label className="block text-xs text-gray-400">
                Şifren
                <input autoComplete="current-password" autoFocus className={`${input} mt-1`} name="delete-password" onChange={(e) => setDeletePassword(e.target.value)} required type="password" value={deletePassword} />
              </label>
              <label className="flex items-start gap-2 text-sm text-gray-300">
                <input checked={understood} className="mt-1 accent-red-600" onChange={(e) => setUnderstood(e.target.checked)} type="checkbox" />
                Verilerimin kalıcı olarak silineceğini anlıyorum.
              </label>
              {remove.isError && <p className="text-sm text-red-400">{(remove.error as Error).message}</p>}
              <div className="flex gap-3">
                <button className="rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-500 disabled:opacity-50" disabled={!understood || remove.isPending} type="submit">
                  Kalıcı olarak sil
                </button>
                <button className="text-sm text-gray-400 hover:text-white" onClick={() => setDeleting(false)} type="button">
                  Vazgeç
                </button>
              </div>
            </form>
          )}
        </div>
      </section>
    </>
  );
}
