/**
 * TanStack Query API client ve hooks
 * Tüm backend iletişimi buradan yapılır.
 */

const BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// ─── Temel fetch wrapper ──────────────────────────────────────────────────────

async function apiFetch<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    credentials: "include",  // Cookie'leri otomatik gönder
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
    ...options,
  });

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Sunucu hatası" }));
    let errorMessage = "İstek başarısız";
    
    if (error.detail) {
      if (typeof error.detail === "string") {
        errorMessage = error.detail;
      } else if (Array.isArray(error.detail)) {
        errorMessage = error.detail.map((e: any) => e.msg).join(", ");
      } else if (typeof error.detail === "object" && error.detail.message) {
        errorMessage = error.detail.message;
        if (error.detail.errors && Array.isArray(error.detail.errors)) {
          errorMessage += " " + error.detail.errors.join(" ");
        }
      }
    }
    
    throw new Error(errorMessage);
  }

  return res.json();
}

// ─── Auth API ─────────────────────────────────────────────────────────────────

export interface RegisterData {
  email: string;
  password: string;
  full_name: string;
}

export interface LoginData {
  email: string;
  password: string;
}

export const authApi = {
  register: (data: RegisterData) =>
    apiFetch("/api/auth/register", { method: "POST", body: JSON.stringify(data) }),

  login: (data: LoginData) =>
    apiFetch("/api/auth/login", { method: "POST", body: JSON.stringify(data) }),

  logout: () =>
    apiFetch("/api/auth/logout", { method: "POST" }),

  refresh: () =>
    apiFetch("/api/auth/refresh", { method: "POST" }),

  me: () =>
    apiFetch("/api/auth/me"),
};

// ─── Onboarding API ───────────────────────────────────────────────────────────

export interface OnboardingSetupData {
  category: "bireysel" | "sirket";
  modules: string[];
  company_name?: string;
  load_demo_data?: boolean;
}

export const onboardingApi = {
  setup: (data: OnboardingSetupData) =>
    apiFetch("/api/onboarding/setup", { method: "POST", body: JSON.stringify(data) }),
};
