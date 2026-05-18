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

// ─── Tables API ───────────────────────────────────────────────────────────────

export const tablesApi = {
  list: () => apiFetch<{ tables: any[] }>("/api/tables"),

  create: (data: { name: string; display_name: string; icon?: string; color?: string }) =>
    apiFetch("/api/tables", { method: "POST", body: JSON.stringify(data) }),

  update: (id: string, data: Partial<{ display_name: string; icon: string; color: string }>) =>
    apiFetch(`/api/tables/${id}`, { method: "PATCH", body: JSON.stringify(data) }),

  delete: (id: string) =>
    apiFetch(`/api/tables/${id}`, { method: "DELETE" }),

  // Kolonlar
  addColumn: (tableId: string, data: {
    name: string; display_name: string; data_type: string;
    is_required?: boolean; options?: string[];
  }) => apiFetch(`/api/tables/${tableId}/columns`, { method: "POST", body: JSON.stringify(data) }),

  updateColumn: (tableId: string, colId: string, data: Partial<{
    display_name: string; position: number; is_required: boolean; is_hidden: boolean;
  }>) => apiFetch(`/api/tables/${tableId}/columns/${colId}`, { method: "PATCH", body: JSON.stringify(data) }),

  deleteColumn: (tableId: string, colId: string) =>
    apiFetch(`/api/tables/${tableId}/columns/${colId}`, { method: "DELETE" }),

  // Satırlar
  getRows: (tableId: string, params?: {
    page?: number; limit?: number; sort?: string; order?: string; search?: string;
  }) => {
    const qs = new URLSearchParams();
    if (params?.page) qs.set("page", String(params.page));
    if (params?.limit) qs.set("limit", String(params.limit));
    if (params?.sort) qs.set("sort", params.sort);
    if (params?.order) qs.set("order", params.order);
    if (params?.search) qs.set("search", params.search);
    return apiFetch<{ rows: any[]; total: number; page: number; pages: number }>(
      `/api/tables/${tableId}/rows?${qs}`
    );
  },

  addRow: (tableId: string, data: Record<string, any>) =>
    apiFetch(`/api/tables/${tableId}/rows`, { method: "POST", body: JSON.stringify({ data }) }),

  updateRow: (tableId: string, rowId: string, data: Record<string, any>) =>
    apiFetch(`/api/tables/${tableId}/rows/${rowId}`, { method: "PATCH", body: JSON.stringify({ data }) }),

  deleteRow: (tableId: string, rowId: string) =>
    apiFetch(`/api/tables/${tableId}/rows/${rowId}`, { method: "DELETE" }),
};

// ─── Dashboard API ────────────────────────────────────────────────────────────

export const dashboardApi = {
  bireysel: () => apiFetch<any>("/api/dashboard/bireysel"),
  sirket: () => apiFetch<CompanyDashboardResponse>("/api/dashboard/sirket"),
};

export interface CompanyDashboardAlert {
  musteri: string;
  tutar: number;
  vade_tarihi: string;
  gecikme_gunu: number;
  risk: "orta" | "yuksek" | "kritik";
}

export interface CompanyPaymentItem {
  gider_adi: string;
  tutar: number;
  odeme_gunu: number;
  kategori?: string;
}

export interface CompanyCashflowMonth {
  ay: string;
  tahsilat: number;
  gider: number;
  net: number;
}

export interface CompanyDashboardResponse {
  bekleyen_tahsilat: number;
  bekleyen_fatura_sayisi: number;
  gecikmis_tahsilat: number;
  gecikmis_fatura_sayisi: number;
  aylik_gider_toplami: number;
  kasa_bakiyesi: number;
  nakit_acigi_riski: boolean;
  gecikme_uyarilari: CompanyDashboardAlert[];
  aylik_cashflow: CompanyCashflowMonth[];
  bu_hafta_odemeler: CompanyPaymentItem[];
}

// ─── Tools API ────────────────────────────────────────────────────────────────

export const toolsApi = {
  amortization: (data: { anapara: number; aylik_faiz_orani: number; vade_ay: number; baslangic_tarihi?: string }) =>
    apiFetch<any>("/api/tools/amortization", { method: "POST", body: JSON.stringify(data) }),

  payoffStrategy: (data: { ekstra_odeme: number; strateji: "avalanche" | "snowball" }) =>
    apiFetch<any>("/api/tools/payoff-strategy", { method: "POST", body: JSON.stringify(data) }),

  earlyPayoff: (data: { erken_odeme: number; kredi_id?: string; kalan_bakiye?: number; aylik_faiz_orani?: number; kalan_taksit?: number }) =>
    apiFetch<any>("/api/tools/early-payoff", { method: "POST", body: JSON.stringify(data) }),

  portfolioReturn: () =>
    apiFetch<any>("/api/tools/portfolio-return", { method: "POST" }),

  scenario: (data: { varlik_sembol: string; degisim_yuzdesi: number }) =>
    apiFetch<any>("/api/tools/scenario", { method: "POST", body: JSON.stringify(data) }),

  maasHesapla: (data: { brut_maas: number }) =>
    apiFetch<any>("/api/tools/maas-hesapla", { method: "POST", body: JSON.stringify(data) }),

  cashflowProjection: (data: { baslangic_kasasi: number; gun_sayisi?: number }) =>
    apiFetch<CashflowProjectionResponse>("/api/tools/cashflow-projection", { method: "POST", body: JSON.stringify(data) }),
};

export interface CashflowProjectionDay {
  tarih: string;
  giris: number;
  cikis: number;
  net: number;
  kumulatif: number;
}

export interface CashflowProjectionResponse {
  gunluk_bakiye: CashflowProjectionDay[];
  nakit_acigi_var_mi: boolean;
  acik_gunler: string[];
  min_bakiye: CashflowProjectionDay | null;
  max_bakiye: CashflowProjectionDay | null;
}

