import { Sidebar } from "@/components/layout/Sidebar";
import { ChatPanel } from "@/components/layout/ChatPanel";

/**
 * Dashboard 3 panel layout:
 * [Sidebar 280px] | [İçerik flex-1] | [ChatPanel 380px]
 */
export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="flex h-screen overflow-hidden bg-surface">
      {/* Sol panel — navigasyon */}
      <Sidebar className="w-[280px] shrink-0" />

      {/* Ana içerik */}
      <main className="flex-1 overflow-auto scrollbar-thin">
        {children}
      </main>

      {/* Sağ panel — AI ajan chat */}
      <ChatPanel className="w-[380px] shrink-0" />
    </div>
  );
}
