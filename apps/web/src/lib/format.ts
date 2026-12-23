import type { Lang } from "./types";

const TZ = "Asia/Kolkata";

function locale(lang: Lang) {
  return lang === "hi" ? "hi-IN" : "en-IN";
}

export function fmtDateTime(iso: string, lang: Lang): string {
  return new Intl.DateTimeFormat(locale(lang), {
    timeZone: TZ, weekday: "short", day: "numeric", month: "short", hour: "numeric", minute: "2-digit",
  }).format(new Date(iso));
}

export function fmtDate(iso: string, lang: Lang): string {
  return new Intl.DateTimeFormat(locale(lang), { timeZone: TZ, day: "numeric", month: "long", year: "numeric" })
    .format(new Date(iso));
}

export function fmtTime(iso: string, lang: Lang): string {
  return new Intl.DateTimeFormat(locale(lang), { timeZone: TZ, hour: "numeric", minute: "2-digit" })
    .format(new Date(iso));
}

/** YYYY-MM-DD of the instant in India. */
export function istDay(iso: string): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit" })
    .format(new Date(iso));
}

export function fmtDayLabel(day: string, lang: Lang): { weekday: string; date: string } {
  const d = new Date(`${day}T12:00:00+05:30`);
  return {
    weekday: new Intl.DateTimeFormat(locale(lang), { timeZone: TZ, weekday: "short" }).format(d),
    date: new Intl.DateTimeFormat(locale(lang), { timeZone: TZ, day: "numeric", month: "short" }).format(d),
  };
}

export function fmtInr(n: number, lang: Lang): string {
  return new Intl.NumberFormat(locale(lang), { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(n);
}

export function titleCase(s: string): string {
  return s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}
