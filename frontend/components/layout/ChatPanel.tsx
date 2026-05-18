"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Bot, Loader2, Send, Sparkles, Wrench } from "lucide-react";

import { cn } from "@/lib/utils";
import { useAuthStore, useNotificationStore } from "@/lib/store";
import { useSocketStore } from "@/lib/socket";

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
}

const SUGGESTED_QUESTIONS = [
  "Toplam borcum ne kadar?",
  "Portfoyumun getirisi nedir?",
  "Gecikmis faturalarim hangileri?",
  "30 gunluk nakit akisim nasil?",
];

function mapHistoryMessage(item: Record<string, unknown>): Message {
  return {
    id: String(item.id || crypto.randomUUID()),
    role: (item.role as Message["role"]) || "assistant",
    content: String(item.content || ""),
    tool_name: typeof item.tool_name === "string" ? item.tool_name : undefined,
    sources: Array.isArray(item.sources) ? (item.sources as string[]) : undefined,
    timestamp: String(item.timestamp || new Date().toISOString()),
  };
}

export function ChatPanel({ className }: ChatPanelProps) {
  const { workspace } = useAuthStore();
  const { addNotification } = useNotificationStore();
  const { connect, disconnect, send, isConnected, setOnMessage } = useSocketStore();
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
        return;
      }

      if (type === "error") {
        setTypingTool(null);
        setIsSending(false);
        setMessages((current) => [
          ...current,
          {
            id: crypto.randomUUID(),
            role: "assistant",
            content: String(payload.message || "Ajan tarafinda bir hata olustu."),
            timestamp: new Date().toISOString(),
          },
        ]);
      }
    });

    return unsubscribe;
  }, [addNotification, setOnMessage]);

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
    return isConnected ? "Bagli" : "Baglaniyor...";
  }, [canConnect, isConnected]);

  return (
    <aside className={cn("flex flex-col border-l border-surface-border bg-surface-card", className)}>
      <div className="border-b border-surface-border px-4 py-4">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-purple-500/30 bg-purple-600/20">
            <Sparkles className="h-4 w-4 text-purple-400" />
          </div>
          <div>
            <h2 className="text-sm font-semibold text-white">Finva Ajani</h2>
            <div className="flex items-center gap-1.5">
              <div className={cn("h-1.5 w-1.5 rounded-full", isConnected ? "bg-positive animate-pulse" : "bg-surface-muted")} />
              <span className="text-xs text-surface-muted">{connectionLabel}</span>
            </div>
          </div>
        </div>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto p-4 scrollbar-thin">
        {messages.length === 0 ? (
          <div className="py-8 text-center">
            <Bot className="mx-auto mb-3 h-12 w-12 text-surface-muted" />
            <p className="mb-1 text-sm text-surface-muted">Finans sorularinizi dogal Turkce ile sorabilirsiniz.</p>
            <p className="text-xs text-surface-muted/60">Phase 3 ilk dilim: websocket ajan akisi aktif</p>

            <div className="mt-6 space-y-2">
              {SUGGESTED_QUESTIONS.map((question) => (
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
              {message.sources?.length ? (
                <p className="mt-2 text-xs text-surface-muted">Kaynak: {message.sources.join(", ")}</p>
              ) : null}
            </div>
          </div>
        ))}

        {typingTool ? (
          <div className="flex gap-2">
            <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-purple-500/30 bg-purple-600/20">
              <Sparkles className="h-3 w-3 text-purple-400" />
            </div>
            <div className="rounded-xl rounded-tl-sm border border-surface-border bg-white/5 px-4 py-3">
              <div className="flex items-center gap-2 text-sm text-surface-muted">
                <Loader2 className="h-4 w-4 animate-spin text-finva-400" />
                <span>{typingTool} calisiyor...</span>
              </div>
            </div>
          </div>
        ) : null}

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
            placeholder={isConnected ? "Finansal sorunuzu yazin..." : "Ajan baglantisi bekleniyor..."}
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
