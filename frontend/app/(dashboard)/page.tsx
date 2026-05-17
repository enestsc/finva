import Link from "next/link";

export default function DashboardHomePage() {
  return (
    <div className="p-6">
      <h1 className="text-2xl font-semibold text-white mb-2">
        Finva Dashboard
      </h1>
      <p className="text-surface-muted">
        Hoş geldiniz! Sol menüden ilgili bölüme geçebilirsiniz.
      </p>
    </div>
  );
}
