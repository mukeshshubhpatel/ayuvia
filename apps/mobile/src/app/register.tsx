import { Stack, useRouter } from "expo-router";
import { useState } from "react";
import { Pressable, Text, View } from "react-native";
import type { Lang, OtpSent, TokenResponse } from "@shared/types";
import { OtpField } from "@/components/OtpField";
import { Alert, Btn, C, Card, Field, Icon, Label, P, Screen, Segmented } from "@/components/ui";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { leave } from "@/lib/leave";

export default function Register() {
  const { t, lang, setLang } = useI18n();
  const { signIn } = useAuth();
  const router = useRouter();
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

  const register = () =>
    run(async () => {
      setSent(await api<OtpSent>("/auth/register", { method: "POST", body: { ...form, email: form.email.trim() || null } }));
    });

  const verify = () =>
    run(async () => {
      const res = await api<TokenResponse>("/auth/verify-otp", { method: "POST", body: { phone: form.phone, code } });
      await signIn(res);
      setLang(res.user.preferred_language);
      leave(router);
    });

  const resend = () =>
    run(async () => {
      const res = await api<OtpSent>("/auth/request-otp", { method: "POST", body: { phone: form.phone } });
      setSent(res);
      setInfo(res.message);
    });

  if (sent) {
    return (
      <Screen>
        <Stack.Screen options={{ title: t("auth.otpTitle") }} />
        <Card style={{ gap: 14 }}>
          <P>{t("auth.otpBody")} <Text style={{ fontWeight: "700" }}>+91 {form.phone.replace(/\D/g, "").slice(-10)}</Text></P>
          {sent.dev_otp && <Alert kind="info">{t("auth.devOtp")} {sent.dev_otp}</Alert>}
          <OtpField label={t("auth.otp")} value={code} onChange={setCode} />
          {error && <Alert>{error}</Alert>}
          {info && <Alert kind="success">{info}</Alert>}
          <Btn title={t("auth.verify")} busy={busy} disabled={code.length < 6} onPress={verify} />
          <Btn kind="ghost" title={t("auth.resend")} disabled={busy} onPress={resend} />
        </Card>
      </Screen>
    );
  }

  const ready = form.full_name.trim().length >= 2 && form.phone.trim() && form.password.length >= 8 && form.accept_terms;
  return (
    <Screen>
      <Stack.Screen options={{ title: t("auth.registerTitle") }} />
      <Card style={{ gap: 14 }}>
        <Field label={t("auth.fullName")} value={form.full_name} onChangeText={(v) => set("full_name", v)} autoComplete="name" />
        <Field label={t("auth.mobile")} prefix="+91" value={form.phone} onChangeText={(v) => set("phone", v)}
          keyboardType="phone-pad" autoComplete="tel" placeholder="98765 43210" />
        <Field label={t("auth.email")} value={form.email} onChangeText={(v) => set("email", v)} keyboardType="email-address"
          autoCapitalize="none" autoComplete="email" />
        <Field label={t("auth.password")} hint={t("auth.passwordHint")} value={form.password} onChangeText={(v) => set("password", v)}
          secureTextEntry autoComplete="new-password" />
        <View style={{ gap: 6 }}>
          <Label>{t("auth.language")}</Label>
          <Segmented<Lang> value={form.preferred_language} onChange={(v) => set("preferred_language", v)}
            options={[{ value: "en", label: "English" }, { value: "hi", label: "हिंदी" }]} />
        </View>
        <Pressable onPress={() => set("accept_terms", !form.accept_terms)} accessibilityRole="checkbox"
          accessibilityState={{ checked: form.accept_terms }} style={{ flexDirection: "row", gap: 10, alignItems: "flex-start" }}>
          <Icon name={form.accept_terms ? "checkbox" : "square-outline"} size={24} color={C.brand600} />
          <Text style={{ flex: 1, color: C.text, lineHeight: 21 }}>{t("auth.terms")}</Text>
        </Pressable>
        {error && <Alert>{error}</Alert>}
        <Btn title={t("auth.continue")} busy={busy} disabled={!ready} onPress={register} />
      </Card>
      <Btn kind="outline" title={`${t("auth.haveAccount")} ${t("nav.login")}`} onPress={() => router.replace("/login")} />
    </Screen>
  );
}
