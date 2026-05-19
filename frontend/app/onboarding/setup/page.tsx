"use client";

import { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import { Sparkles, CheckCircle2, Loader2 } from "lucide-react";
import { onboardingApi } from "@/lib/api";
import { useAuthStore } from "@/lib/store";
import { cn } from "@/lib/utils";

interface SetupStep {
  key: string;
  label: string;
  duration: number;
}

const SETUP_STEPS: SetupStep[] = [
  { key: "workspace", label: "Çalışma alanı oluşturuluyor...", duration: 500 },
  { key: "tables", label: "Tablolar hazırlanıyor...", duration: 800 },
  { key: "agent", label: "Ajan yapılandırılıyor...", duration: 600 },
  { key: "done", label: "Hazır! Dashboard'a yönlendiriliyorsunuz.", duration: 400 },
];

const DEMO_STEP: SetupStep = {
  key: "demo",
  label: "Demo veriler yükleniyor...",
  duration: 1200,
};

function OnboardingSetupContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { setWorkspace } = useAuthStore();

  const category = (searchParams.get("category") || "bireysel") as "bireysel" | "sirket";
  const modules = (searchParams.get("modules") || "").split(",").filter(Boolean);
  const loadDemo = searchParams.get("demo") === "true";
  const companyName = searchParams.get("company") || undefined;

  const [completedSteps, setCompletedSteps] = useState<Set<string>>(new Set());
  const [activeStep, setActiveStep] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const steps = loadDemo
    ? [...SETUP_STEPS.slice(0, 3), DEMO_STEP, SETUP_STEPS[3]]
    : SETUP_STEPS;

  const progress = Math.round((completedSteps.size / steps.length) * 100);

  useEffect(() => {
    let cancelled = false;

    const run = async () => {
      try {
        // Backend API çağrısı
        const res = await onboardingApi.setup({
          category,
          modules,
          company_name: companyName,
          load_demo_data: loadDemo,
        }) as { workspace_id: string; redirect: string };

        if (cancelled) return;

        // Adımları animasyonla göster
        for (let i = 0; i < steps.length; i++) {
          if (cancelled) return;
          setActiveStep(i);
          await new Promise((resolve) => setTimeout(resolve, steps[i].duration));
          if (cancelled) return;
          setCompletedSteps((prev) => new Set([...prev, steps[i].key]));
        }

        // Store güncelle ve yönlendir
        setWorkspace({
          id: res.workspace_id,
          name: companyName ? `${companyName} Çalışma Alanı` : "Ana Çalışma Alanı",
          category,
          active_modules: modules,
          company_name: companyName || null,
        });

        await new Promise((resolve) => setTimeout(resolve, 500));
        if (!cancelled) router.push(`/${category}`);
      } catch (err: any) {
        if (!cancelled) setError(err.message || "Kurulum başarısız oldu.");
      }
    };

    run();
    return () => { cancelled = true; };
  }, []);

  return (
    <div className="min-h-screen bg-surface flex items-center justify-center p-6">
      <div className="w-full max-w-md text-center">
        {/* Logo */}
        <div className="inline-flex items-center gap-2 mb-10">
          <div className="w-10 h-10 rounded-xl bg-finva-600 flex items-center justify-center">
            <Sparkles className="w-5 h-5 text-white" />
          </div>
          <span className="text-2xl font-semibold text-white">Finva</span>
        </div>

        <h1 className="text-2xl font-bold text-white mb-2">Finva hazırlanıyor...</h1>
        <p className="text-surface-muted mb-8">
          {modules.length} modül kurulumu yapılıyor
        </p>

        {/* Progress bar */}
        <div className="w-full bg-surface-card border border-surface-border rounded-full h-2 mb-8 overflow-hidden">
          <motion.div
            className="h-full bg-gradient-to-r from-finva-600 to-blue-400 rounded-full"
            initial={{ width: 0 }}
            animate={{ width: `${progress}%` }}
            transition={{ duration: 0.4, ease: "easeOut" }}
          />
        </div>

        {/* Adımlar */}
        <div className="space-y-3 text-left">
          {steps.map((step, i) => {
            const isCompleted = completedSteps.has(step.key);
            const isActive = activeStep === i && !isCompleted;

            return (
              <motion.div
                key={step.key}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: i * 0.05 }}
                className={cn(
                  "flex items-center gap-3 p-3 rounded-xl border transition-all",
                  isCompleted
                    ? "bg-positive/10 border-positive/30"
                    : isActive
                    ? "bg-finva-600/10 border-finva-600/30"
                    : "bg-surface-card border-surface-border opacity-50"
                )}
              >
                {isCompleted ? (
                  <CheckCircle2 className="w-5 h-5 text-positive shrink-0" />
                ) : isActive ? (
                  <Loader2 className="w-5 h-5 text-finva-400 animate-spin shrink-0" />
                ) : (
                  <div className="w-5 h-5 rounded-full border border-surface-border shrink-0" />
                )}
                <span
                  className={cn(
                    "text-sm",
                    isCompleted ? "text-positive" : isActive ? "text-white" : "text-surface-muted"
                  )}
                >
                  {isCompleted ? step.label.replace("...", "") : step.label}
                </span>
              </motion.div>
            );
          })}
        </div>

        {/* Hata */}
        {error && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="mt-6 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm"
          >
            <p className="font-medium mb-2">Kurulum hatası</p>
            <p>{error}</p>
            <button
              onClick={() => router.push("/onboarding/category")}
              className="mt-3 text-xs underline hover:no-underline"
            >
              Tekrar dene
            </button>
          </motion.div>
        )}
      </div>
    </div>
  );
}

export default function OnboardingSetupPage() {
  return (
    <Suspense>
      <OnboardingSetupContent />
    </Suspense>
  );
}
