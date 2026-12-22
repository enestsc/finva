"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import {
  BarChart3,
  Bell,
  CheckCheck,
  ChevronRight,
  CreditCard,
  Landmark,
  LayoutDashboard,
  LogOut,
  Package,
  Receipt,
  Settings,
  Sparkles,
  TrendingUp,
  Users,
  Wallet,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import { authApi, notificationsApi } from "@/lib/api";
import { useAuthStore, useNotificationStore } from "@/lib/store";
import { useToast } from "@/lib/toast";
import { cn } from "@/lib/utils";

interface SidebarProps {
  className?: string;
  /** Verilirse (dar masaustu) sohbeti acan dugme gosterilir. */
  onOpenChat?: () => void;
}

const BIREYSEL_NAV = [
  { href: "/bireysel", icon: LayoutDashboard, label: "Genel Bakış" },
  { href: "/bireysel/harcamalar", icon: Receipt, label: "Harcamalar" },
  { href: "/bireysel/hesaplar", icon: Landmark, label: "Hesaplar & Kartlar" },
  { href: "/bireysel/borclar", icon: CreditCard, label: "Borçlarım" },
  { href: "/bireysel/yatirim", icon: TrendingUp, label: "Yatırımlar" },
  { href: "/bireysel/butce", icon: Wallet, label: "Gelir & Gider" },
];

const SIRKET_NAV = [
  { href: "/sirket", icon: LayoutDashboard, label: "Genel Bakış" },
  { href: "/sirket/faturalar", icon: Receipt, label: "Faturalar" },
  { href: "/sirket/nakit-akisi", icon: BarChart3, label: "Nakit Akışı" },
  { href: "/sirket/personel", icon: Users, label: "Personel" },
  { href: "/sirket/sabit-giderler", icon: Package, label: "Sabit Giderler" },
];

export function Sidebar({ className, onOpenChat }: SidebarProps) {
  const pathname = usePathname();
  const { user, workspace, logout } = useAuthStore();
  const { notifications, unreadCount, setNotifications, markAsRead, markAllAsRead } = useNotificationStore();
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [markingAll, setMarkingAll] = useState(false);
  const [activeNotificationId, setActiveNotificationId] = useState<string | null>(null);
  const toast = useToast();

  const notificationsQuery = useQuery({
    queryKey: ["notifications"],
    queryFn: notificationsApi.list,
    staleTime: 60 * 1000,
    enabled: Boolean(user),
  });

  useEffect(() => {
    if (notificationsQuery.data?.notifications) {
      setNotifications(notificationsQuery.data.notifications);
    }
  }, [notificationsQuery.data, setNotifications]);

  const navItems = workspace?.category === "sirket" ? SIRKET_NAV : BIREYSEL_NAV;
  const categoryLabel = workspace?.category === "sirket" ? "Şirket" : "Bireysel";
  const categoryColor = workspace?.category === "sirket" ? "text-purple-400" : "text-blue-400";
  const latestNotifications = useMemo(() => notifications.slice(0, 5), [notifications]);

  const handleMarkAsRead = async (notificationId: string) => {
    if (activeNotificationId) return;
    setActiveNotificationId(notificationId);
    try {
      await notificationsApi.markAsRead(notificationId);
      markAsRead(notificationId);
    } catch (error) {
      toast.error("Bildirim güncellenemedi", error instanceof Error ? error.message : "Lütfen tekrar deneyin.");
    } finally {
      setActiveNotificationId(null);
    }
  };

  const handleMarkAllAsRead = async () => {
    if (!unreadCount || markingAll) return;
    setMarkingAll(true);
    try {
      await notificationsApi.markAllAsRead();
      markAllAsRead();
      toast.success("Bildirimler temizlendi", "Tüm bildirimler okundu olarak işaretlendi.");
    } catch (error) {
      toast.error("Bildirimler güncellenemedi", error instanceof Error ? error.message : "Lütfen tekrar deneyin.");
    } finally {
      setMarkingAll(false);
    }
  };

  return (
    <aside className={cn("flex flex-col border-r border-surface-border bg-surface-card", className)}>
      <div className="border-b border-surface-border px-5 py-6">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-finva-600">
            <Sparkles className="h-4 w-4 text-white" />
          </div>
          <span className="text-lg font-semibold text-white">Finva</span>
        </div>
        {workspace ? (
          <div className="mt-3">
            <p className="text-xs text-surface-muted">Çalışma Alanı</p>
            <p className="truncate text-sm font-medium text-white">{workspace.company_name || user?.full_name || "Kişisel"}</p>
            <span className={cn("text-xs font-medium", categoryColor)}>{categoryLabel}</span>
          </div>
        ) : null}
      </div>

      {onOpenChat && (
        <div className="px-3 pt-3 2xl:hidden">
          <button
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-finva-600 px-3 py-2.5 text-sm font-medium text-white hover:bg-finva-700"
            onClick={onOpenChat}
            type="button"
          >
            <Sparkles className="h-4 w-4" /> Ajan
          </button>
        </div>
      )}

      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4 scrollbar-thin">
        {navItems.map((item) => {
          // "Genel Bakış" (/bireysel, /sirket) yalnizca tam eslesmede secili olur.
          const isRoot = item.href.split("/").length === 2;
          const isActive = pathname === item.href || (!isRoot && pathname.startsWith(item.href + "/"));
          return (
            <Link
              key={item.href}
              className={cn(
                "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-150",
                isActive
                  ? "border border-finva-600/30 bg-finva-600/20 text-finva-400"
                  : "text-surface-muted hover:bg-white/5 hover:text-white",
              )}
              href={item.href}
            >
              <item.icon className="h-4 w-4 shrink-0" />
              <span className="flex-1">{item.label}</span>
              {isActive ? <ChevronRight className="h-3 w-3" /> : null}
            </Link>
          );
        })}
      </nav>

      <div className="space-y-2 border-t border-surface-border px-3 py-4">
        <div className="rounded-lg border border-surface-border bg-black/10">
          <button
            className="flex w-full items-center gap-3 px-3 py-2.5 text-sm text-surface-muted transition-all hover:bg-white/5 hover:text-white"
            onClick={() => setNotificationsOpen((current) => !current)}
            type="button"
          >
            <Bell className="h-4 w-4" />
            <span className="flex-1 text-left">Bildirimler</span>
            {unreadCount > 0 ? (
              <span className="rounded-full bg-red-500 px-2 py-0.5 text-xs font-semibold text-white">{unreadCount}</span>
            ) : null}
          </button>
          {notificationsOpen ? (
            <div className="space-y-2 border-t border-surface-border px-3 py-3">
              <div className="flex items-center justify-between">
                <p className="text-[11px] uppercase tracking-[0.18em] text-surface-muted">Son bildirimler</p>
                <button
                  className="inline-flex items-center gap-1 text-[11px] text-finva-400 transition-colors hover:text-finva-300 disabled:cursor-not-allowed disabled:opacity-50"
                  disabled={!unreadCount || markingAll}
                  onClick={handleMarkAllAsRead}
                  type="button"
                >
                  <CheckCheck className="h-3.5 w-3.5" />
                  {markingAll ? "İşleniyor" : "Tümünü oku"}
                </button>
              </div>
              {notificationsQuery.isLoading ? (
                <div className="space-y-2">
                  <div className="h-14 animate-pulse rounded-lg bg-white/5" />
                  <div className="h-14 animate-pulse rounded-lg bg-white/5" />
                  <div className="h-14 animate-pulse rounded-lg bg-white/5" />
                </div>
              ) : latestNotifications.length > 0 ? (
                latestNotifications.map((item) => (
                  <button
                    className={cn(
                      "block w-full rounded-lg border p-2 text-left transition-colors",
                      item.is_read
                        ? "border-white/5 bg-white/5"
                        : "border-finva-600/20 bg-finva-600/10 hover:border-finva-600/40",
                    )}
                    disabled={activeNotificationId === item.id}
                    key={item.id}
                    onClick={() => handleMarkAsRead(item.id)}
                    type="button"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <p className="text-xs font-medium text-white">{item.title}</p>
                        <p className="mt-1 line-clamp-2 text-xs text-surface-muted">{item.body}</p>
                      </div>
                      {!item.is_read ? <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-finva-400" /> : null}
                    </div>
                  </button>
                ))
              ) : notificationsQuery.isError ? (
                <p className="text-xs text-red-300">Bildirimler yüklenemedi.</p>
              ) : (
                <p className="text-xs text-surface-muted">Gösterilecek bildirim yok.</p>
              )}
            </div>
          ) : null}
        </div>

        <Link
          className="flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm text-surface-muted transition-all hover:bg-white/5 hover:text-white"
          href="/ayarlar"
        >
          <Settings className="h-4 w-4" />
          <span>Ayarlar</span>
        </Link>

        <button
          className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm text-surface-muted transition-all hover:bg-red-500/10 hover:text-red-400"
          onClick={async () => {
            // Once sunucu: cerez silinmezse oturum acik kalir.
            await authApi.logout().catch(() => {});
            logout();
            window.location.assign("/login");
          }}
          type="button"
        >
          <LogOut className="h-4 w-4" />
          <span>Çıkış Yap</span>
        </button>

        {user ? (
          <div className="mt-2 flex items-center gap-3 border-t border-surface-border px-3 pt-3">
            <div className="flex h-8 w-8 items-center justify-center rounded-full bg-finva-600/30 text-sm font-medium text-finva-400">
              {user.full_name?.charAt(0).toUpperCase() || "?"}
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-xs font-medium text-white">{user.full_name}</p>
              <p className="truncate text-xs text-surface-muted">{user.email}</p>
            </div>
          </div>
        ) : null}
      </div>
    </aside>
  );
}
