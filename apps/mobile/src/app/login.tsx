import { Stack, useRouter } from "expo-router";
import { useState } from "react";
import type { TokenResponse } from "@shared/types";
import { Alert, Btn, Card, Field, Screen } from "@/components/ui";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { leave } from "@/lib/leave";

export default function Login() {
  const { t, setLang } = useI18n();
  const { signIn } = useAuth();
  const router = useRouter();
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit() {
    setBusy(true);
    setError(null);
    try {
      const res = await api<TokenResponse>("/auth/login", { method: "POST", body: { identifier: identifier.trim(), password } });
      await signIn(res);
      setLang(res.user.preferred_language);
      leave(router);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Screen>
      <Stack.Screen options={{ title: t("auth.signInTitle") }} />
      <Card style={{ gap: 14 }}>
        <Field label={t("auth.identifier")} value={identifier} onChangeText={setIdentifier} placeholder="98765 43210"
          autoCapitalize="none" autoComplete="username" keyboardType="email-address" />
        <Field label={t("auth.password")} value={password} onChangeText={setPassword} secureTextEntry autoComplete="current-password"
          returnKeyType="go" onSubmitEditing={submit} />
        {error && <Alert>{error}</Alert>}
        <Btn title={t("auth.signInTitle")} busy={busy} disabled={!identifier.trim() || !password} onPress={submit} />
        <Btn kind="ghost" title={t("auth.forgot")} onPress={() => router.push("/forgot-password")} />
      </Card>
      <Btn kind="outline" title={`${t("auth.noAccount")} ${t("nav.register")}`} onPress={() => router.replace("/register")} />
    </Screen>
  );
}
