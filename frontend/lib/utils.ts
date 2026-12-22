import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

/**
 * Tailwind sınıflarını birleştirme yardımcısı.
 * shadcn/ui ile uyumlu.
 */
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

/**
 * Para birimini Türkçe formatında gösterir: ₺12.420,50
 */
export function formatCurrency(
  value: number,
  options?: Intl.NumberFormatOptions
): string {
  return new Intl.NumberFormat("tr-TR", {
    style: "currency",
    currency: "TRY",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
    ...options,
  }).format(value);
}

/** Liste ve kartlarda para: kuruş yoksa gösterilmez (₺12.420 / ₺12.420,50). */
export function money(value: number | string | null | undefined): string {
  const amount = Math.round((Number(value) || 0) * 100) / 100;
  const digits = Number.isInteger(amount) ? 0 : 2;
  return formatCurrency(amount, { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

/** Portfoy fiyatinin girildigi gun (eski kayitlarda olusturulma gunu). */
export function priceDate(row: { data: Record<string, any>; created_at: string }): string {
  return String(row.data.fiyat_tarihi ?? row.created_at).slice(0, 10);
}

/** Grafik ekseni: ₺32 bin */
export function moneyAxis(value: number): string {
  const sign = value < 0 ? "-" : "";
  const abs = Math.abs(value);
  return abs >= 1000 ? `${sign}₺${Math.round(abs / 1000)} bin` : `${sign}₺${Math.round(abs)}`;
}

/** Kısa tarih: bu yılsa "5 Oca", değilse "5 Oca 2027". */
export function shortDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  const date = new Date(`${iso.slice(0, 10)}T00:00:00`);
  return date.toLocaleDateString("tr-TR", {
    day: "numeric",
    month: "short",
    year: date.getFullYear() === new Date().getFullYear() ? undefined : "numeric",
  });
}

/**
 * Yüzde formatı: %2,89
 */
export function formatPercent(value: number): string {
  return new Intl.NumberFormat("tr-TR", {
    style: "percent",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value / 100);
}

/**
 * Tarih formatı: 15 Haz 2026
 */
export function formatDate(date: string | Date): string {
  const d = typeof date === "string" ? new Date(date) : date;
  return d.toLocaleDateString("tr-TR", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}
