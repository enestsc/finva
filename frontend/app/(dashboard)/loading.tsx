function PanelSkeleton() {
  return (
    <div className="space-y-4 rounded-3xl border border-white/10 bg-white/5 p-5">
      <div className="h-4 w-32 animate-pulse rounded-full bg-white/10" />
      <div className="h-10 w-40 animate-pulse rounded-2xl bg-white/10" />
      <div className="space-y-3">
        <div className="h-16 animate-pulse rounded-2xl bg-white/10" />
        <div className="h-16 animate-pulse rounded-2xl bg-white/10" />
        <div className="h-16 animate-pulse rounded-2xl bg-white/10" />
      </div>
    </div>
  );
}

export default function DashboardLoading() {
  return (
    <div className="grid min-h-screen grid-cols-[280px_1fr_380px] bg-surface">
      <aside className="border-r border-surface-border bg-surface-card p-4">
        <div className="space-y-4">
          <div className="h-10 w-32 animate-pulse rounded-2xl bg-white/10" />
          <div className="space-y-2">
            <div className="h-11 animate-pulse rounded-2xl bg-white/10" />
            <div className="h-11 animate-pulse rounded-2xl bg-white/10" />
            <div className="h-11 animate-pulse rounded-2xl bg-white/10" />
            <div className="h-11 animate-pulse rounded-2xl bg-white/10" />
          </div>
        </div>
      </aside>
      <main className="space-y-6 p-6">
        <div className="h-12 w-72 animate-pulse rounded-2xl bg-white/10" />
        <div className="grid gap-4 lg:grid-cols-2 xl:grid-cols-3">
          <PanelSkeleton />
          <PanelSkeleton />
          <PanelSkeleton />
        </div>
      </main>
      <aside className="border-l border-surface-border bg-surface-card p-4">
        <div className="space-y-4">
          <div className="h-10 w-40 animate-pulse rounded-2xl bg-white/10" />
          <div className="h-24 animate-pulse rounded-3xl bg-white/10" />
          <div className="h-24 animate-pulse rounded-3xl bg-white/10" />
          <div className="h-24 animate-pulse rounded-3xl bg-white/10" />
        </div>
      </aside>
    </div>
  );
}
