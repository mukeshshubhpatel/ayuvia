import { Stack, useLocalSearchParams, useRouter } from "expo-router";
import { Text, View } from "react-native";
import type { ConditionDetail } from "@shared/types";
import { KbSection, References, ReviewLine } from "@/components/cards";
import { Alert, Btn, C, Card, Chip, H1, H2, Load, P, Row, Screen } from "@/components/ui";
import { useI18n } from "@/lib/i18n";
import { useApi } from "@/lib/useApi";

const MAIN = ["symptoms", "causes", "risk_factors", "diagnosis", "treatment", "prevention"] as const;

export default function ConditionScreen() {
  const { slug } = useLocalSearchParams<{ slug: string }>();
  const { t, lang } = useI18n();
  const router = useRouter();
  const res = useApi<ConditionDetail>(`/conditions/${slug}`, { lang });
  return (
    <Screen>
      <Stack.Screen options={{ title: res.data?.name ?? t("cond.title") }} />
      <Load {...res}>
        {(c) => (
          <>
            <Card>
              <H1>{c.name}</H1>
              <Row wrap>
                {c.icd10_code && <Chip text={`ICD-10 ${c.icd10_code}`} />}
                {c.icd11_code && <Chip text={`ICD-11 ${c.icd11_code}`} />}
                {c.india_priority && <Chip tone="amber" text={t("cond.indiaPriority")} />}
                {c.contagious && <Chip tone="brand" text={t("cond.contagious")} />}
              </Row>
              {c.alternative_names.length > 0 && <P small muted>{t("cond.alsoCalled")}: {c.alternative_names.join(", ")}</P>}
              {c.summary && <P>{c.summary}</P>}
              <ReviewLine reviewer={c.reviewer_name} reviewedAt={c.reviewed_at} nextDue={c.next_review_due} />
            </Card>
            {c.fallback_fields.length > 0 && <Alert kind="info">{t("cond.fallback")}</Alert>}

            <KbSection field="emergency_signs" items={c.sections.emergency_signs} tone="danger" />

            {c.symptom_list.length > 0 && (
              <Card>
                <H2>{t("cond.symptomList")}</H2>
                <Row wrap>
                  {c.symptom_list.map((s) => <Chip key={s.code} tone={s.key ? "navy" : "plain"} text={s.name} />)}
                </Row>
                <View style={{ flexDirection: "row", gap: 6, alignItems: "center" }}>
                  <View style={{ width: 12, height: 12, borderRadius: 6, backgroundColor: C.navy800 }} />
                  <Text style={{ color: C.muted, fontSize: 13 }}>{t("cond.keySymptom")}</Text>
                </View>
              </Card>
            )}

            {MAIN.map((f) => <KbSection key={f} field={f} items={c.sections[f]} />)}
            <KbSection field="when_to_see_doctor" items={c.sections.when_to_see_doctor} />
            <KbSection field="india_notes" items={c.sections.india_notes} tone="note" />

            {c.specialty && (
              <Btn icon="people-outline" title={`${t("cond.specialist")}: ${(lang === "hi" && c.specialty.name_hi) || c.specialty.name}`}
                onPress={() => router.push({ pathname: "/doctors", params: { specialty: c.specialty!.slug } })} />
            )}
            <Btn kind="outline" icon="pulse-outline" title={t("cond.checkSymptoms")} onPress={() => router.navigate("/check")} />
            <References refs={c.references} />
          </>
        )}
      </Load>
    </Screen>
  );
}
