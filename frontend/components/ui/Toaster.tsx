"use client";

import * as Toast from "@radix-ui/react-toast";
import { CheckCircle2, Info, XCircle } from "lucide-react";

import { useToastStore } from "@/lib/toast";
import { cn } from "@/lib/utils";

const VARIANT_STYLES = {
  default: {
    icon: Info,
    iconClass: "text-blue-300",
    cardClass: "border-white/10 bg-slate-900/95",
  },
  success: {
    icon: CheckCircle2,
    iconClass: "text-emerald-300",
    cardClass: "border-emerald-500/30 bg-emerald-950/90",
  },
  error: {
    icon: XCircle,
    iconClass: "text-red-300",
    cardClass: "border-red-500/30 bg-red-950/90",
  },
} as const;

export function Toaster() {
  const toasts = useToastStore((state) => state.toasts);
  const dismissToast = useToastStore((state) => state.dismissToast);

  return (
    <Toast.Provider swipeDirection="right">
      {toasts.map((toast) => {
        const variant = toast.variant || "default";
        const config = VARIANT_STYLES[variant];
        const Icon = config.icon;

        return (
          <Toast.Root
            className={cn(
              "grid w-[360px] grid-cols-[auto_1fr] gap-3 rounded-2xl border px-4 py-3 shadow-2xl backdrop-blur",
              config.cardClass,
            )}
            duration={toast.duration ?? 4000}
            key={toast.id}
            onOpenChange={(open) => {
              if (!open) dismissToast(toast.id);
            }}
            open
          >
            <div className="mt-0.5">
              <Icon className={cn("h-5 w-5", config.iconClass)} />
            </div>
            <div className="space-y-1">
              <Toast.Title className="text-sm font-semibold text-white">{toast.title}</Toast.Title>
              {toast.description ? (
                <Toast.Description className="text-xs leading-5 text-slate-300">
                  {toast.description}
                </Toast.Description>
              ) : null}
            </div>
          </Toast.Root>
        );
      })}
      <Toast.Viewport className="fixed right-4 top-4 z-[100] flex max-w-[100vw] flex-col gap-3 outline-none" />
    </Toast.Provider>
  );
}
