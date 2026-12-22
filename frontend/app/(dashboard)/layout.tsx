"use client";

import * as Dialog from "@radix-ui/react-dialog";
import { Menu, PanelRightClose, Sparkles, X } from "lucide-react";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

import { ChatPanel } from "@/components/layout/ChatPanel";
import { Sidebar } from "@/components/layout/Sidebar";
import { cn } from "@/lib/utils";

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [chatOpen, setChatOpen] = useState(false);
  const pathname = usePathname();

  useEffect(() => {
    setSidebarOpen(false);
    setChatOpen(false);
  }, [pathname]);

  useEffect(() => {
    const close = (event: KeyboardEvent) => event.key === "Escape" && setChatOpen(false);
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, []);

  return (
    <div className="flex min-h-screen bg-surface">
      <div className="hidden lg:sticky lg:top-0 lg:flex lg:h-screen lg:w-[280px] lg:shrink-0">
        <Sidebar className="w-full" />
      </div>

      <div className="flex min-h-screen min-w-0 flex-1 flex-col">
        <div className="sticky top-0 z-30 flex items-center justify-between border-b border-surface-border bg-surface/95 px-4 py-3 backdrop-blur lg:hidden">
          <Dialog.Root onOpenChange={setSidebarOpen} open={sidebarOpen}>
            <Dialog.Trigger asChild>
              <button
                aria-label="Menüyü aç"
                className="inline-flex h-11 w-11 items-center justify-center rounded-2xl border border-surface-border bg-white/5 text-white transition-colors hover:bg-white/10"
                type="button"
              >
                <Menu className="h-5 w-5" />
              </button>
            </Dialog.Trigger>
            <Dialog.Portal>
              <Dialog.Overlay className="fixed inset-0 z-40 bg-slate-950/70 backdrop-blur-sm" />
              <Dialog.Content className="fixed inset-y-0 left-0 z-50 w-[86vw] max-w-[320px] outline-none">
                <Sidebar className="h-full w-full" />
                <Dialog.Close asChild>
                  <button
                    aria-label="Menüyü kapat"
                    className="absolute right-3 top-3 inline-flex h-10 w-10 items-center justify-center rounded-2xl border border-white/10 bg-slate-900/70 text-white"
                    type="button"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </Dialog.Close>
              </Dialog.Content>
            </Dialog.Portal>
          </Dialog.Root>

          <div className="flex items-center gap-2">
            <div className="flex h-9 w-9 items-center justify-center rounded-2xl bg-finva-600">
              <Sparkles className="h-4 w-4 text-white" />
            </div>
            <div>
              <p className="text-sm font-semibold text-white">Finva</p>
              <p className="text-xs text-surface-muted">Finans asistanın</p>
            </div>
          </div>

          <button
            className="inline-flex h-11 items-center gap-2 rounded-2xl border border-finva-600/30 bg-finva-600/15 px-4 text-sm font-medium text-finva-300 transition-colors hover:bg-finva-600/25"
            onClick={() => setChatOpen(true)}
            type="button"
          >
            <PanelRightClose className="h-4 w-4" />
            Ajan
          </button>
        </div>

        <main className="min-w-0 flex-1 overflow-auto pb-24 scrollbar-thin 2xl:pb-0">{children}</main>
      </div>

      {!chatOpen && (
        <button
          className="fixed bottom-5 right-5 z-30 hidden items-center gap-2 rounded-full bg-finva-600 px-5 py-3 text-sm font-medium text-white shadow-lg hover:bg-finva-700 lg:flex 2xl:hidden"
          onClick={() => setChatOpen(true)}
          type="button"
        >
          <Sparkles className="h-4 w-4" /> Ajan
        </button>
      )}

      {chatOpen && <div aria-hidden className="fixed inset-0 z-40 bg-slate-950/70 backdrop-blur-sm 2xl:hidden" onClick={() => setChatOpen(false)} />}

      {/* Tek ChatPanel: iki kopya ayni WebSocket'i birbirinin elinden kapatir. */}
      <div
        className={cn(
          "fixed inset-y-0 right-0 z-50 w-[92vw] max-w-[420px]",
          "2xl:sticky 2xl:top-0 2xl:z-auto 2xl:flex 2xl:h-screen 2xl:w-[380px] 2xl:max-w-none 2xl:shrink-0",
          chatOpen ? "block" : "hidden",
        )}
      >
        <ChatPanel className="h-full w-full" />
        <button
          aria-label="Ajan panelini kapat"
          className="absolute right-3 top-3 inline-flex h-10 w-10 items-center justify-center rounded-2xl border border-white/10 bg-slate-900/70 text-white 2xl:hidden"
          onClick={() => setChatOpen(false)}
          type="button"
        >
          <X className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
}
