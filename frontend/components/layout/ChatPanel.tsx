"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Bot, Send, Sparkles } from "lucide-react";

import { AgentMessage } from "@/components/agent/AgentMessage";
import { TypingIndicator } from "@/components/agent/TypingIndicator";
import { cn } from "@/lib/utils";
import { useAuthStore, useNotificationStore } from "@/lib/store";
import { useSocketStore } from "@/lib/socket";
import { useToast } from "@/lib/toast";

interface ChatPanelProps {
  className?: string;
}

interface Message {
  id: string;
  role: "user" | "assistant" | "tool";
  content: string;
  tool_name?: string;
  sources?: string[];
  timestamp: string;
  metadata?: {
    approval?: {
      approval_id: string;
      explanation: string;
      table_display_name: string;
      change_data: Record<string, unknown>;
      row_preview: Record<string, unknown>;
    };
  };
}

const SUGGESTED_QUESTIONS = {
  bireysel: [
    "Hangi bankada ne kadar param var?",
    "Bu ay ne kadar harcadım?",
    "Yaklaşan ödemelerim ne zaman?",
    "Toplam borcum ne kadar?",
  ],
  sirket: ["Toplam borcum ne kadar?", "Gecikmiş faturalarım hangileri?", "30 günlük nakit akışım nasıl?"],
};

function mapHistoryMessage(item: Record<string, unknown>): Message {
  return {
    id: String(item.id || crypto.randomUUID()),
    role: (item.role as Message["role"]) || "assistant",
    content: String(item.content || ""),
    tool_name: typeof item.tool_name === "string" ? item.tool_name : undefined,
    sources: Array.isArray(item.sources) ? (item.sources as string[]) : undefined,
    timestamp: String(item.timestamp || new Date().toISOString()),
    metadata:
      item.metadata && typeof item.metadata === "object"
        ? (item.metadata as Message["metadata"])
        : undefined,
  };
}

export function ChatPanel({ className }: ChatPanelProps) {
  const { workspace } = useAuthStore();
  const { addNotification } = useNotificationStore();
  const { connect, disconnect, send, isConnected, setOnMessage } = useSocketStore();
  const toast = useToast();
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [typingTool, setTypingTool] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const canConnect = Boolean(workspace?.id);

  useEffect(() => {
    if (!workspace?.id) return;
    connect(workspace.id);
    return () => disconnect();
  }, [connect, disconnect, workspace?.id]);

  useEffect(() => {
    const unsubscribe = setOnMessage((payload) => {
      const type = payload.type;
      if (type === "connected") {
        const history = Array.isArray(payload.history)
          ? payload.history.map((item) => mapHistoryMessage(item as Record<string, unknown>))
          : [];
        setMessages(history);
        setTypingTool(null);
        return;
      }

      if (type === "tool_status") {
        setTypingTool(typeof payload.tool_name === "string" ? payload.tool_name : "orchestrator");
        return;
      }

      if (type === "assistant_message") {
        setTypingTool(null);
        setIsSending(false);
        setMessages((current) => [...current, mapHistoryMessage(payload)]);
        return;
      }

      if (type === "notification") {
        addNotification(payload as any);
        toast.show({
          title: String(payload.title || "Yeni bildirim"),
          description: String(payload.body || "Finva yeni bir durum paylaştı."),
        });
        return;
      }

      if (type === "error") {
        setTypingTool(null);
        setIsSending(false);
        const message = String(payload.message || "Ajan tarafında bir hata oluştu.");
        toast.error("Ajan yanıt veremedi", message);
        setMessages((current) => [
          ...current,
          {
            id: crypto.randomUUID(),
            role: "assistant",
            content: message,
            timestamp: new Date().toISOString(),
          },
        ]);
      }
    });

    return unsubscribe;
  }, [addNotification, setOnMessage, toast]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, typingTool]);

  const sendMessage = (text: string) => {
    if (!text.trim() || isSending || !isConnected) return;

    const newMessage: Message = {
      id: crypto.randomUUID(),
      role: "user",
      content: text,
      timestamp: new Date().toISOString(),
    };
    setMessages((current) => [...current, newMessage]);
    setInput("");
    setIsSending(true);
    send({ type: "query", content: text });
  };

  const connectionLabel = useMemo(() => {
    if (!canConnect) return "Workspace bekleniyor...";
    return isConnected ? "Bağlı" : "Bağlanıyor...";
  }, [canConnect, isConnected]);

  const appendAssistantMessage = (content: string) => {
    setMessages((current) => [
      ...current,
      {
        id: crypto.randomUUID(),
        role: "assistant",
        content,
        timestamp: new Date().toISOString(),
      },
    ]);
  };

  return (
    <aside className={cn("flex flex-col h-full border-l border-surface-border bg-surface-card", className)}>
      <div className="border-b border-surface-border px-4 py-4">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-purple-500/30 bg-purple-600/20">
            <Sparkles className="h-4 w-4 text-purple-400" />
          </div>
          <div>
            <h2 className="text-sm font-semibold text-white">Finva Ajanı</h2>
            <div className="flex items-center gap-1.5">
              <div className={cn("h-1.5 w-1.5 rounded-full", isConnected ? "bg-positive animate-pulse" : "bg-surface-muted")} />
              <span className="text-xs text-surface-muted">{connectionLabel}</span>
            </div>
          </div>
        </div>
      </div>

      <div className="flex-1 min-h-0 space-y-4 overflow-y-auto p-4 scrollbar-thin">
        {messages.length === 0 ? (
          <div className="py-8 text-center">
            <Bot className="mx-auto mb-3 h-12 w-12 text-surface-muted" />
            <p className="mb-1 text-sm text-surface-muted">Finans sorularınızı doğal Türkçe ile sorabilirsiniz.</p>

            <div className="mt-6 space-y-2">
              {SUGGESTED_QUESTIONS[workspace?.category === "sirket" ? "sirket" : "bireysel"].map((question) => (
                <button
                  key={question}
                  className="w-full rounded-lg border border-surface-border px-3 py-2 text-left text-xs text-surface-muted transition-all hover:border-finva-600/50 hover:bg-white/5 hover:text-white"
                  onClick={() => sendMessage(question)}
                  type="button"
                >
                  {question}
                </button>
              ))}
            </div>
          </div>
        ) : null}

        {messages.map((message) => (
          <AgentMessage key={message.id} message={message} onApprovalResolved={appendAssistantMessage} />
        ))}

        {typingTool ? <TypingIndicator toolName={typingTool} /> : null}

        <div ref={messagesEndRef} />
      </div>

      <div className="border-t border-surface-border p-4">
        <form
          className="flex gap-2"
          onSubmit={(event) => {
            event.preventDefault();
            sendMessage(input);
          }}
        >
          <textarea
            className="min-h-[44px] flex-1 resize-none rounded-lg border border-surface-border bg-white/5 px-3 py-2 text-sm text-white placeholder:text-surface-muted focus:border-finva-600/50 focus:outline-none"
            disabled={!isConnected || isSending}
            onChange={(event) => setInput(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                sendMessage(input);
              }
            }}
            placeholder={isConnected ? "Finansal sorunuzu yazın..." : "Ajan bağlantısı bekleniyor..."}
            rows={2}
            value={input}
          />
          <button
            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-finva-600 transition-colors hover:bg-finva-700 disabled:cursor-not-allowed disabled:opacity-50"
            disabled={!input.trim() || !isConnected || isSending}
            type="submit"
          >
            <Send className="h-4 w-4 text-white" />
          </button>
        </form>
      </div>
    </aside>
  );
}
