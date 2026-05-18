"use client";

import { AlertTriangle, RotateCcw } from "lucide-react";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <html lang="tr">
      <body className="bg-slate-950 text-white">
        <div className="flex min-h-screen items-center justify-center px-6">
          <div className="w-full max-w-xl rounded-3xl border border-red-500/20 bg-slate-900 p-8 text-center shadow-2xl">
            <div className="mx-auto mb-5 flex h-14 w-14 items-center justify-center rounded-2xl border border-red-500/30 bg-red-500/10">
              <AlertTriangle className="h-6 w-6 text-red-300" />
            </div>
            <h1 className="text-2xl font-semibold">Finva su anda bu ekrani acamadi</h1>
            <p className="mt-3 text-sm leading-6 text-slate-300">
              Uygulama beklenmedik bir hata aldi. Yeniden denemek sorunu cozerse akisa kaldiginiz yerden devam edebilirsiniz.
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
              <RotateCcw className="h-4 w-4" />
              Uygulamayi Yeniden Dene
            </button>
          </div>
        </div>
      </body>
    </html>
  );
}
