"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { AuthShell, OtpInput } from "@/components/AuthShell";
import { Alert } from "@/components/ui";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import type { OtpSent, TokenResponse } from "@/lib/types";

export default function ForgotPasswordPage() {
  const { t } = useI18n();
  const { signIn } = useAuth();
  const router = useRouter();
  const [phone, setPhone] = useState("");
  const [sent, setSent] = useState<OtpSent | null>(null);
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function run(fn: () => Promise<void>) {
    setBusy(true);
    setError(null);
    try {
      await fn();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthShell title={t("auth.resetTitle")}>
      {!sent ? (
        <form className="space-y-4" onSubmit={(e) => {
          e.preventDefault();
          run(async () => setSent(await api<OtpSent>("/auth/request-otp", { method: "POST", body: { phone, purpose: "reset_password" } })));
        }}>
          <div>
            <label className="label" htmlFor="phone">{t("auth.mobile")}</label>
            <input id="phone" className="input" inputMode="tel" required value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="98765 43210" />
          </div>
          {error && <Alert>{error}</Alert>}
          <button className="btn-primary w-full" disabled={busy}>{t("auth.sendCode")}</button>
        </form>
      ) : (
        <form className="space-y-4" onSubmit={(e) => {
          e.preventDefault();
          run(async () => {
            const res = await api<TokenResponse>("/auth/reset-password", { method: "POST", body: { phone, code, new_password: password } });
            signIn(res);
            router.push("/account");
          });
        }}>
          <Alert kind="info">{sent.message}{sent.dev_otp && <> {t("auth.devOtp")} <strong className="font-mono">{sent.dev_otp}</strong></>}</Alert>
          <OtpInput value={code} onChange={setCode} />
          <div>
            <label className="label" htmlFor="pw">{t("auth.newPassword")}</label>
            <input id="pw" type="password" className="input" autoComplete="new-password" required minLength={8}
              value={password} onChange={(e) => setPassword(e.target.value)} />
            <p className="mt-1 text-xs text-slate-500">{t("auth.passwordHint")}</p>
          </div>
          {error && <Alert>{error}</Alert>}
          <button className="btn-primary w-full" disabled={busy || code.length < 6}>{t("auth.resetButton")}</button>
        </form>
      )}
    </AuthShell>
  );
}
