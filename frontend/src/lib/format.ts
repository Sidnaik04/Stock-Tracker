/** Number and money formatting. ₹ uses Indian digit grouping (1,23,456.00); $ uses US grouping. */

import type { Decimal } from "./types";

const SYMBOLS: Record<string, string> = { INR: "₹", USD: "$" };
const LOCALES: Record<string, string> = { INR: "en-IN", USD: "en-US" };

function toNumber(value: Decimal | number | null | undefined): number | null {
  if (value === null || value === undefined || value === "") return null;
  const n = typeof value === "number" ? value : Number(value);
  return Number.isFinite(n) ? n : null;
}

export function currencySymbol(currency: string): string {
  return SYMBOLS[currency] ?? `${currency} `;
}

/** `₹2,950.00`, `$1,234.50`. Returns an em dash for missing values. */
export function formatMoney(value: Decimal | number | null | undefined, currency: string): string {
  const n = toNumber(value);
  if (n === null) return "—";
  const locale = LOCALES[currency] ?? "en-US";
  const body = new Intl.NumberFormat(locale, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Math.abs(n));
  return `${n < 0 ? "-" : ""}${currencySymbol(currency)}${body}`;
}

/** Signed change: `+12.30` / `-4.05`, grouped for the currency's locale. */
export function formatSigned(value: Decimal | number | null | undefined, currency = "USD"): string {
  const n = toNumber(value);
  if (n === null) return "—";
  const body = new Intl.NumberFormat(LOCALES[currency] ?? "en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Math.abs(n));
  return `${n > 0 ? "+" : n < 0 ? "-" : ""}${body}`;
}

/** `+1.84%` / `-0.30%` / `0.00%`. */
export function formatPercent(value: Decimal | number | null | undefined): string {
  const n = toNumber(value);
  if (n === null) return "—";
  const sign = n > 0 ? "+" : n < 0 ? "-" : "";
  return `${sign}${Math.abs(n).toFixed(2)}%`;
}

export type Direction = "up" | "down" | "flat";

export function direction(value: Decimal | number | null | undefined): Direction {
  const n = toNumber(value);
  if (n === null || n === 0) return "flat";
  return n > 0 ? "up" : "down";
}
