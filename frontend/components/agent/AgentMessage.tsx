"use client";

import { Sparkles, Wrench } from "lucide-react";

import { ApprovalCard } from "@/components/agent/ApprovalCard";
import { cn } from "@/lib/utils";

interface ApprovalData {
  approval_id: string;
  explanation: string;
  table_display_name: string;
  change_data: Record<string, unknown>;
  row_preview: Record<string, unknown>;
}

interface AgentMessageData {
  id: string;
  role: "user" | "assistant" | "tool";
  content: string;
  tool_name?: string;
  sources?: string[];
  timestamp: string;
  metadata?: {
    approval?: ApprovalData;
  };
}

interface AgentMessageProps {
  message: AgentMessageData;
  onApprovalResolved: (message: string) => void;
}

export function AgentMessage({ message, onApprovalResolved }: AgentMessageProps) {
  return (
    <div key={message.id} className={cn("flex gap-2", message.role === "user" ? "flex-row-reverse" : "flex-row")}>
      {message.role !== "user" ? (
        <div className="mt-1 flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-purple-500/30 bg-purple-600/20">
          {message.role === "tool" ? <Wrench className="h-3 w-3 text-purple-400" /> : <Sparkles className="h-3 w-3 text-purple-400" />}
        </div>
      ) : null}

      <div
        className={cn(
          "max-w-[85%] rounded-xl px-3 py-2 text-sm",
          message.role === "user"
            ? "rounded-tr-sm bg-finva-600 text-white"
            : "rounded-tl-sm border border-surface-border bg-white/5 text-white",
        )}
      >
        {message.tool_name ? (
          <div className="mb-1 flex items-center gap-1 text-xs text-surface-muted">
            <span className="rounded bg-surface-border px-1.5 py-0.5 font-mono text-finva-400">{message.tool_name}</span>
          </div>
        ) : null}
        <p className="whitespace-pre-wrap leading-relaxed">{message.content}</p>
        {message.sources?.length ? <p className="mt-2 text-xs text-surface-muted">Kaynak: {message.sources.join(", ")}</p> : null}
        {message.metadata?.approval ? (
          <ApprovalCard approval={message.metadata.approval} onResolved={onApprovalResolved} />
        ) : null}
      </div>
    </div>
  );
}
