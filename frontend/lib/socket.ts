import { create } from "zustand";

const WS_URL = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000";

type MessageHandler = (data: Record<string, unknown>) => void;

interface SocketState {
  socket: WebSocket | null;
  isConnected: boolean;
  workspaceId: string | null;
  sessionId: string | null;
  reconnectAttempt: number;
  connect: (workspaceId: string) => void;
  disconnect: () => void;
  send: (data: Record<string, unknown>) => void;
  onMessageHandlers: MessageHandler[];
  setOnMessage: (handler: MessageHandler) => () => void;
}

/**
 * WebSocket singleton store — ChatPanel ve diğer bileşenler buraya bağlanır.
 * Bağlantı kopunca 5 saniye sonra otomatik reconnect.
 */
export const useSocketStore = create<SocketState>((set, get) => ({
  socket: null,
  isConnected: false,
  workspaceId: null,
  sessionId: null,
  reconnectAttempt: 0,
  onMessageHandlers: [],

  connect: (workspaceId: string) => {
    const { socket, sessionId, reconnectAttempt } = get();

    if (socket?.readyState === WebSocket.OPEN && get().workspaceId === workspaceId) return;
    if (socket?.readyState === WebSocket.CONNECTING) return;

    const query = sessionId ? `?session_id=${encodeURIComponent(sessionId)}` : "";
    const ws = new WebSocket(`${WS_URL}/ws/agent/${workspaceId}${query}`);

    ws.onopen = () => {
      set({ isConnected: true, reconnectAttempt: 0 });
      console.log("[WebSocket] Bağlandı:", workspaceId);
    };

    ws.onclose = () => {
      set({ isConnected: false, socket: null });
      console.log("[WebSocket] Bağlantı kesildi, yeniden bağlanıyor...");

      const nextAttempt = reconnectAttempt + 1;
      const waitMs = [3000, 5000, 10000, 30000][Math.min(nextAttempt - 1, 3)];
      set({ reconnectAttempt: nextAttempt });
      setTimeout(() => {
        const { workspaceId: wsId } = get();
        if (wsId) get().connect(wsId);
      }, waitMs);
    };

    ws.onerror = (err) => {
      console.error("[WebSocket] Hata:", err);
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === "connected" && typeof data.session_id === "string") {
          set({ sessionId: data.session_id });
        }
        get().onMessageHandlers.forEach((handler) => handler(data));
      } catch (e) {
        console.error("[WebSocket] Mesaj parse hatası:", e);
      }
    };

    set({ socket: ws, workspaceId });
  },

  disconnect: () => {
    const { socket } = get();
    socket?.close();
    set({ socket: null, isConnected: false, workspaceId: null });
  },

  send: (data: Record<string, unknown>) => {
    const { socket } = get();
    if (socket?.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify(data));
    } else {
      console.warn("[WebSocket] Bağlı değil, mesaj gönderilemedi");
    }
  },

  setOnMessage: (handler: MessageHandler) => {
    set((state) => ({ onMessageHandlers: [...state.onMessageHandlers, handler] }));
    return () =>
      set((state) => ({
        onMessageHandlers: state.onMessageHandlers.filter((item) => item !== handler),
      }));
  },
}));
