"use client";

import { useState, useRef, useEffect } from "react";
import { cn } from "@/lib/utils";
import { Send, Bot, Sparkles, X, Loader2 } from "lucide-react";
import { useSocketStore } from "@/lib/socket";

interface ChatPanelProps {
  className?: string;
}

interface Message {
  id: string;
  role: "user" | "assistant" | "tool";
  content: string;
  tool_name?: string;
  timestamp: Date;
}

const SUGGESTED_QUESTIONS = [
  "Toplam borcum ne kadar?",
  "En yüksek faizli kredim hangisi?",
  "Bu ay ödeme yapacak mıyım?",
  "Portföyümün getirisi nedir?",
];

export function ChatPanel({ className }: ChatPanelProps) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const { send, isConnected } = useSocketStore();

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(scrollToBottom, [messages]);

  const sendMessage = async (text: string) => {
    if (!text.trim() || isLoading) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      role: "user",
      content: text,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setIsLoading(true);

    try {
      send({ type: "query", content: text });
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now().toString(),
          role: "assistant",
          content: "Ajanla bağlantı kurulamadı. Lütfen tekrar deneyin.",
          timestamp: new Date(),
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <aside
      className={cn(
        "flex flex-col bg-surface-card border-l border-surface-border",
        className
      )}
    >
      {/* Header */}
      <div className="px-4 py-4 border-b border-surface-border">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-purple-600/20 border border-purple-500/30 flex items-center justify-center">
            <Sparkles className="w-4 h-4 text-purple-400" />
          </div>
          <div>
            <h2 className="text-sm font-semibold text-white">Finva Ajanı</h2>
            <div className="flex items-center gap-1.5">
              <div
                className={cn(
                  "w-1.5 h-1.5 rounded-full",
                  isConnected ? "bg-positive animate-pulse" : "bg-surface-muted"
                )}
              />
              <span className="text-xs text-surface-muted">
                {isConnected ? "Bağlı" : "Bağlanıyor..."}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Mesajlar */}
      <div className="flex-1 overflow-y-auto scrollbar-thin p-4 space-y-4">
        {messages.length === 0 && (
          <div className="text-center py-8">
            <Bot className="w-12 h-12 text-surface-muted mx-auto mb-3" />
            <p className="text-sm text-surface-muted mb-1">
              Finansal sorularınızı sormaya başlayın
            </p>
            <p className="text-xs text-surface-muted/60">
              Gemini 2.0 Flash destekli
            </p>

            {/* Öneri soruları */}
            <div className="mt-6 space-y-2">
              {SUGGESTED_QUESTIONS.map((q) => (
                <button
                  key={q}
                  onClick={() => sendMessage(q)}
                  className="w-full text-left px-3 py-2 rounded-lg text-xs text-surface-muted hover:text-white hover:bg-white/5 border border-surface-border hover:border-finva-600/50 transition-all"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg) => (
          <div
            key={msg.id}
            className={cn(
              "flex gap-2 animate-fade-in",
              msg.role === "user" ? "flex-row-reverse" : "flex-row"
            )}
          >
            {/* Avatar */}
            {msg.role === "assistant" && (
              <div className="w-7 h-7 rounded-full bg-purple-600/20 border border-purple-500/30 flex items-center justify-center shrink-0 mt-1">
                <Sparkles className="w-3 h-3 text-purple-400" />
              </div>
            )}

            {/* Mesaj balonu */}
            <div
              className={cn(
                "max-w-[80%] px-3 py-2 rounded-xl text-sm",
                msg.role === "user"
                  ? "bg-finva-600 text-white rounded-tr-sm"
                  : "bg-white/5 border border-surface-border text-white rounded-tl-sm"
              )}
            >
              {msg.tool_name && (
                <div className="flex items-center gap-1 text-xs text-surface-muted mb-1">
                  <span className="font-mono bg-surface-border px-1.5 py-0.5 rounded text-finva-400">
                    {msg.tool_name}
                  </span>
                </div>
              )}
              <p className="leading-relaxed whitespace-pre-wrap">{msg.content}</p>
              <p className="text-xs opacity-50 mt-1 text-right">
                {msg.timestamp.toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" })}
              </p>
            </div>
          </div>
        ))}

        {isLoading && (
          <div className="flex gap-2">
            <div className="w-7 h-7 rounded-full bg-purple-600/20 border border-purple-500/30 flex items-center justify-center shrink-0">
              <Sparkles className="w-3 h-3 text-purple-400" />
            </div>
            <div className="bg-white/5 border border-surface-border rounded-xl rounded-tl-sm px-4 py-3">
              <Loader2 className="w-4 h-4 text-finva-400 animate-spin" />
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="p-4 border-t border-surface-border">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage(input);
          }}
          className="flex gap-2"
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Finansal sorunuzu yazın..."
            className="flex-1 bg-white/5 border border-surface-border rounded-lg px-3 py-2 text-sm text-white placeholder:text-surface-muted focus:outline-none focus:border-finva-600/50 transition-colors"
            disabled={isLoading}
          />
          <button
            type="submit"
            disabled={!input.trim() || isLoading}
            className="w-9 h-9 rounded-lg bg-finva-600 hover:bg-finva-700 flex items-center justify-center transition-colors disabled:opacity-50 disabled:cursor-not-allowed shrink-0"
          >
            <Send className="w-4 h-4 text-white" />
          </button>
        </form>
      </div>
    </aside>
  );
}
