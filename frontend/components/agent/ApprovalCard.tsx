"use client";

import { motion } from "framer-motion";
import { useState } from "react";
import { Check, Loader2, X } from "lucide-react";

import { approvalsApi } from "@/lib/api";

interface ApprovalData {
  approval_id: string;
  explanation: string;
  table_display_name: string;
  change_data: Record<string, unknown>;
  row_preview: Record<string, unknown>;
}

interface ApprovalCardProps {
  approval: ApprovalData;
  onResolved: (message: string) => void;
}

export function ApprovalCard({ approval, onResolved }: ApprovalCardProps) {
  const [status, setStatus] = useState<"idle" | "approved" | "rejected">("idle");
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleRespond = async (approved: boolean) => {
    try {
      setIsSubmitting(true);
      const result = await approvalsApi.respond(approval.approval_id, approved);
      setStatus(approved ? "approved" : "rejected");
      onResolved(result.message);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Onay islemi sirasinda hata olustu.";
      onResolved(message);
    } finally {
      setIsSubmitting(false);
    }
  };

  const previewItems = Object.entries(approval.row_preview).slice(0, 3);

  return (
    <motion.div
      animate={{ opacity: 1, x: 0 }}
      className="mt-3 rounded-2xl border border-amber-500/30 bg-amber-500/10 p-3 shadow-lg shadow-amber-500/5"
      initial={{ opacity: 0, x: 18 }}
      transition={{ duration: 0.22 }}
    >
      <p className="text-xs font-semibold uppercase tracking-[0.18em] text-amber-300">Onay Gerekiyor</p>
      <p className="mt-2 text-sm text-white">{approval.explanation}</p>
      <p className="mt-2 text-xs text-surface-muted">Tablo: {approval.table_display_name}</p>
      {previewItems.length ? (
        <div className="mt-3 space-y-1 rounded-xl border border-surface-border bg-black/10 p-2 text-xs text-surface-muted">
          {previewItems.map(([key, value]) => (
            <div key={key} className="flex items-center justify-between gap-3">
              <span className="font-medium text-white/80">{key}</span>
              <span className="truncate">{String(value)}</span>
            </div>
          ))}
        </div>
      ) : null}

      <div className="mt-3 flex gap-2">
        <button
          className="inline-flex items-center gap-2 rounded-lg bg-positive px-3 py-2 text-xs font-medium text-white transition-colors hover:bg-positive/90 disabled:cursor-not-allowed disabled:opacity-60"
          disabled={isSubmitting || status !== "idle"}
          onClick={() => handleRespond(true)}
          type="button"
        >
          {isSubmitting && status === "idle" ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Check className="h-3.5 w-3.5" />}
          Onayla
        </button>
        <button
          className="inline-flex items-center gap-2 rounded-lg border border-surface-border px-3 py-2 text-xs font-medium text-white transition-colors hover:bg-white/5 disabled:cursor-not-allowed disabled:opacity-60"
          disabled={isSubmitting || status !== "idle"}
          onClick={() => handleRespond(false)}
          type="button"
        >
          <X className="h-3.5 w-3.5" />
          Reddet
        </button>
      </div>

      {status !== "idle" ? (
        <p className="mt-2 text-xs text-surface-muted">
          Durum: {status === "approved" ? "Onaylandi" : "Reddedildi"}
        </p>
      ) : null}
    </motion.div>
  );
}
