"use client";

import { useAuthStore } from "@/lib/store";
import { authApi } from "@/lib/api";
import { AccountSecurity } from "@/components/settings/AccountSecurity";
import { Settings, User, Bell, LogOut, Shield, ChevronRight } from "lucide-react";

const MODULE_LABELS: Record<string, string> = {
  borc_takibi: "Borç takibi",
  yatirim: "Yatırım",
  butce: "Bütçe",
  faturalar: "Faturalar",
  nakit_akisi: "Nakit akışı",
  personel: "Personel",
  sabit_giderler: "Sabit giderler",
};

// backend/app/tasks/notifications.py ile ayni kalmali.
const PERSONAL_REMINDERS = [
  { label: "Kredi kartı son ödeme", desc: "Son ödeme gününe 5 gün kala (uygulama açılışında ve günde bir kontrol edilir)" },
  { label: "Kredi taksiti", desc: "Ödeme gününe 3 gün kala (uygulama açılışında ve günde bir kontrol edilir)" },
];
const COMPANY_REMINDERS = [
  { label: "Gecikmiş tahsilat", desc: "Vadesi geçen fatura olduğunda" },
  { label: "Nakit açığı riski", desc: "30 günlük projeksiyonda kasa eksiye düşüyorsa" },
];

export default function AyarlarPage() {
  const { user, workspace, logout } = useAuthStore();

  const handleLogout = async () => {
    try {
      await authApi.logout();
    } finally {
      logout();
      window.location.assign("/login");
    }
  };

  return (
    <div className="p-6 max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <Settings className="w-6 h-6 text-gray-400" />
          Ayarlar
        </h1>
        <p className="text-sm text-gray-400 mt-1">Hesap ve uygulama ayarları</p>
      </div>

      {/* Profil Kartı */}
      <div className="rounded-xl bg-gray-900/60 border border-gray-800 overflow-hidden">
        <div className="px-5 py-3 border-b border-gray-800 flex items-center gap-2">
          <User className="w-4 h-4 text-gray-400" />
          <h2 className="text-sm font-semibold text-gray-300">Profil Bilgileri</h2>
        </div>
        <div className="p-5 space-y-4">
          <div className="flex items-center gap-4">
            <div className="w-16 h-16 rounded-full bg-blue-600/30 flex items-center justify-center text-2xl font-bold text-blue-400">
              {user?.full_name?.charAt(0).toUpperCase() || "?"}
            </div>
            <div>
              <p className="text-lg font-semibold text-white">{user?.full_name || "İsim belirtilmemiş"}</p>
              <p className="text-sm text-gray-400">{user?.email}</p>
              <span className="inline-block mt-1 px-2 py-0.5 rounded-full bg-blue-500/20 text-blue-400 text-xs">
                {user?.plan === "free" ? "Ücretsiz Plan" : user?.plan}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Çalışma Alanı */}
      {workspace && (
        <div className="rounded-xl bg-gray-900/60 border border-gray-800 overflow-hidden">
          <div className="px-5 py-3 border-b border-gray-800 flex items-center gap-2">
            <Shield className="w-4 h-4 text-gray-400" />
            <h2 className="text-sm font-semibold text-gray-300">Çalışma Alanı</h2>
          </div>
          <div className="p-5 space-y-3">
            <div className="flex justify-between">
              <span className="text-sm text-gray-400">Kategori</span>
              <span className="text-sm text-white">{workspace.category === "sirket" ? "Şirket" : "Bireysel"}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-gray-400">Aktif Modüller</span>
              <span className="text-sm text-white">{workspace.active_modules?.map((m) => MODULE_LABELS[m] ?? m).join(", ") || "—"}</span>
            </div>
            {workspace.company_name && (
              <div className="flex justify-between">
                <span className="text-sm text-gray-400">Şirket</span>
                <span className="text-sm text-white">{workspace.company_name}</span>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Bildirimler */}
      <div className="rounded-xl bg-gray-900/60 border border-gray-800 overflow-hidden">
        <div className="px-5 py-3 border-b border-gray-800 flex items-center gap-2">
          <Bell className="w-4 h-4 text-gray-400" />
          <h2 className="text-sm font-semibold text-gray-300">Bildirimler</h2>
        </div>
        <ul className="divide-y divide-gray-800">
          {(workspace?.category === "sirket" ? COMPANY_REMINDERS : PERSONAL_REMINDERS).map((item) => (
            <li key={item.label} className="px-5 py-3">
              <p className="text-sm text-white">{item.label}</p>
              <p className="text-xs text-gray-400">{item.desc}</p>
            </li>
          ))}
        </ul>
      </div>

      <AccountSecurity />

      {/* Çıkış Yap */}
      <button
        onClick={handleLogout}
        className="w-full flex items-center justify-between px-5 py-4 rounded-xl bg-red-500/10 border border-red-500/20 text-red-400 hover:bg-red-500/20 transition-colors"
      >
        <div className="flex items-center gap-3">
          <LogOut className="w-4 h-4" />
          <span className="text-sm font-medium">Çıkış Yap</span>
        </div>
        <ChevronRight className="w-4 h-4" />
      </button>
    </div>
  );
}
