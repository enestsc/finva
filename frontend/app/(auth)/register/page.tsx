"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Sparkles, Eye, EyeOff, Loader2, AlertCircle, CheckCircle2 } from "lucide-react";
import { authApi } from "@/lib/api";
import { useAuthStore } from "@/lib/store";

const registerSchema = z.object({
  full_name: z.string().min(2, "İsim en az 2 karakter olmalıdır").max(100),
  email: z.string().email("Geçerli bir email adresi girin"),
  password: z
    .string()
    .min(8, "En az 8 karakter")
    .regex(/[A-Z]/, "En az bir büyük harf")
    .regex(/[a-z]/, "En az bir küçük harf")
    .regex(/\d/, "En az bir rakam")
    .regex(/[!@#$%^&*()_+\-=\[\]{}|;':\",./<>?]/, "En az bir özel karakter"),
  confirm_password: z.string(),
}).refine((data) => data.password === data.confirm_password, {
  message: "Şifreler eşleşmiyor",
  path: ["confirm_password"],
});

type RegisterForm = z.infer<typeof registerSchema>;

const PASSWORD_RULES = [
  { label: "En az 8 karakter", test: (p: string) => p.length >= 8 },
  { label: "Büyük harf", test: (p: string) => /[A-Z]/.test(p) },
  { label: "Küçük harf", test: (p: string) => /[a-z]/.test(p) },
  { label: "Rakam", test: (p: string) => /\d/.test(p) },
  { label: "Özel karakter", test: (p: string) => /[!@#$%^&*]/.test(p) },
];

export default function RegisterPage() {
  const router = useRouter();
  const { setAuth } = useAuthStore();
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [passwordValue, setPasswordValue] = useState("");

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<RegisterForm>({
    resolver: zodResolver(registerSchema),
  });

  const watchedPassword = watch("password", "");

  const onSubmit = async (data: RegisterForm) => {
    setError(null);
    try {
      const res = await authApi.register({
        email: data.email,
        password: data.password,
        full_name: data.full_name,
      }) as { user: any; workspace: any };
      setAuth(res.user, res.workspace);
      router.push("/onboarding/category");
    } catch (err: any) {
      setError(err.message || "Kayıt başarısız. Lütfen tekrar deneyin.");
    }
  };

  return (
    <div className="space-y-6">
      {/* Logo */}
      <div className="text-center">
        <div className="inline-flex items-center gap-2 mb-6">
          <div className="w-10 h-10 rounded-xl bg-finva-600 flex items-center justify-center">
            <Sparkles className="w-5 h-5 text-white" />
          </div>
          <span className="text-2xl font-semibold text-white">Finva</span>
        </div>
        <h1 className="text-2xl font-semibold text-white">Hesap Oluşturun</h1>
        <p className="text-surface-muted mt-1">Finava ile finansal yolculuğunuzu başlatın</p>
      </div>

      {/* Form */}
      <div className="bg-surface-card border border-surface-border rounded-2xl p-6 space-y-4">
        {error && (
          <div className="flex items-center gap-2 p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-red-400 text-sm">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          {/* Ad Soyad */}
          <div>
            <label className="block text-sm font-medium text-white mb-1.5" htmlFor="reg-name">
              Ad Soyad
            </label>
            <input
              id="reg-name"
              type="text"
              autoComplete="name"
              placeholder="Ahmet Yılmaz"
              className="w-full bg-white/5 border border-surface-border rounded-lg px-3 py-2.5 text-sm text-white placeholder:text-surface-muted focus:outline-none focus:border-finva-600/50 transition-colors"
              {...register("full_name")}
            />
            {errors.full_name && (
              <p className="text-xs text-red-400 mt-1">{errors.full_name.message}</p>
            )}
          </div>

          {/* Email */}
          <div>
            <label className="block text-sm font-medium text-white mb-1.5" htmlFor="reg-email">
              Email
            </label>
            <input
              id="reg-email"
              type="email"
              autoComplete="email"
              placeholder="ahmet@sirket.com"
              className="w-full bg-white/5 border border-surface-border rounded-lg px-3 py-2.5 text-sm text-white placeholder:text-surface-muted focus:outline-none focus:border-finva-600/50 transition-colors"
              {...register("email")}
            />
            {errors.email && (
              <p className="text-xs text-red-400 mt-1">{errors.email.message}</p>
            )}
          </div>

          {/* Şifre */}
          <div>
            <label className="block text-sm font-medium text-white mb-1.5" htmlFor="reg-password">
              Şifre
            </label>
            <div className="relative">
              <input
                id="reg-password"
                type={showPassword ? "text" : "password"}
                autoComplete="new-password"
                placeholder="En az 8 karakter"
                className="w-full bg-white/5 border border-surface-border rounded-lg px-3 py-2.5 pr-10 text-sm text-white placeholder:text-surface-muted focus:outline-none focus:border-finva-600/50 transition-colors"
                {...register("password")}
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-surface-muted hover:text-white transition-colors"
              >
                {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>

            {/* Şifre güç göstergesi */}
            {watchedPassword && (
              <div className="mt-2 grid grid-cols-2 gap-1">
                {PASSWORD_RULES.map((rule) => {
                  const passed = rule.test(watchedPassword);
                  return (
                    <div key={rule.label} className="flex items-center gap-1.5">
                      <CheckCircle2
                        className={`w-3 h-3 ${passed ? "text-positive" : "text-surface-muted"}`}
                      />
                      <span className={`text-xs ${passed ? "text-positive" : "text-surface-muted"}`}>
                        {rule.label}
                      </span>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* Şifre onay */}
          <div>
            <label className="block text-sm font-medium text-white mb-1.5" htmlFor="reg-confirm">
              Şifre Tekrar
            </label>
            <input
              id="reg-confirm"
              type="password"
              autoComplete="new-password"
              placeholder="••••••••"
              className="w-full bg-white/5 border border-surface-border rounded-lg px-3 py-2.5 text-sm text-white placeholder:text-surface-muted focus:outline-none focus:border-finva-600/50 transition-colors"
              {...register("confirm_password")}
            />
            {errors.confirm_password && (
              <p className="text-xs text-red-400 mt-1">{errors.confirm_password.message}</p>
            )}
          </div>

          <button
            id="register-submit"
            type="submit"
            disabled={isSubmitting}
            className="w-full btn-primary flex items-center justify-center gap-2 py-2.5"
          >
            {isSubmitting ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Hesap oluşturuluyor...
              </>
            ) : (
              "Hesap Oluştur"
            )}
          </button>
        </form>
      </div>

      <p className="text-center text-sm text-surface-muted">
        Zaten hesabınız var mı?{" "}
        <Link href="/login" className="text-finva-400 hover:text-finva-300 font-medium transition-colors">
          Giriş Yap
        </Link>
      </p>
    </div>
  );
}
