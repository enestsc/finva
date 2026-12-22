"use client";

import { Suspense, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Sparkles, Eye, EyeOff, Loader2, AlertCircle } from "lucide-react";
import { authApi } from "@/lib/api";
import { useAuthStore } from "@/lib/store";

const loginSchema = z.object({
  email: z.string().email("Geçerli bir email adresi girin"),
  password: z.string().min(1, "Şifre gereklidir"),
});

type LoginForm = z.infer<typeof loginSchema>;

function LoginContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  // Yalnizca site ici yollar: "//baska.site" acik yonlendirme olur.
  const requested = searchParams.get("redirect") || "";
  const redirect = /^\/(?![\/\\])/.test(requested) && requested !== "/" ? requested : null;
  const { setAuth } = useAuthStore();
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginForm>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (data: LoginForm) => {
    setError(null);
    try {
      const res = await authApi.login(data) as { user: any; workspace: any };
      setAuth(res.user, res.workspace);
      router.push(res.workspace ? (redirect ?? `/${res.workspace.category}`) : "/onboarding/category");
    } catch (err: any) {
      setError(err.message || "Giriş başarısız. Lütfen tekrar deneyin.");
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
        <h1 className="text-2xl font-semibold text-white">Hoş Geldiniz</h1>
        <p className="text-surface-muted mt-1">Hesabınıza giriş yapın</p>
      </div>

      {/* Form kartı */}
      <div className="bg-surface-card border border-surface-border rounded-2xl p-6 space-y-4">
        {error && (
          <div className="flex items-center gap-2 p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-red-400 text-sm">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          {/* Email */}
          <div>
            <label className="block text-sm font-medium text-white mb-1.5" htmlFor="login-email">
              Email
            </label>
            <input
              id="login-email"
              type="email"
              autoComplete="email"
              placeholder="ornek@finva.app"
              className="w-full bg-white/5 border border-surface-border rounded-lg px-3 py-2.5 text-sm text-white placeholder:text-surface-muted focus:outline-none focus:border-finva-600/50 transition-colors"
              {...register("email")}
            />
            {errors.email && (
              <p className="text-xs text-red-400 mt-1">{errors.email.message}</p>
            )}
          </div>

          {/* Şifre */}
          <div>
            <label className="block text-sm font-medium text-white mb-1.5" htmlFor="login-password">
              Şifre
            </label>
            <div className="relative">
              <input
                id="login-password"
                type={showPassword ? "text" : "password"}
                autoComplete="current-password"
                placeholder="••••••••"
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
            {errors.password && (
              <p className="text-xs text-red-400 mt-1">{errors.password.message}</p>
            )}
          </div>

          {/* Submit */}
          <button
            id="login-submit"
            type="submit"
            disabled={isSubmitting}
            className="w-full btn-primary flex items-center justify-center gap-2 py-2.5"
          >
            {isSubmitting ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Giriş yapılıyor...
              </>
            ) : (
              "Giriş Yap"
            )}
          </button>
        </form>
      </div>

      {/* Kayıt linki */}
      <p className="text-center text-sm text-surface-muted">
        Hesabınız yok mu?{" "}
        <Link href="/register" className="text-finva-400 hover:text-finva-300 font-medium transition-colors">
          Kayıt Ol
        </Link>
      </p>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense>
      <LoginContent />
    </Suspense>
  );
}
