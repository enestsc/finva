import { create } from "zustand";
import { persist } from "zustand/middleware";

// ─── Tipler ──────────────────────────────────────────────────────────────────

interface User {
  id: string;
  email: string;
  full_name: string | null;
  avatar_url: string | null;
  plan: string;
}

interface Workspace {
  id: string;
  name: string;
  category: "bireysel" | "sirket";
  active_modules: string[];
  company_name: string | null;
}

export interface AppNotification {
  id: string;
  type: string;
  title: string;
  body: string;
  priority: string;
  is_read: boolean;
  created_at: string;
  action_url?: string | null;
  metadata?: Record<string, unknown>;
  read_at?: string | null;
}

// ─── Auth Store ───────────────────────────────────────────────────────────────

interface AuthState {
  user: User | null;
  workspace: Workspace | null;
  isAuthenticated: boolean;
  setUser: (user: User | null) => void;
  setWorkspace: (workspace: Workspace | null) => void;
  setAuth: (user: User, workspace: Workspace | null) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      workspace: null,
      isAuthenticated: false,

      setUser: (user) => set({ user, isAuthenticated: !!user }),
      setWorkspace: (workspace) => set({ workspace }),
      setAuth: (user, workspace) =>
        set({ user, workspace, isAuthenticated: true }),
      logout: () =>
        set({ user: null, workspace: null, isAuthenticated: false }),
    }),
    {
      name: "finva-auth",
      partialize: (state) => ({
        user: state.user,
        workspace: state.workspace,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
);

// ─── Notification Store ───────────────────────────────────────────────────────

interface NotificationState {
  notifications: AppNotification[];
  unreadCount: number;
  addNotification: (n: AppNotification) => void;
  markAsRead: (id: string) => void;
  markAllAsRead: () => void;
  setNotifications: (notifications: AppNotification[]) => void;
}

export const useNotificationStore = create<NotificationState>((set) => ({
  notifications: [],
  unreadCount: 0,

  addNotification: (n) =>
    set((state) => ({
      notifications: [n, ...state.notifications],
      unreadCount: state.unreadCount + (n.is_read ? 0 : 1),
    })),

  markAsRead: (id) =>
    set((state) => ({
      notifications: state.notifications.map((n) =>
        n.id === id ? { ...n, is_read: true } : n
      ),
      unreadCount: Math.max(0, state.unreadCount - 1),
    })),

  markAllAsRead: () =>
    set((state) => ({
      notifications: state.notifications.map((n) => ({ ...n, is_read: true })),
      unreadCount: 0,
    })),

  setNotifications: (notifications) =>
    set({
      notifications,
      unreadCount: notifications.filter((n) => !n.is_read).length,
    }),
}));
