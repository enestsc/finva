"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { Sparkles, User, Building2, ArrowRight } from "lucide-react";
import { cn } from "@/lib/utils";

interface CategoryCard {
  key: "bireysel" | "sirket";
  icon: typeof User;
  emoji: string;
  title: string;
  description: string;
  features: string[];
  color: string;
  borderColor: string;
}

const CATEGORIES: CategoryCard[] = [
  {
    key: "bireysel",
    icon: User,
    emoji: "🧑",
    title: "Bireysel",
    description: "Kişisel finanslarınızı yönetin",
    features: ["Borç & Kredi Takibi", "Yatırım Portföyü", "Kişisel Bütçe"],
    color: "from-blue-600/20 to-blue-900/10",
    borderColor: "border-blue-500/30 hover:border-blue-500/60",
  },
  {
    key: "sirket",
    icon: Building2,
    emoji: "🏢",
    title: "Şirket",
    description: "KOBİ ve girişimler için iş finansı",
    features: ["Fatura & Tahsilat", "Nakit Akışı", "Personel & Maaş"],
    color: "from-purple-600/20 to-purple-900/10",
    borderColor: "border-purple-500/30 hover:border-purple-500/60",
  },
];

export default function OnboardingCategoryPage() {
  const router = useRouter();
  const [selected, setSelected] = useState<"bireysel" | "sirket" | null>(null);

  const handleSelect = (key: "bireysel" | "sirket") => {
    setSelected(key);
    setTimeout(() => {
      router.push(`/onboarding/${key}`);
    }, 300);
  };

  return (
    <div className="min-h-screen bg-surface flex items-center justify-center p-6">
      <div className="w-full max-w-2xl">
        {/* Header */}
        <div className="text-center mb-10">
          <div className="inline-flex items-center gap-2 mb-6">
            <div className="w-10 h-10 rounded-xl bg-finva-600 flex items-center justify-center">
              <Sparkles className="w-5 h-5 text-white" />
            </div>
            <span className="text-2xl font-semibold text-white">Finva</span>
          </div>
          <h1 className="text-3xl font-bold text-white mb-3">
            Finva'ya Hoş Geldiniz! 🎉
          </h1>
          <p className="text-surface-muted text-lg">
            Finansal yolculuğunuza başlamadan önce size en uygun deneyimi hazırlayalım.
          </p>
        </div>

        {/* Kategori kartları */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {CATEGORIES.map((cat, i) => (
            <motion.button
              key={cat.key}
              id={`category-${cat.key}`}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.1 }}
              onClick={() => handleSelect(cat.key)}
              className={cn(
                "relative p-6 rounded-2xl border bg-gradient-to-br text-left transition-all duration-200",
                "hover:scale-[1.02] active:scale-[0.98]",
                cat.color,
                cat.borderColor,
                selected === cat.key && "scale-[0.98] opacity-75"
              )}
            >
              {/* İkon */}
              <div className="text-4xl mb-4">{cat.emoji}</div>

              <h2 className="text-xl font-bold text-white mb-1">{cat.title}</h2>
              <p className="text-surface-muted text-sm mb-4">{cat.description}</p>

              {/* Özellikler */}
              <ul className="space-y-2">
                {cat.features.map((f) => (
                  <li key={f} className="flex items-center gap-2 text-sm text-white/70">
                    <span className="w-1.5 h-1.5 rounded-full bg-current shrink-0" />
                    {f}
                  </li>
                ))}
              </ul>

              {/* Arrow */}
              <div className="absolute bottom-5 right-5 text-white/50">
                <ArrowRight className="w-5 h-5" />
              </div>
            </motion.button>
          ))}
        </div>

        <p className="text-center text-xs text-surface-muted mt-6">
          İstediğiniz zaman kategori ve modül değiştirebilirsiniz
        </p>
      </div>
    </div>
  );
}
