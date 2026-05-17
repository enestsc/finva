"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";
import {
  LayoutDashboard,
  CreditCard,
  TrendingUp,
  Wallet,
  Receipt,
  BarChart3,
  Users,
  Package,
  Settings,
  LogOut,
  ChevronRight,
  Sparkles,
} from "lucide-react";
import { useAuthStore } from "@/lib/store";

interface SidebarProps {
  className?: string;
}

const BIREYSEL_NAV = [
  { href: "/bireysel", icon: LayoutDashboard, label: "Genel Bakış" },
  { href: "/bireysel/borclar", icon: CreditCard, label: "Borçlarım" },
  { href: "/bireysel/yatirim", icon: TrendingUp, label: "Yatırımlar" },
  { href: "/bireysel/butce", icon: Wallet, label: "Bütçe" },
];

const SIRKET_NAV = [
  { href: "/sirket", icon: LayoutDashboard, label: "Genel Bakış" },
  { href: "/sirket/faturalar", icon: Receipt, label: "Faturalar" },
  { href: "/sirket/nakit-akisi", icon: BarChart3, label: "Nakit Akışı" },
  { href: "/sirket/personel", icon: Users, label: "Personel" },
  { href: "/sirket/sabit-giderler", icon: Package, label: "Sabit Giderler" },
];

export function Sidebar({ className }: SidebarProps) {
  const pathname = usePathname();
  const { user, workspace } = useAuthStore();

  const navItems = workspace?.category === "sirket" ? SIRKET_NAV : BIREYSEL_NAV;
  const categoryLabel = workspace?.category === "sirket" ? "Şirket" : "Bireysel";
  const categoryColor = workspace?.category === "sirket" ? "text-purple-400" : "text-blue-400";

  return (
    <aside
      className={cn(
        "flex flex-col bg-surface-card border-r border-surface-border",
        className
      )}
    >
      {/* Logo */}
      <div className="px-5 py-6 border-b border-surface-border">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-finva-600 flex items-center justify-center">
            <Sparkles className="w-4 h-4 text-white" />
          </div>
          <span className="text-lg font-semibold text-white">Finva</span>
        </div>
        {workspace && (
          <div className="mt-3">
            <p className="text-xs text-surface-muted">Çalışma Alanı</p>
            <p className="text-sm font-medium text-white truncate">
              {workspace.company_name || user?.full_name || "Kişisel"}
            </p>
            <span className={cn("text-xs font-medium", categoryColor)}>
              {categoryLabel}
            </span>
          </div>
        )}
      </div>

      {/* Navigasyon */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto scrollbar-thin">
        {navItems.map((item) => {
          const isActive = pathname === item.href || pathname.startsWith(item.href + "/");
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-150",
                isActive
                  ? "bg-finva-600/20 text-finva-400 border border-finva-600/30"
                  : "text-surface-muted hover:text-white hover:bg-white/5"
              )}
            >
              <item.icon className="w-4 h-4 shrink-0" />
              <span className="flex-1">{item.label}</span>
              {isActive && <ChevronRight className="w-3 h-3" />}
            </Link>
          );
        })}
      </nav>

      {/* Alt kısım — kullanıcı ve ayarlar */}
      <div className="px-3 py-4 border-t border-surface-border space-y-1">
        <Link
          href="/ayarlar"
          className="flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm text-surface-muted hover:text-white hover:bg-white/5 transition-all"
        >
          <Settings className="w-4 h-4" />
          <span>Ayarlar</span>
        </Link>
        <button
          className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm text-surface-muted hover:text-red-400 hover:bg-red-500/10 transition-all"
          onClick={() => {/* logout */}}
        >
          <LogOut className="w-4 h-4" />
          <span>Çıkış Yap</span>
        </button>

        {/* Kullanıcı bilgisi */}
        {user && (
          <div className="flex items-center gap-3 px-3 pt-2 mt-2 border-t border-surface-border">
            <div className="w-8 h-8 rounded-full bg-finva-600/30 flex items-center justify-center text-sm font-medium text-finva-400">
              {user.full_name?.charAt(0).toUpperCase() || "?"}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-xs font-medium text-white truncate">{user.full_name}</p>
              <p className="text-xs text-surface-muted truncate">{user.email}</p>
            </div>
          </div>
        )}
      </div>
    </aside>
  );
}
