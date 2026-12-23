import { useFocusEffect, useRouter } from "expo-router";
import { useCallback, useState } from "react";
import { Text, View } from "react-native";
import { fmtDateTime } from "@shared/format";
import type { MsgKey } from "@shared/messages";
import type { Appointment } from "@shared/types";
import { SignInPrompt } from "@/components/SignInPrompt";
import { Alert, Btn, C, Card, Chip, Icon, Load, Loading, P, Row, Screen, Segmented } from "@/components/ui";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { confirm } from "@/lib/confirm";
import { useI18n } from "@/lib/i18n";
import { useApi } from "@/lib/useApi";

const STATUS_TONE = {
  requested: "amber", confirmed: "green", rescheduled: "amber", completed: "plain", cancelled: "red", no_show: "red",
} as const;

export default function Appointments() {
  const { user, ready } = useAuth();
  if (!ready) return <Loading />;
  if (!user) return <Screen><SignInPrompt /></Screen>;
  return <List />;
}

function List() {
  const { t, lang } = useI18n();
  const router = useRouter();
  const [when, setWhen] = useState<"upcoming" | "past">("upcoming");
  const res = useApi<Appointment[]>("/appointments/me", { when });
  const [actionError, setActionError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  // Coming back to this tab after booking should show the new request.
  const { reload } = res;
  useFocusEffect(useCallback(() => reload(), [reload]));

  async function cancel(a: Appointment) {
    if (!(await confirm(t("account.cancelConfirm"), t("account.cancel"), t("common.back")))) return;
    setBusy(a.id);
    setActionError(null);
    try {
      await api(`/appointments/${a.id}/cancel`, { method: "POST", body: {} });
      reload();
    } catch (e) {
      setActionError((e as Error).message);
    } finally {
      setBusy(null);
    }
  }

  return (
    <Screen>
      <Segmented value={when} onChange={setWhen} options={[
        { value: "upcoming", label: t("account.upcoming") }, { value: "past", label: t("account.past") },
      ]} />
      {actionError && <Alert>{actionError}</Alert>}
      <Load {...res}>
        {(items) => (
          <>
            {items.length === 0 && (
              <Card style={{ alignItems: "center", gap: 12, paddingVertical: 24 }}>
                <Icon name="calendar-outline" size={36} color={C.faint} />
                <P muted>{t("account.none")}</P>
                <Btn title={t("account.findDoctor")} onPress={() => router.push("/doctors")} style={{ alignSelf: "stretch" }} />
              </Card>
            )}
            {items.map((a) => (
              <Card key={a.id}>
                <Row style={{ justifyContent: "space-between", alignItems: "flex-start" }}>
                  <Text style={{ fontSize: 16.5, fontWeight: "700", color: C.navy900, flex: 1 }}>{fmtDateTime(a.start_at, lang)}</Text>
                  <Chip tone={STATUS_TONE[a.status]} text={t(`status.${a.status}` as MsgKey)} />
                </Row>
                <Text style={{ color: C.navy800, fontWeight: "600" }} onPress={() => router.push(`/doctor/${a.doctor.id}`)}>
                  {a.doctor.name}
                  <Text style={{ color: C.muted, fontWeight: "400" }}> · {a.doctor_specialties.join(", ")}</Text>
                </Text>
                <Row gap={6}>
                  <Icon name={a.appointment_type === "online" ? "videocam-outline" : "business-outline"} size={16} color={C.faint} />
                  <Text style={{ color: C.muted, flex: 1 }}>
                    {a.hospital ? `${a.hospital.name}${a.hospital_address ? `, ${a.hospital_address}` : ""}` : t("common.online")}
                  </Text>
                </Row>
                {a.status_note && <P small muted>“{a.status_note}”</P>}
                {when === "upcoming" && ["requested", "confirmed", "rescheduled"].includes(a.status) && (
                  <View style={{ marginTop: 4 }}>
                    <Btn small kind="outline" icon="close-circle-outline" title={t("account.cancel")} busy={busy === a.id} onPress={() => cancel(a)} />
                  </View>
                )}
              </Card>
            ))}
          </>
        )}
      </Load>
    </Screen>
  );
}
