"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { ArrowLeft, ArrowRight, BarChart3, Building2, Check, Package, Receipt, Sparkles, Users } from "lucide-react";
import { cn } from "@/lib/utils";

interface Module {
  key: string;
  icon: React.ElementType;
  title: string;
  desc: string;
  default: boolean;
}

const SIRKET_MODULLER: Module[] = [
  {
    key: "faturalar",
    icon: Receipt,
    title: "Fatura & Tahsilat",
    desc: "Fatura yönetimi, gecikme takibi, tahsilat önceliği",
    default: true,
  },
  {
    key: "nakit_akisi",
    icon: BarChart3,
    title: "Nakit Akışı",
    desc: "30-90 günlük projeksiyon, nakit açığı uyarısı",
    default: true,
  },
  {
    key: "personel",
    icon: Users,
    title: "Personel & Maaş",
    desc: "Brüt→net hesap, SGK takibi, bordro",
    default: true,
  },
  {
    key: "sabit_giderler",
    icon: Package,
    title: "Sabit Giderler",
    desc: "Kira, fatura, sigorta takibi",
    default: true,
  },
];

export default function OnboardingSirketPage() {
  const router = useRouter();
  const [selected, setSelected] = useState<Set<string>>(
    new Set(SIRKET_MODULLER.filter((m) => m.default).map((m) => m.key))
  );
  const [companyName, setCompanyName] = useState("");
  const [loadDemo, setLoadDemo] = useState(false);

  const toggle = (key: string) => {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });
  };

  const handleNext = () => {
    if (selected.size === 0) return;
    const modules = Array.from(selected).join(",");
    const company = encodeURIComponent(companyName || "");
    router.push(
      `/onboarding/setup?category=sirket&modules=${modules}&demo=${loadDemo}&company=${company}`
    );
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
            Şirketin için modülleri seç
          </h1>
          <p className="text-surface-muted">
            Hepsi seçili gelir; istemediklerini kaldır.
          </p>
        </div>

        {/* Şirket adı */}
        <div className="mb-5">
          <label className="block text-sm font-medium text-white mb-1.5" htmlFor="company-name">
            <Building2 className="w-4 h-4 inline mr-1.5" />
            Şirket Adı <span className="text-surface-muted font-normal">(opsiyonel)</span>
          </label>
          <input
            id="company-name"
            type="text"
            placeholder="Örnek A.Ş."
            value={companyName}
            onChange={(e) => setCompanyName(e.target.value)}
            className="w-full bg-white/5 border border-surface-border rounded-lg px-3 py-2.5 text-sm text-white placeholder:text-surface-muted focus:outline-none focus:border-finva-600/50 transition-colors"
          />
        </div>

        {/* Modüller */}
        <div className="space-y-3 mb-6">
          {SIRKET_MODULLER.map((mod, i) => {
            const isSelected = selected.has(mod.key);
            return (
              <motion.button
                key={mod.key}
                id={`sirket-module-${mod.key}`}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: i * 0.1 }}
                onClick={() => toggle(mod.key)}
                className={cn(
                  "w-full flex items-center gap-4 p-4 rounded-xl border transition-all duration-200 text-left",
                  isSelected
                    ? "bg-purple-600/10 border-purple-600/50"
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
                      ? "bg-purple-600 border-purple-600"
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
              id="sirket-demo-toggle"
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
                Gerçekçi şirket verileri yüklenir, istediğin zaman silebilirsin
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
            id="sirket-devam"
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
