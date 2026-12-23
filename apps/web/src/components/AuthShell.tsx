"use client";

import { ShieldCheck } from "lucide-react";
import { useI18n } from "@/lib/i18n";

export function AuthShell({ title, children }: { title: string; children: React.ReactNode }) {
  const { t } = useI18n();
  return (
    <div className="container-page grid max-w-5xl items-start gap-10 py-12 md:grid-cols-2">
      <div className="hidden space-y-4 md:block">
        <h2 className="text-3xl font-bold leading-tight tracking-tight">{t("home.title")}</h2>
        <p className="text-slate-600">{t("home.subtitle")}</p>
        <ul className="space-y-3 pt-2">
          {(["home.trust1", "home.trust2", "home.trust3"] as const).map((k) => (
            <li key={k} className="flex items-center gap-2.5 font-medium">
              <ShieldCheck className="size-5 text-brand-600" aria-hidden /> {t(k)}
            </li>
          ))}
        </ul>
      </div>
      <div className="card p-7 sm:p-8">
        <h1 className="mb-6 text-2xl font-bold tracking-tight">{title}</h1>
        {children}
      </div>
    </div>
  );
}

export function OtpInput({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  const { t } = useI18n();
  return (
    <div>
      <label className="label" htmlFor="otp">{t("auth.otp")}</label>
      <input id="otp" className="input text-center text-2xl font-semibold tracking-[0.5em]" inputMode="numeric"
        autoComplete="one-time-code" maxLength={6} value={value}
        onChange={(e) => onChange(e.target.value.replace(/\D/g, ""))} autoFocus />
    </div>
  );
}
