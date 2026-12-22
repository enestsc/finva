"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { ArrowLeft, ArrowRight, Check, CreditCard, Sparkles, TrendingUp, Wallet } from "lucide-react";
import { cn } from "@/lib/utils";

interface Module {
  key: string;
  icon: React.ElementType;
  title: string;
  desc: string;
  default: boolean;
}

const BIREYSEL_MODULLER: Module[] = [
  {
    key: "borc_takibi",
    icon: CreditCard,
    title: "Borç & Kredi Takibi",
    desc: "Krediler, kredi kartları, erken ödeme analizi",
    default: true,
  },
  {
    key: "yatirim",
    icon: TrendingUp,
    title: "Yatırım Portföyü",
    desc: "Hisse senedi, kripto, döviz, altın takibi",
    default: true,
  },
  {
    key: "butce",
    icon: Wallet,
    title: "Kişisel Bütçe",
    desc: "Gelir-gider takibi, kategori analizi",
    default: true,
  },
];

export default function OnboardingBireyselPage() {
  const router = useRouter();
  const [selected, setSelected] = useState<Set<string>>(
    new Set(BIREYSEL_MODULLER.filter((m) => m.default).map((m) => m.key))
  );
  const [loadDemo, setLoadDemo] = useState(false);

  const toggle = (key: string) => {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(key)) {
        next.delete(key);
      } else {
        next.add(key);
      }
      return next;
    });
  };

  const handleNext = () => {
    if (selected.size === 0) return;
    const modules = Array.from(selected).join(",");
    router.push(`/onboarding/setup?category=bireysel&modules=${modules}&demo=${loadDemo}`);
  };

  return (
    <div className="min-h-screen bg-surface flex items-center justify-center p-6">
      <div className="w-full max-w-xl">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center gap-2 mb-6">
            <div className="w-10 h-10 rounded-xl bg-finva-600 flex items-center justify-center">
              <Sparkles className="w-5 h-5 text-white" />
            </div>
            <span className="text-2xl font-semibold text-white">Finva</span>
          </div>
          <h1 className="text-2xl font-bold text-white mb-2">
            Hangi modülleri kullanmak istersin?
          </h1>
          <p className="text-surface-muted">
            Hepsi seçili gelir; istemediklerini kaldır.
          </p>
        </div>

        {/* Modüller */}
        <div className="space-y-3 mb-6">
          {BIREYSEL_MODULLER.map((mod, i) => {
            const isSelected = selected.has(mod.key);
            return (
              <motion.button
                key={mod.key}
                id={`module-${mod.key}`}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: i * 0.1 }}
                onClick={() => toggle(mod.key)}
                className={cn(
                  "w-full flex items-center gap-4 p-4 rounded-xl border transition-all duration-200 text-left",
                  isSelected
                    ? "bg-finva-600/10 border-finva-600/50"
                    : "bg-surface-card border-surface-border hover:border-surface-muted"
                )}
              >
                <span className="text-2xl shrink-0"><mod.icon className="h-6 w-6 text-finva-400" /></span>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-white">{mod.title}</p>
                  <p className="text-xs text-surface-muted mt-0.5">{mod.desc}</p>
                </div>
                <div
                  className={cn(
                    "w-5 h-5 rounded-md border flex items-center justify-center shrink-0 transition-all",
                    isSelected
                      ? "bg-finva-600 border-finva-600"
                      : "border-surface-border"
                  )}
                >
                  {isSelected && <Check className="w-3 h-3 text-white" />}
                </div>
              </motion.button>
            );
          })}
        </div>

        {/* Demo veri */}
        <div className="p-4 bg-surface-card border border-surface-border rounded-xl mb-8">
          <label className="flex items-center gap-3 cursor-pointer">
            <div
              id="toggle-demo"
              onClick={() => setLoadDemo(!loadDemo)}
              className={cn(
                "w-5 h-5 rounded-md border flex items-center justify-center transition-all",
                loadDemo ? "bg-finva-600 border-finva-600" : "border-surface-border"
              )}
            >
              {loadDemo && <Check className="w-3 h-3 text-white" />}
            </div>
            <div>
              <p className="text-sm font-medium text-white">Demo verilerle başlamak istiyorum</p>
              <p className="text-xs text-surface-muted mt-0.5">
                Gerçekçi örnek veriler yüklenir, istediğin zaman silebilirsin
              </p>
            </div>
          </label>
        </div>

        {/* Butonlar */}
        <div className="flex items-center gap-3">
          <button
            onClick={() => router.back()}
            className="flex items-center gap-2 px-4 py-2.5 rounded-lg border border-surface-border text-sm text-surface-muted hover:text-white hover:border-surface-muted transition-all"
          >
            <ArrowLeft className="w-4 h-4" />
            Geri
          </button>
          <button
            id="bireysel-devam"
            onClick={handleNext}
            disabled={selected.size === 0}
            className="flex-1 btn-primary flex items-center justify-center gap-2 py-2.5"
          >
            Devam
            <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
}
