/** Times are stored and sent in UTC; the UI shows them in IST. */

export const IST = "Asia/Kolkata";

/** `5 Dec, 14:32 IST` (adds the year when it isn't the current year). */
export function formatIST(iso: string, now: Date = new Date()): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "—";
  const sameYear =
    new Intl.DateTimeFormat("en-IN", { timeZone: IST, year: "numeric" }).format(d) ===
    new Intl.DateTimeFormat("en-IN", { timeZone: IST, year: "numeric" }).format(now);
  const text = new Intl.DateTimeFormat("en-IN", {
    timeZone: IST,
    day: "numeric",
    month: "short",
    year: sameYear ? undefined : "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).format(d);
  return `${text} IST`;
}

/** `just now`, `5 min ago`, `3 h ago`, `2 d ago`; falls back to an IST date after a week. */
export function formatRelative(iso: string, now: Date = new Date()): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "—";
  const seconds = Math.round((now.getTime() - d.getTime()) / 1000);
  if (seconds < 0) return formatIST(iso, now);
  if (seconds < 60) return "just now";
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours} h ago`;
  const days = Math.floor(hours / 24);
  if (days < 7) return `${days} d ago`;
  return formatIST(iso, now);
}
