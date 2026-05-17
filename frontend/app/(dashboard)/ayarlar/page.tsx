"use client";

import { useAuthStore } from "@/lib/store";
import { authApi } from "@/lib/api";
import { useRouter } from "next/navigation";
import { Settings, User, Bell, LogOut, Shield, ChevronRight } from "lucide-react";

export default function AyarlarPage() {
  const { user, workspace, logout } = useAuthStore();
  const router = useRouter();

  const handleLogout = async () => {
    try {
      await authApi.logout();
    } finally {
      logout();
      router.push("/login");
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
              <span className="text-sm text-white capitalize">{workspace.category}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-gray-400">Aktif Modüller</span>
              <span className="text-sm text-white">{workspace.active_modules?.join(", ") || "—"}</span>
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
        <div className="divide-y divide-gray-800">
          {[
            { label: "Kredi taksit hatırlatmaları", desc: "Ödeme gününden 3 gün önce" },
            { label: "Kredi kartı son ödeme uyarıları", desc: "Son ödeme gününden 5 gün önce" },
            { label: "Ajan önerileri", desc: "Proaktif finansal tavsiyeler" },
          ].map((item) => (
            <div key={item.label} className="flex items-center justify-between px-5 py-3">
              <div>
                <p className="text-sm text-white">{item.label}</p>
                <p className="text-xs text-gray-500">{item.desc}</p>
              </div>
              <button className="w-10 h-5 rounded-full bg-blue-600 transition-colors relative">
                <span className="absolute right-0.5 top-0.5 w-4 h-4 rounded-full bg-white" />
              </button>
            </div>
          ))}
        </div>
      </div>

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
