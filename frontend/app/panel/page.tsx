"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { authApi } from "@/lib/api";

/** Tanitim sayfasindaki "Panele git": kullaniciyi kendi kategorisine yollar. */
export default function PanelRedirect() {
  const router = useRouter();

  useEffect(() => {
    (authApi.me() as Promise<{ workspace: { category: string } | null }>)
      .then((me) => router.replace(me.workspace ? `/${me.workspace.category}` : "/onboarding/category"))
      .catch(() => router.replace("/login"));
  }, [router]);

  return <p className="p-6 text-sm text-surface-muted">Yönlendiriliyor...</p>;
}
