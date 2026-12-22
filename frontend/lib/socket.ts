import { fetchWithSession } from "@/lib/api";
import { create } from "zustand";

const WS_URL = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000";
const RECONNECT_STEPS = [3000, 5000, 10000, 30000];

type MessageHandler = (data: Record<string, unknown>) => void;

interface SocketState {
  socket: WebSocket | null;
  isConnected: boolean;
  workspaceId: string | null;
  sessionId: string | null;
  reconnectAttempt: number;
  reconnectTimer: number | null;
  manualDisconnect: boolean;
  connect: (workspaceId: string) => Promise<void>;
  disconnect: () => void;
  send: (data: Record<string, unknown>) => void;
  onMessageHandlers: MessageHandler[];
  setOnMessage: (handler: MessageHandler) => () => void;
}

function clearReconnectTimer(timer: number | null) {
  if (timer) {
    window.clearTimeout(timer);
  }
}

async function fetchWsToken(): Promise<string | null> {
  try {
    const res = await fetchWithSession("/api/auth/ws-token");
    if (!res.ok) return null;
    const data = await res.json();
    return data.token ?? null;
  } catch {
    return null;
  }
}

export const useSocketStore = create<SocketState>((set, get) => ({
  socket: null,
  isConnected: false,
  workspaceId: null,
  sessionId: null,
  reconnectAttempt: 0,
  reconnectTimer: null,
  manualDisconnect: false,
  onMessageHandlers: [],

  connect: async (workspaceId: string) => {
    const { socket, sessionId, reconnectTimer } = get();

    if (socket?.readyState === WebSocket.OPEN && get().workspaceId === workspaceId) return;
    if (socket?.readyState === WebSocket.CONNECTING) return;

    clearReconnectTimer(reconnectTimer);
    set({ manualDisconnect: false });

    const token = await fetchWsToken();
    if (!token) {
      // Uyuyan sunucu gec yanit verebilir: vazgecme, tekrar dene.
      const attempt = get().reconnectAttempt + 1;
      const waitMs = RECONNECT_STEPS[Math.min(attempt - 1, RECONNECT_STEPS.length - 1)];
      const timer = window.setTimeout(() => {
        if (!get().manualDisconnect) get().connect(workspaceId);
      }, waitMs);
      set({ reconnectAttempt: attempt, reconnectTimer: timer });
      return;
    }

    const query = new URLSearchParams({ token });
    if (sessionId) query.set("session_id", sessionId);
    const ws = new WebSocket(`${WS_URL}/ws/agent/${workspaceId}?${query.toString()}`);

    ws.onopen = () => {
      set({
        isConnected: true,
        reconnectAttempt: 0,
        reconnectTimer: null,
        manualDisconnect: false,
      });
      console.log("[WebSocket] Baglandi:", workspaceId);
    };

    ws.onclose = () => {
      const state = get();
      set({ isConnected: false, socket: null });

      if (state.manualDisconnect) {
        return;
      }

      console.log("[WebSocket] Baglanti kesildi, yeniden baglaniyor...");
      const nextAttempt = state.reconnectAttempt + 1;
      const waitMs = RECONNECT_STEPS[Math.min(nextAttempt - 1, RECONNECT_STEPS.length - 1)];
      const timer = window.setTimeout(() => {
        const { workspaceId: nextWorkspaceId, manualDisconnect: disconnected } = get();
        if (nextWorkspaceId && !disconnected) {
          get().connect(nextWorkspaceId);
        }
      }, waitMs);

      set({
        reconnectAttempt: nextAttempt,
        reconnectTimer: timer,
      });
    };

    ws.onerror = (error) => {
      console.error("[WebSocket] Hata:", error);
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === "connected" && typeof data.session_id === "string") {
          set({ sessionId: data.session_id });
        }
        get().onMessageHandlers.forEach((handler) => handler(data));
      } catch (error) {
        console.error("[WebSocket] Mesaj parse hatasi:", error);
      }
    };

    set({
      socket: ws,
      workspaceId,
      manualDisconnect: false,
    });
  },

  disconnect: () => {
    const { socket, reconnectTimer } = get();
    clearReconnectTimer(reconnectTimer);
    set({
      manualDisconnect: true,
      reconnectTimer: null,
      reconnectAttempt: 0,
      isConnected: false,
      workspaceId: null,
    });
    socket?.close();
    set({ socket: null });
  },

  send: (data: Record<string, unknown>) => {
    const { socket } = get();
    if (socket?.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify(data));
    } else {
      console.warn("[WebSocket] Bagli degil, mesaj gonderilemedi");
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
