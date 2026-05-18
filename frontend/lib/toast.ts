import { useMemo } from "react";
import { create } from "zustand";

export type ToastVariant = "default" | "success" | "error";

export interface AppToast {
  id: string;
  title: string;
  description?: string;
  variant?: ToastVariant;
  duration?: number;
}

interface ToastState {
  toasts: AppToast[];
  pushToast: (toast: Omit<AppToast, "id">) => void;
  dismissToast: (id: string) => void;
}

export const useToastStore = create<ToastState>((set) => ({
  toasts: [],
  pushToast: (toast) =>
    set((state) => ({
      toasts: [...state.toasts, { id: crypto.randomUUID(), duration: 4000, variant: "default", ...toast }],
    })),
  dismissToast: (id) =>
    set((state) => ({
      toasts: state.toasts.filter((toast) => toast.id !== id),
    })),
}));

export function useToast() {
  const pushToast = useToastStore((state) => state.pushToast);

  return useMemo(
    () => ({
      show: (toast: Omit<AppToast, "id">) => pushToast(toast),
      success: (title: string, description?: string) =>
        pushToast({ title, description, variant: "success" }),
      error: (title: string, description?: string) =>
        pushToast({ title, description, variant: "error" }),
    }),
    [pushToast],
  );
}
