"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";
import { AuthShell, OtpInput } from "@/components/AuthShell";
import { Alert } from "@/components/ui";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import type { Lang, OtpSent, TokenResponse } from "@/lib/types";
import { safeNext } from "@/lib/nav";

export function RegisterForm() {
  const { t, lang, setLang } = useI18n();
  const { signIn } = useAuth();
  const router = useRouter();
  const params = useSearchParams();

  const [form, setForm] = useState({ full_name: "", phone: "", email: "", password: "", preferred_language: lang as Lang, accept_terms: false });
  const [sent, setSent] = useState<OtpSent | null>(null);
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const set = <K extends keyof typeof form>(k: K, v: (typeof form)[K]) => setForm((f) => ({ ...f, [k]: v }));

  async function run(fn: () => Promise<void>) {
    setBusy(true);
    setError(null);
    setInfo(null);
    try {
      await fn();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const register = (e: React.FormEvent) => {
    e.preventDefault();
    run(async () => {
      const res = await api<OtpSent>("/auth/register", {
        method: "POST",
        body: { ...form, email: form.email.trim() || null },
      });
      setSent(res);
    });
  };

  const verify = (e: React.FormEvent) => {
    e.preventDefault();
    run(async () => {
      const res = await api<TokenResponse>("/auth/verify-otp", { method: "POST", body: { phone: form.phone, code } });
      signIn(res);
      setLang(res.user.preferred_language);
      router.push(safeNext(params.get("next")));
    });
  };

  const resend = () =>
    run(async () => {
      const res = await api<OtpSent>("/auth/request-otp", { method: "POST", body: { phone: form.phone } });
      setSent(res);
      setInfo(res.message);
    });

  if (sent) {
    return (
      <AuthShell title={t("auth.otpTitle")}>
        <form onSubmit={verify} className="space-y-4">
          <p className="text-slate-600">{t("auth.otpBody")} <strong className="text-navy-800">+91 {form.phone.replace(/\D/g, "").slice(-10)}</strong></p>
          {sent.dev_otp && <Alert kind="info">{t("auth.devOtp")} <strong className="font-mono text-base">{sent.dev_otp}</strong></Alert>}
          <OtpInput value={code} onChange={setCode} />
          {error && <Alert>{error}</Alert>}
          {info && <Alert kind="success">{info}</Alert>}
          <button className="btn-primary w-full" disabled={busy || code.length < 6}>{t("auth.verify")}</button>
          <button type="button" className="btn-ghost w-full" onClick={resend} disabled={busy}>{t("auth.resend")}</button>
        </form>
      </AuthShell>
    );
  }

  return (
    <AuthShell title={t("auth.registerTitle")}>
      <form onSubmit={register} className="space-y-4">
        <div>
          <label className="label" htmlFor="name">{t("auth.fullName")}</label>
          <input id="name" className="input" autoComplete="name" required minLength={2} value={form.full_name}
            onChange={(e) => set("full_name", e.target.value)} />
        </div>
        <div>
          <label className="label" htmlFor="phone">{t("auth.mobile")}</label>
          <div className="flex">
            <span className="flex items-center rounded-l-xl border border-r-0 border-slate-300 bg-slate-50 px-3 text-slate-600">+91</span>
            <input id="phone" className="input rounded-l-none" inputMode="tel" autoComplete="tel-national" required
              value={form.phone} onChange={(e) => set("phone", e.target.value)} placeholder="98765 43210" />
          </div>
        </div>
        <div>
          <label className="label" htmlFor="email">{t("auth.email")}</label>
          <input id="email" type="email" className="input" autoComplete="email" value={form.email}
            onChange={(e) => set("email", e.target.value)} />
        </div>
        <div>
          <label className="label" htmlFor="pw">{t("auth.password")}</label>
          <input id="pw" type="password" className="input" autoComplete="new-password" required minLength={8}
            value={form.password} onChange={(e) => set("password", e.target.value)} />
          <p className="mt-1 text-xs text-slate-500">{t("auth.passwordHint")}</p>
        </div>
        <fieldset>
          <legend className="label">{t("auth.language")}</legend>
          <div className="grid grid-cols-2 gap-2">
            {(["en", "hi"] as const).map((l) => (
              <button type="button" key={l} onClick={() => set("preferred_language", l)} aria-pressed={form.preferred_language === l}
                className={`rounded-xl border px-3 py-2 font-medium transition ${
                  form.preferred_language === l ? "border-brand-600 bg-brand-50 text-brand-700" : "border-slate-300"
                }`}>
                {l === "en" ? "English" : "हिंदी"}
              </button>
            ))}
          </div>
        </fieldset>
        <label className="flex items-start gap-3 text-sm text-slate-700">
          <input type="checkbox" className="mt-1 size-4 accent-brand-600" checked={form.accept_terms} required
            onChange={(e) => set("accept_terms", e.target.checked)} />
          <span>{t("auth.terms")}</span>
        </label>
        {error && <Alert>{error}</Alert>}
        <button className="btn-primary w-full" disabled={busy || !form.accept_terms}>{busy ? t("common.loading") : t("auth.continue")}</button>
      </form>
      <p className="mt-6 text-center text-sm text-slate-600">
        {t("auth.haveAccount")} <Link href="/login" className="font-semibold text-brand-700 hover:underline">{t("nav.login")}</Link>
      </p>
    </AuthShell>
  );
}
