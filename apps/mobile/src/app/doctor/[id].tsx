import { Stack, useLocalSearchParams, useRouter } from "expo-router";
import { useMemo, useRef, useState } from "react";
import { Pressable, ScrollView, Text, View } from "react-native";
import { fmtDateTime, fmtDayLabel, fmtInr, fmtTime, istDay } from "@shared/format";
import type { Appointment, DoctorDetail, Slot } from "@shared/types";
import { Alert, Btn, C, Card, Chip, Field, H1, H2, Icon, Label, Load, Loading, P, Row, Screen, Segmented } from "@/components/ui";
import { api, ApiError, newIdempotencyKey } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { languageName, useI18n } from "@/lib/i18n";
import { useApi } from "@/lib/useApi";

export default function DoctorScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const res = useApi<DoctorDetail>(`/doctors/${id}`);
  return (
    <Screen>
      <Stack.Screen options={{ title: res.data?.full_name ?? "" }} />
      <Load {...res}>{(d) => <Profile d={d} />}</Load>
    </Screen>
  );
}

function Profile({ d }: { d: DoctorDetail }) {
  const { t, lang } = useI18n();
  const router = useRouter();
  const specs = d.specialties.map((s) => (lang === "hi" && s.name_hi) || s.name).join(", ");
  return (
    <>
      <Card>
        <Row style={{ alignItems: "flex-start" }}>
          <View style={{ flex: 1, gap: 2 }}>
            <H1>{d.full_name}</H1>
            <Text style={{ color: C.brand700, fontWeight: "700", fontSize: 16 }}>{specs}</Text>
            <P muted>{d.qualification}{d.experience_years != null ? ` · ${d.experience_years} ${t("doctor.years")}` : ""}</P>
          </View>
        </Row>
        <Row wrap>
          {d.verification_status === "verified" && <Chip tone="green" icon="shield-checkmark" text={t("doctor.verified")} />}
          {d.offers_in_person && <Chip text={t("common.inPerson")} />}
          {d.offers_online && <Chip tone="brand" icon="videocam-outline" text={t("common.online")} />}
          {d.consultation_fee_inr != null && <Chip text={`${t("doctor.fee")}: ${fmtInr(d.consultation_fee_inr, lang)}`} />}
        </Row>
        {d.languages.length > 0 && (
          <P small muted>{t("doctor.speaks")}: {d.languages.map((l) => languageName(l, lang)).join(", ")}</P>
        )}
        <P small muted>{t("doctor.registration")}: {d.registration_council} · {d.registration_number}</P>
      </Card>

      <Booking doctor={d} />

      {d.bio && (
        <Card>
          <H2>{t("doctor.about")}</H2>
          <P>{d.bio}</P>
        </Card>
      )}

      {d.hospitals.length > 0 && (
        <Card>
          <H2>{t("doctor.practicesAt")}</H2>
          {d.hospitals.map((h) => (
            <Pressable key={h.id} onPress={() => router.push(`/hospital/${h.id}`)} accessibilityRole="link"
              style={{ flexDirection: "row", gap: 8, alignItems: "center", minHeight: 44 }}>
              <Icon name="business-outline" color={C.brand700} />
              <Text style={{ flex: 1, color: C.navy900, fontWeight: "600" }}>
                {h.name}<Text style={{ color: C.muted, fontWeight: "400" }}>, {h.city}{h.department ? ` · ${h.department}` : ""}</Text>
              </Text>
              <Icon name="chevron-forward" size={18} color={C.faint} />
            </Pressable>
          ))}
        </Card>
      )}
    </>
  );
}

function Booking({ doctor }: { doctor: DoctorDetail }) {
  const { t, lang } = useI18n();
  const { user, ready } = useAuth();
  const router = useRouter();

  const types = [doctor.offers_in_person && "in_person", doctor.offers_online && "online"].filter(Boolean) as Slot["consultation_type"][];
  const [type, setType] = useState<Slot["consultation_type"]>(types[0] ?? "in_person");
  const slots = useApi<Slot[]>(`/doctors/${doctor.id}/slots`, { days: 14, consultation_type: type });
  const [pickedDay, setDay] = useState<string | null>(null);
  const [slotId, setSlotId] = useState<string | null>(null);
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [booked, setBooked] = useState<Appointment | null>(null);
  // One key per chosen slot, so a retry after a dropped connection cannot create a second booking.
  const keyRef = useRef<{ slot: string; key: string } | null>(null);

  const days = useMemo(() => {
    const map = new Map<string, Slot[]>();
    for (const s of slots.data ?? []) {
      const d = istDay(s.start_at);
      map.set(d, [...(map.get(d) ?? []), s]);
    }
    return map;
  }, [slots.data]);
  const day = pickedDay && days.has(pickedDay) ? pickedDay : (days.keys().next().value ?? null);

  async function book() {
    if (!slotId) return;
    if (keyRef.current?.slot !== slotId) keyRef.current = { slot: slotId, key: newIdempotencyKey() };
    setBusy(true);
    setError(null);
    try {
      const appt = await api<Appointment>("/appointments", {
        method: "POST",
        body: { slot_id: slotId, reason: reason.trim() || null },
        headers: { "Idempotency-Key": keyRef.current.key },
      });
      setBooked(appt);
    } catch (e) {
      setError((e as Error).message);
      if (e instanceof ApiError && e.status === 409) {
        // Someone else took the time: show what is still free.
        setSlotId(null);
        slots.reload();
      }
    } finally {
      setBusy(false);
    }
  }

  if (booked) {
    return (
      <Card style={{ alignItems: "center", gap: 10, paddingVertical: 24, borderColor: C.green700 }}>
        <Icon name="checkmark-circle" size={48} color={C.green700} />
        <H2>{t("book.requested")}</H2>
        <P style={{ textAlign: "center" }}>{booked.doctor.name} · <Text style={{ fontWeight: "700" }}>{fmtDateTime(booked.start_at, lang)}</Text></P>
        <P small muted style={{ textAlign: "center" }}>{t("book.requestedBody")}</P>
        <Btn title={t("account.appointments")} style={{ alignSelf: "stretch" }} onPress={() => router.navigate("/appointments")} />
      </Card>
    );
  }

  return (
    <Card style={{ gap: 14 }}>
      <H2>{t("book.title")}</H2>

      {types.length > 1 && (
        <View style={{ gap: 6 }}>
          <Label>{t("book.type")}</Label>
          <Segmented value={type} onChange={(v) => { setType(v); setSlotId(null); }} options={types.map((ty) => ({
            value: ty, label: ty === "online" ? t("common.online") : t("common.inPerson"),
          }))} />
        </View>
      )}

      {slots.loading && <Loading />}
      {slots.error && <Alert onRetry={slots.reload}>{slots.error}</Alert>}
      {slots.data && slots.data.length === 0 && <P muted>{t("doctor.noSlots")}</P>}

      {slots.data && slots.data.length > 0 && (
        <>
          <View style={{ gap: 6 }}>
            <Label>{t("book.date")}</Label>
            <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8 }}>
              {[...days.keys()].map((d) => {
                const { weekday, date } = fmtDayLabel(d, lang);
                const on = d === day;
                return (
                  <Pressable key={d} onPress={() => { setDay(d); setSlotId(null); }} accessibilityRole="radio" accessibilityState={{ selected: on }}
                    style={{ minWidth: 68, alignItems: "center", paddingVertical: 8, paddingHorizontal: 10, borderRadius: 12, borderWidth: 1,
                      borderColor: on ? C.brand600 : C.border, backgroundColor: on ? C.brand600 : C.white }}>
                    <Text style={{ fontSize: 12, color: on ? C.white : C.muted }}>{weekday}</Text>
                    <Text style={{ fontWeight: "700", color: on ? C.white : C.navy900 }}>{date}</Text>
                  </Pressable>
                );
              })}
            </ScrollView>
          </View>

          <View style={{ gap: 6 }}>
            <Label>{t("book.time")}</Label>
            {day && days.get(day)?.length ? (
              <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 8 }}>
                {days.get(day)!.map((s) => {
                  const on = s.id === slotId;
                  return (
                    <Pressable key={s.id} onPress={() => setSlotId(s.id)} accessibilityRole="radio" accessibilityState={{ selected: on }}
                      style={{ width: "31%", flexGrow: 1, minHeight: 44, alignItems: "center", justifyContent: "center", borderRadius: 10,
                        borderWidth: 1, borderColor: on ? C.brand600 : C.border, backgroundColor: on ? C.brand600 : C.white }}>
                      <Text style={{ fontWeight: "600", color: on ? C.white : C.navy900 }}>{fmtTime(s.start_at, lang)}</Text>
                    </Pressable>
                  );
                })}
              </View>
            ) : (
              <P muted small>{t("book.noTimes")}</P>
            )}
          </View>

          <Field label={t("book.reason")} hint={t("book.reasonHint")} value={reason} onChangeText={setReason} multiline maxLength={500} />
        </>
      )}

      {error && <Alert>{error}</Alert>}

      {ready && !user ? (
        <Btn title={t("book.signInToBook")} onPress={() => router.push("/login")} />
      ) : (
        <Btn title={t("book.confirm")} busy={busy} disabled={!slotId} onPress={book} />
      )}
      <P small muted>{t("book.manualNote")}</P>
    </Card>
  );
}
