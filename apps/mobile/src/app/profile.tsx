import { Stack } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { Switch, Text, View } from "react-native";
import type { PatientProfile } from "@shared/types";
import { SignInPrompt } from "@/components/SignInPrompt";
import { Alert, Btn, C, Card, Field, H2, Load, Loading, P, Screen } from "@/components/ui";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { confirm } from "@/lib/confirm";
import { useI18n } from "@/lib/i18n";
import { useApi } from "@/lib/useApi";

export default function Profile() {
  const { t } = useI18n();
  const { user, ready } = useAuth();
  return (
    <Screen>
      <Stack.Screen options={{ title: t("account.profile") }} />
      {!ready ? <Loading /> : !user ? <SignInPrompt /> : (
        <>
          <Details />
          <Privacy />
        </>
      )}
    </Screen>
  );
}

function Details() {
  const res = useApi<PatientProfile>("/patients/me");
  return <Load {...res}>{(p) => <DetailsForm profile={p} />}</Load>;
}

function DetailsForm({ profile }: { profile: PatientProfile }) {
  const { t } = useI18n();
  const { refresh } = useAuth();
  const [f, setF] = useState({
    full_name: profile.user.full_name,
    date_of_birth: profile.date_of_birth ?? "",
    gender: profile.gender ?? "",
    city: profile.city ?? "",
    state: profile.state ?? "",
  });
  const [msg, setMsg] = useState<{ kind: "error" | "success"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const set = (k: keyof typeof f) => (v: string) => setF((x) => ({ ...x, [k]: v }));

  async function save() {
    setBusy(true);
    setMsg(null);
    try {
      await api("/patients/me", {
        method: "PATCH",
        body: {
          full_name: f.full_name.trim(),
          date_of_birth: f.date_of_birth.trim() || null,
          gender: f.gender.trim() || null,
          city: f.city.trim() || null,
          state: f.state.trim() || null,
        },
      });
      await refresh();
      setMsg({ kind: "success", text: t("account.saved") });
    } catch (e) {
      setMsg({ kind: "error", text: (e as Error).message });
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card style={{ gap: 14 }}>
      <Field label={t("auth.fullName")} value={f.full_name} onChangeText={set("full_name")} autoComplete="name" />
      <Field label={t("account.dob")} hint="YYYY-MM-DD" placeholder="1985-04-23" value={f.date_of_birth} onChangeText={set("date_of_birth")}
        keyboardType="numbers-and-punctuation" maxLength={10} />
      <Field label={t("account.gender")} value={f.gender} onChangeText={set("gender")} />
      <Field label={t("search.city")} value={f.city} onChangeText={set("city")} />
      <Field label={t("account.state")} value={f.state} onChangeText={set("state")} />
      {msg && <Alert kind={msg.kind}>{msg.text}</Alert>}
      <Btn title={t("account.save")} busy={busy} disabled={f.full_name.trim().length < 2} onPress={save} />
    </Card>
  );
}

function Privacy() {
  const { t } = useI18n();
  const { user, refresh } = useAuth();
  const [consents, setConsents] = useState<{ purpose: string; status: string }[]>([]);
  const [msg, setMsg] = useState<{ kind: "error" | "info"; text: string } | null>(null);

  const load = useCallback(() => {
    api<{ purpose: string; status: string }[]>("/patients/me/consents").then(setConsents).catch(() => {});
  }, []);
  useEffect(load, [load]);

  // Rows come newest first, so the first match is the current decision.
  const current = (purpose: string) => consents.find((c) => c.purpose === purpose)?.status === "granted";

  async function toggle(purpose: string, granted: boolean) {
    try {
      await api("/patients/me/consents", { method: "POST", body: { purpose, status: granted ? "granted" : "withdrawn" } });
      load();
    } catch (e) {
      setMsg({ kind: "error", text: (e as Error).message });
    }
  }

  async function requestDeletion() {
    if (!(await confirm(t("account.deleteConfirm"), t("account.delete"), t("common.back")))) return;
    try {
      const res = await api<{ message: string }>("/patients/me/deletion-request", { method: "POST" });
      setMsg({ kind: "info", text: res.message });
      await refresh();
    } catch (e) {
      setMsg({ kind: "error", text: (e as Error).message });
    }
  }

  return (
    <>
      <Card>
        <H2>{t("account.privacy")}</H2>
        {([["appointment_reminders", t("account.reminders")], ["health_tips", t("account.tips")]] as const).map(([purpose, label]) => (
          <View key={purpose} style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 12, minHeight: 48 }}>
            <Text style={{ flex: 1, fontSize: 15.5, color: C.text }}>{label}</Text>
            <Switch value={current(purpose)} onValueChange={(v) => toggle(purpose, v)} accessibilityLabel={label}
              trackColor={{ true: C.brand600, false: C.border }} thumbColor={C.white} />
          </View>
        ))}
      </Card>
      <Card style={{ borderColor: C.red100 }}>
        <H2>{t("account.delete")}</H2>
        <P small muted>{t("account.deleteBody")}</P>
        {msg && <Alert kind={msg.kind}>{msg.text}</Alert>}
        <Btn kind="outline" icon="trash-outline" title={t("account.delete")} onPress={requestDeletion}
          disabled={user?.status === "deletion_requested"} />
      </Card>
    </>
  );
}
