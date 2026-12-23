import { useRouter } from "expo-router";
import { Linking, Pressable, Text, View } from "react-native";
import { fmtDate, fmtDateTime, fmtInr } from "@shared/format";
import type { MsgKey } from "@shared/messages";
import type { DoctorCard, HospitalCard, KbReference } from "@shared/types";
import { useI18n } from "@/lib/i18n";
import { Bullets, C, CallBtn, Card, Chip, H2, Icon, P, Row } from "./ui";

export function DoctorItem({ d }: { d: DoctorCard }) {
  const { t, lang } = useI18n();
  const router = useRouter();
  const specs = d.specialties.map((s) => (lang === "hi" && s.name_hi) || s.name).join(", ");
  return (
    <Card onPress={() => router.push(`/doctor/${d.id}`)} label={`${d.full_name}, ${specs}`}>
      <Row style={{ justifyContent: "space-between", alignItems: "flex-start" }}>
        <View style={{ flex: 1, gap: 2 }}>
          <Text style={{ fontSize: 17, fontWeight: "700", color: C.navy900 }}>{d.full_name}</Text>
          <Text style={{ color: C.brand700, fontWeight: "600" }}>{specs}</Text>
          <Text style={{ color: C.muted, fontSize: 13.5 }}>
            {d.qualification}
            {d.experience_years != null ? ` · ${d.experience_years} ${t("doctor.years")}` : ""}
          </Text>
        </View>
        {d.verification_status === "verified" && <Chip tone="green" icon="shield-checkmark" text={t("doctor.verified")} />}
      </Row>
      {d.hospitals[0] && (
        <Row gap={6}>
          <Icon name="location-outline" size={16} color={C.faint} />
          <Text style={{ color: C.muted, flex: 1 }} numberOfLines={1}>{d.hospitals[0].name}, {d.hospitals[0].city}</Text>
        </Row>
      )}
      <Row wrap>
        {d.offers_in_person && <Chip text={t("common.inPerson")} />}
        {d.offers_online && <Chip tone="brand" icon="videocam-outline" text={t("common.online")} />}
        {d.consultation_fee_inr != null && <Chip text={`${t("doctor.fee")}: ${fmtInr(d.consultation_fee_inr, lang)}`} />}
      </Row>
      {d.next_available_at && (
        <Text style={{ color: C.green700, fontSize: 13.5, fontWeight: "600" }}>
          {t("doctor.nextAvailable")}: {fmtDateTime(d.next_available_at, lang)}
        </Text>
      )}
    </Card>
  );
}

export function HospitalItem({ h }: { h: HospitalCard }) {
  const { t } = useI18n();
  const router = useRouter();
  return (
    <Card onPress={() => router.push(`/hospital/${h.id}`)} label={h.name}>
      <Row style={{ justifyContent: "space-between", alignItems: "flex-start" }}>
        <View style={{ flex: 1, gap: 2 }}>
          <Text style={{ fontSize: 17, fontWeight: "700", color: C.navy900 }}>{h.name}</Text>
          <Text style={{ color: C.muted }}>{h.city}, {h.state}</Text>
        </View>
        {h.verification_status === "verified" && <Chip tone="green" icon="shield-checkmark" text={t("doctor.verified")} />}
      </Row>
      <Row wrap>
        {h.has_emergency && <Chip tone="red" icon="medkit" text={t("hospital.emergency")} />}
        {h.hospital_type && <Chip text={h.hospital_type} />}
      </Row>
    </Card>
  );
}

/** A titled bullet list for one knowledge-base field ("kb.<field>" label). */
export function KbSection({ field, items, tone = "plain" }: { field: string; items: string[] | undefined; tone?: "plain" | "danger" | "note" }) {
  const { t } = useI18n();
  if (!items?.length) return null;
  const title = t(`kb.${field}` as MsgKey);
  if (tone === "danger") {
    return (
      <View style={{ backgroundColor: C.red50, borderColor: C.red100, borderWidth: 1, borderRadius: 16, padding: 16, gap: 10 }}>
        <Row>
          <Icon name="warning" color={C.red700} />
          <Text accessibilityRole="header" style={{ color: C.red700, fontWeight: "800", fontSize: 17, flex: 1 }}>{title}</Text>
        </Row>
        <Bullets items={items} color={C.red700} />
        <CallBtn number="112" label={t("emergency.call")} />
      </View>
    );
  }
  return (
    <Card style={tone === "note" ? { backgroundColor: C.amber50, borderColor: "#fde68a" } : undefined}>
      <H2>{title}</H2>
      <Bullets items={items} />
    </Card>
  );
}

export function ReviewLine({ reviewer, reviewedAt, nextDue }: { reviewer: string | null; reviewedAt: string | null; nextDue: string | null }) {
  const { t, lang } = useI18n();
  return (
    <View style={{ gap: 4 }}>
      <Chip tone="green" icon="checkmark-circle" text={t("health.reviewed")} />
      {reviewer && <P small muted>{t("health.reviewedBy")}: {reviewer}</P>}
      {reviewedAt && <P small muted>{t("health.lastReviewed")}: {fmtDate(reviewedAt, lang)}</P>}
      {nextDue && <P small muted>{t("cond.nextReview")}: {fmtDate(`${nextDue}T12:00:00+05:30`, lang)}</P>}
    </View>
  );
}

export function References({ refs }: { refs: KbReference[] }) {
  const { t } = useI18n();
  return (
    <View style={{ gap: 8, borderTopWidth: 1, borderTopColor: C.line, paddingTop: 14 }}>
      <H2>{t("health.sources")}</H2>
      {refs.map((r, i) => (
        <Pressable key={r.url} onPress={() => Linking.openURL(r.url)} accessibilityRole="link">
          <Text style={{ color: C.brand700, fontSize: 14, lineHeight: 20 }}>
            {i + 1}. {r.title} <Text style={{ color: C.faint }}>({r.publisher})</Text>
          </Text>
        </Pressable>
      ))}
      <P small muted>{t("health.disclaimer")}</P>
    </View>
  );
}

const SEVERITY_TONE = { contraindicated: "red", major: "red", moderate: "amber", minor: "plain" } as const;

export function SeverityBadge({ severity }: { severity: string }) {
  const { t } = useI18n();
  const tone = SEVERITY_TONE[severity as keyof typeof SEVERITY_TONE] ?? "plain";
  return <Chip tone={tone} text={t(`sev.${severity}` as MsgKey)} />;
}

/** Red bar pinned on health screens: one tap to call 112. */
export function EmergencyStrip() {
  const { t } = useI18n();
  const router = useRouter();
  return (
    <Pressable onPress={() => router.push("/emergency")} accessibilityRole="button"
      style={{ backgroundColor: C.red700, borderRadius: 14, padding: 14, flexDirection: "row", gap: 10, alignItems: "center" }}>
      <Icon name="call" color={C.white} />
      <Text style={{ color: C.white, fontWeight: "700", flex: 1, lineHeight: 20 }}>{t("emergency.strip")}</Text>
      <Icon name="chevron-forward" color={C.white} />
    </Pressable>
  );
}
