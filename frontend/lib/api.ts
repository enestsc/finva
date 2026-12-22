// Boş BASE_URL → fetch("/api/...") → Next.js rewrite proxy → Railway
// Cookie Vercel domain'ine yazılır, middleware görebilir
const BASE_URL = "";

// Aynı anda düşen istekler tek bir yenileme çağrısını paylaşır.
// Yalnızca 401 oturumun bittiği anlamına gelir; 429 veya sunucu hatası çıkış yaptırmaz.
type Refresh = "ok" | "expired" | "error";
let refreshing: Promise<Refresh> | null = null;

function refreshSession(): Promise<Refresh> {
  refreshing ??= fetch(`${BASE_URL}/api/auth/refresh`, { method: "POST", credentials: "include" })
    .then((r): Refresh => (r.ok ? "ok" : r.status === 401 ? "expired" : "error"))
    .catch((): Refresh => "error")
    .finally(() => {
      refreshing = null;
    });
  return refreshing;
}

export async function fetchWithSession(path: string, options?: RequestInit): Promise<Response> {
  const request = () => fetch(`${BASE_URL}${path}`, {
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
    ...options,
  });

  const response = await request();
  if (response.status !== 401 || /\/api\/auth\/(login|register|refresh|logout)/.test(path)) return response;
  const refreshed = await refreshSession();
  if (refreshed === "ok") return request();
  if (refreshed === "error") return response;

  // Oturum gerçekten bitti: kalıcı durumu temizle ve girişe dön.
  if (typeof window !== "undefined") {
    await fetch(`${BASE_URL}/api/auth/logout`, { method: "POST", credentials: "include" }).catch(() => {});
    window.localStorage.removeItem("finva-auth");
    window.location.assign("/login");
  }
  return response;
}

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetchWithSession(path, options);

  if (!response.ok) {
    if ([502, 503, 504].includes(response.status)) {
      throw new Error("Sunucu uyanıyor. Yaklaşık bir dakika sonra tekrar dene.");
    }
    const error = await response.json().catch(() => ({ detail: "Sunucu hatasi" }));
    let message = "Istek basarisiz";
    if (typeof error?.detail === "string") {
      message = error.detail;
    } else if (Array.isArray(error?.detail)) {
      message = error.detail.map((item: { msg?: string }) => item.msg || "Hata").join(", ");
    }
    throw new Error(message);
  }

  return response.json();
}

export interface RegisterData {
  email: string;
  password: string;
  full_name: string;
}

export interface LoginData {
  email: string;
  password: string;
}

export interface OnboardingSetupData {
  category: "bireysel" | "sirket";
  modules: string[];
  company_name?: string;
  load_demo_data?: boolean;
}

export interface TableColumn {
  id: string;
  name: string;
  display_name: string;
  data_type: string;
  is_required: boolean;
  is_primary: boolean;
  position: number;
  options?: string[] | null;
  is_hidden: boolean;
}

export interface WorkspaceTable {
  id: string;
  name: string;
  display_name: string;
  icon: string;
  color: string;
  row_count: number;
  is_system: boolean;
  columns: TableColumn[];
}

export interface RowData {
  id: string;
  data: Record<string, any>;
  created_at: string;
  updated_at: string;
}

export interface RowsResponse {
  rows: RowData[];
  total: number;
  page: number;
  pages: number;
}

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

export interface CashflowProjectionDay {
  tarih: string;
  giris: number;
  cikis: number;
  net: number;
  kumulatif: number;
}

export interface CashflowProjectionListItem {
  tutar: number;
  aciklama: string;
  beklenen_tarih?: string;
  odeme_tarihi?: string;
}

export interface CashflowProjectionResponse {
  gunluk_bakiye: CashflowProjectionDay[];
  nakit_acigi_var_mi: boolean;
  acik_gunler: string[];
  min_bakiye: CashflowProjectionDay | null;
  max_bakiye: CashflowProjectionDay | null;
  oneri: string;
  beklenen_tahsilatlar: CashflowProjectionListItem[];
  planlanan_odemeler: CashflowProjectionListItem[];
}

export interface ApprovalRecord {
  id: string;
  action: "UPDATE" | "DELETE";
  table_id: string | null;
  row_id: string | null;
  change_data: Record<string, any>;
  explanation: string;
  status: "pending" | "approved" | "rejected";
  created_at: string;
  responded_at?: string | null;
  table_display_name?: string | null;
}

export interface AppNotification {
  id: string;
  type: string;
  title: string;
  body: string;
  priority: string;
  is_read: boolean;
  action_url?: string | null;
  metadata?: Record<string, any>;
  created_at: string;
  read_at?: string | null;
}

export interface ApprovalCreateResponse {
  approval_id: string;
  status: "pending";
  created_at: string;
  row_preview: Record<string, any>;
  change_data: Record<string, any>;
  table_display_name: string;
  explanation: string;
}

export interface DelayAnalysisItem {
  musteri: string;
  fatura_sayisi: number;
  gecikmis_fatura_sayisi: number;
  toplam_tutar: number;
  gecikmis_tutar: number;
  ortalama_gecikme_gunu: number;
  risk: "dusuk" | "orta" | "yuksek";
  faturalar: Array<{
    fatura_no: string;
    durum: string;
    vade_tarihi: string;
    tutar: number;
    gecikme_gunu: number;
  }>;
}

export const authApi = {
  register: (data: RegisterData) =>
    apiFetch("/api/auth/register", { method: "POST", body: JSON.stringify(data) }),
  login: (data: LoginData) =>
    apiFetch("/api/auth/login", { method: "POST", body: JSON.stringify(data) }),
  logout: () => apiFetch("/api/auth/logout", { method: "POST" }),
  refresh: () => apiFetch("/api/auth/refresh", { method: "POST" }),
  me: () => apiFetch("/api/auth/me"),
  changePassword: (current_password: string, new_password: string) =>
    apiFetch<{ message: string }>("/api/auth/password", { method: "POST", body: JSON.stringify({ current_password, new_password }) }),
  deleteAccount: (password: string) =>
    apiFetch("/api/auth/delete-account", { method: "POST", body: JSON.stringify({ password, confirm: true }) }),
  exportData: async () => {
    const response = await fetchWithSession("/api/auth/export");
    if (!response.ok) throw new Error("Veriler indirilemedi.");
    const link = document.createElement("a");
    link.href = URL.createObjectURL(await response.blob());
    link.download = "finva-verilerim.json";
    link.click();
    URL.revokeObjectURL(link.href);
  },
};

export const onboardingApi = {
  setup: (data: OnboardingSetupData) =>
    apiFetch("/api/onboarding/setup", { method: "POST", body: JSON.stringify(data) }),
};

export const tablesApi = {
  list: () => apiFetch<{ tables: WorkspaceTable[] }>("/api/tables"),
  getRows: (
    tableId: string,
    params?: { page?: number; limit?: number; sort?: string; order?: string; search?: string },
  ) => {
    const query = new URLSearchParams();
    if (params?.page) query.set("page", String(params.page));
    if (params?.limit) query.set("limit", String(params.limit));
    if (params?.sort) query.set("sort", params.sort);
    if (params?.order) query.set("order", params.order);
    if (params?.search) query.set("search", params.search);
    return apiFetch<RowsResponse>(`/api/tables/${tableId}/rows?${query.toString()}`);
  },
  getRowsByName: (
    tableName: string,
    params?: { page?: number; limit?: number; sort?: string; order?: string; search?: string },
  ) => {
    const query = new URLSearchParams();
    if (params?.page) query.set("page", String(params.page));
    if (params?.limit) query.set("limit", String(params.limit));
    if (params?.sort) query.set("sort", params.sort);
    if (params?.order) query.set("order", params.order);
    if (params?.search) query.set("search", params.search);
    return apiFetch<RowsResponse>(`/api/tables/by-name/${tableName}/rows?${query.toString()}`);
  },
  addRow: (tableId: string, data: Record<string, any>) =>
    apiFetch<RowData>(`/api/tables/${tableId}/rows`, {
      method: "POST",
      body: JSON.stringify({ data }),
    }),
  updateRow: (tableId: string, rowId: string, data: Record<string, any>) =>
    apiFetch<RowData>(`/api/tables/${tableId}/rows/${rowId}`, {
      method: "PATCH",
      body: JSON.stringify({ data }),
    }),
  deleteRow: (tableId: string, rowId: string) =>
    apiFetch(`/api/tables/${tableId}/rows/${rowId}`, { method: "DELETE" }),
};

export const dashboardApi = {
  bireysel: () => apiFetch<any>("/api/dashboard/bireysel"),
  sirket: () => apiFetch<CompanyDashboardResponse>("/api/dashboard/sirket"),
};

export const toolsApi = {
  amortization: (data: { anapara: number; aylik_faiz_orani: number; vade_ay: number; baslangic_tarihi?: string }) =>
    apiFetch("/api/tools/amortization", { method: "POST", body: JSON.stringify(data) }),
  payoffStrategy: (data: { ekstra_odeme: number; strateji: "avalanche" | "snowball" }) =>
    apiFetch("/api/tools/payoff-strategy", { method: "POST", body: JSON.stringify(data) }),
  earlyPayoff: (data: {
    erken_odeme: number;
    kredi_id?: string;
    kalan_bakiye?: number;
    aylik_faiz_orani?: number;
    kalan_taksit?: number;
  }) => apiFetch("/api/tools/early-payoff", { method: "POST", body: JSON.stringify(data) }),
  portfolioReturn: () => apiFetch("/api/tools/portfolio-return", { method: "POST" }),
  scenario: (data: { varlik_sembol: string; degisim_yuzdesi: number }) =>
    apiFetch("/api/tools/scenario", { method: "POST", body: JSON.stringify(data) }),
  maasHesapla: (data: { brut_maas: number }) =>
    apiFetch<any>("/api/tools/maas-hesapla", { method: "POST", body: JSON.stringify(data) }),
  cashflowProjection: (data: { baslangic_kasasi: number; gun_sayisi?: number }) =>
    apiFetch<CashflowProjectionResponse>("/api/tools/cashflow-projection", {
      method: "POST",
      body: JSON.stringify(data),
    }),
};

export const approvalsApi = {
  list: (statusFilter?: string) =>
    apiFetch<{ approvals: ApprovalRecord[] }>(
      `/api/approvals${statusFilter ? `?status_filter=${encodeURIComponent(statusFilter)}` : ""}`,
    ),
  create: (data: {
    action: "UPDATE" | "DELETE";
    table_id: string;
    row_id: string;
    change_data: Record<string, any>;
    explanation: string;
  }) => apiFetch<ApprovalCreateResponse>("/api/approvals", { method: "POST", body: JSON.stringify(data) }),
  respond: (approvalId: string, approved: boolean) =>
    apiFetch<{ approval_id: string; approved: boolean; status: string; message: string }>(
      `/api/approvals/${approvalId}/respond`,
      { method: "POST", body: JSON.stringify({ approved }) },
    ),
};

export const companyApi = {
  gecikmeAnalizi: () => apiFetch<{ analiz: DelayAnalysisItem[] }>("/api/company/faturalar/gecikme-analizi"),
};

export const notificationsApi = {
  list: () => apiFetch<{ notifications: AppNotification[] }>("/api/notifications"),
  markAsRead: (notificationId: string) =>
    apiFetch<{ message: string }>(`/api/notifications/${notificationId}/read`, { method: "PATCH" }),
  markAllAsRead: () =>
    apiFetch<{ message: string }>("/api/notifications/read-all", { method: "PATCH" }),
};

export interface FinanceRow {
  id: string;
  [key: string]: any;
}

export interface RecurringItem {
  aciklama: string;
  tur: "Gelir" | "Gider";
  kategori: string | null;
  tutar: number;
  tarih: string;
  odeme_kaynagi: string | null;
  bakiyeye_isle: boolean;
  tekrar: "Aylık";
}

export interface FinanceSummary {
  bekleyen_tekrarlar: RecurringItem[];
  ay: string;
  harcama: {
    harcanan: number;
    butce: number;
    kalan: number | null;
    degisim_pct: number | null;
    seri: Array<{ gun: number; toplam: number }>;
    kategoriler: Array<{ ad: string; tutar: number }>;
    gelir: number;
  };
  son_harcamalar: FinanceRow[];
  abonelik_uyarisi: { adet: number; aylik_tasarruf: number; adlar: string[] };
  banka: { toplam: number; bankalar: Array<{ banka: string; bakiye: number }> };
  kartlar: Array<{
    id: string;
    kart_adi: string;
    kullanilabilir: number | null;
    kesim_tarihi: string | null;
    son_odeme: string | null;
    kalan_gun: number | null;
  }>;
  yaklasan: Array<{ tip: "kart" | "kesim" | "kredi" | "abonelik"; ad: string; tutar: number; tarih: string; kalan_gun: number }>;
  varlik: { banka: number; yatirim: number; kart_borcu: number; kredi_borcu: number; net: number };
}

export const financeApi = {
  summary: (month?: string) =>
    apiFetch<FinanceSummary>(`/api/finance/summary${month ? `?month=${month}` : ""}`),
  setBudget: (aylik_butce: number) =>
    apiFetch("/api/finance/budget", { method: "PUT", body: JSON.stringify({ aylik_butce }) }),
  payCard: (card_id: string, account_id: string, tutar: number) =>
    apiFetch("/api/finance/card-payment", { method: "POST", body: JSON.stringify({ card_id, account_id, tutar }) }),
  downloadCsv: async () => {
    const response = await fetchWithSession("/api/finance/export.csv");
    if (!response.ok) throw new Error("Dışa aktarılamadı.");
    const link = document.createElement("a");
    link.href = URL.createObjectURL(await response.blob());
    link.download = "finva-hareketler.csv";
    link.click();
    URL.revokeObjectURL(link.href);
  },
};
