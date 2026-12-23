import { Stack, useRouter } from "expo-router";
import { useState } from "react";
import type { OtpSent, TokenResponse } from "@shared/types";
import { OtpField } from "@/components/OtpField";
import { Alert, Btn, Card, Field, Screen } from "@/components/ui";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";

export default function ForgotPassword() {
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
    <Screen>
      <Stack.Screen options={{ title: t("auth.resetTitle") }} />
      <Card style={{ gap: 14 }}>
        <Field label={t("auth.mobile")} prefix="+91" value={phone} onChangeText={setPhone} keyboardType="phone-pad" editable={!sent} />
        {!sent ? (
          <Btn title={t("auth.sendCode")} busy={busy} disabled={!phone.trim()} onPress={() =>
            run(async () => setSent(await api<OtpSent>("/auth/request-otp", { method: "POST", body: { phone, purpose: "reset_password" } })))} />
        ) : (
          <>
            <Alert kind="info">{sent.message}{sent.dev_otp ? `\n${t("auth.devOtp")} ${sent.dev_otp}` : ""}</Alert>
            <OtpField label={t("auth.otp")} value={code} onChange={setCode} />
            <Field label={t("auth.newPassword")} hint={t("auth.passwordHint")} value={password} onChangeText={setPassword}
              secureTextEntry autoComplete="new-password" />
            <Btn title={t("auth.resetButton")} busy={busy} disabled={code.length < 6 || password.length < 8} onPress={() =>
              run(async () => {
                const res = await api<TokenResponse>("/auth/reset-password", { method: "POST", body: { phone, code, new_password: password } });
                await signIn(res);
                // Leave the login screen underneath too.
                router.dismissAll();
              })} />
          </>
        )}
        {error && <Alert>{error}</Alert>}
      </Card>
    </Screen>
  );
}
