import { create } from "zustand";

const WS_URL = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000";
const RECONNECT_INTERVAL = 5000;

type MessageHandler = (data: Record<string, unknown>) => void;

interface SocketState {
  socket: WebSocket | null;
  isConnected: boolean;
  workspaceId: string | null;
  connect: (workspaceId: string) => void;
  disconnect: () => void;
  send: (data: Record<string, unknown>) => void;
  onMessage: MessageHandler | null;
  setOnMessage: (handler: MessageHandler) => void;
}

/**
 * WebSocket singleton store — ChatPanel ve diğer bileşenler buraya bağlanır.
 * Bağlantı kopunca 5 saniye sonra otomatik reconnect.
 */
export const useSocketStore = create<SocketState>((set, get) => ({
  socket: null,
  isConnected: false,
  workspaceId: null,
  onMessage: null,

  connect: (workspaceId: string) => {
    const { socket } = get();

    // Zaten bağlıysa tekrar bağlama
    if (socket?.readyState === WebSocket.OPEN) return;

    const ws = new WebSocket(`${WS_URL}/ws/agent/${workspaceId}`);

    ws.onopen = () => {
      set({ isConnected: true });
      console.log("[WebSocket] Bağlandı:", workspaceId);
    };

    ws.onclose = () => {
      set({ isConnected: false, socket: null });
      console.log("[WebSocket] Bağlantı kesildi, yeniden bağlanıyor...");

      // Exponential backoff yerine sabit 5sn (Phase 0 için yeterli)
      setTimeout(() => {
        const { workspaceId: wsId } = get();
        if (wsId) get().connect(wsId);
      }, RECONNECT_INTERVAL);
    };

    ws.onerror = (err) => {
      console.error("[WebSocket] Hata:", err);
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        get().onMessage?.(data);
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
    set({ onMessage: handler });
  },
}));
