"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";
import { AuthShell } from "@/components/AuthShell";
import { Alert } from "@/components/ui";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { landingFor, safeNext } from "@/lib/nav";
import type { TokenResponse } from "@/lib/types";

export function LoginForm() {
  const { t } = useI18n();
  const { signIn } = useAuth();
  const router = useRouter();
  const params = useSearchParams();
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const res = await api<TokenResponse>("/auth/login", { method: "POST", body: { identifier, password } });
      signIn(res);
      router.push(safeNext(params.get("next"), landingFor(res.user.roles)));
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthShell title={t("auth.signInTitle")}>
      <form onSubmit={submit} className="space-y-4">
        <div>
          <label className="label" htmlFor="identifier">{t("auth.identifier")}</label>
          <input id="identifier" className="input" autoComplete="username" required value={identifier}
            onChange={(e) => setIdentifier(e.target.value)} placeholder="98765 43210" />
        </div>
        <div>
          <div className="flex items-baseline justify-between">
            <label className="label" htmlFor="password">{t("auth.password")}</label>
            <Link href="/forgot-password" className="text-sm font-medium text-brand-700 hover:underline">{t("auth.forgot")}</Link>
          </div>
          <input id="password" type="password" className="input" autoComplete="current-password" required value={password}
            onChange={(e) => setPassword(e.target.value)} />
        </div>
        {error && <Alert>{error}</Alert>}
        <button className="btn-primary w-full" disabled={busy}>{busy ? t("common.loading") : t("auth.signInTitle")}</button>
      </form>
      <p className="mt-6 text-center text-sm text-slate-600">
        {t("auth.noAccount")}{" "}
        <Link href={`/register${params.get("next") ? `?next=${encodeURIComponent(params.get("next")!)}` : ""}`}
          className="font-semibold text-brand-700 hover:underline">{t("nav.register")}</Link>
      </p>
    </AuthShell>
  );
}
