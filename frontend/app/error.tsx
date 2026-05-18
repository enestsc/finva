"use client";

import { AlertTriangle, RefreshCw } from "lucide-react";

export default function Error({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-surface px-6">
      <div className="w-full max-w-xl rounded-3xl border border-red-500/20 bg-slate-950/80 p-8 text-center shadow-2xl">
        <div className="mx-auto mb-5 flex h-14 w-14 items-center justify-center rounded-2xl border border-red-500/30 bg-red-500/10">
          <AlertTriangle className="h-6 w-6 text-red-300" />
        </div>
        <h1 className="text-2xl font-semibold text-white">Bir seyler ters gitti</h1>
        <p className="mt-3 text-sm leading-6 text-slate-300">
          Bu ekran beklenmedik bir hataya dustu. Sayfayi yeniden denemek genelde sorunu cozer.
        </p>
        {error?.message ? (
          <p className="mt-4 rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-left text-xs text-slate-400">
            {error.message}
          </p>
        ) : null}
        <button
          className="mx-auto mt-6 inline-flex items-center gap-2 rounded-xl bg-finva-600 px-4 py-2.5 text-sm font-medium text-white transition-colors hover:bg-finva-700"
          onClick={() => reset()}
          type="button"
        >
          <RefreshCw className="h-4 w-4" />
          Tekrar Dene
        </button>
      </div>
    </div>
  );
}
