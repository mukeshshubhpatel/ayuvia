import { Stack, useLocalSearchParams, useRouter } from "expo-router";
import { Pressable, Text, View } from "react-native";
import type { DrugDetail } from "@shared/types";
import { KbSection, References, ReviewLine, SeverityBadge } from "@/components/cards";
import { Alert, Btn, C, Card, Chip, H1, H2, Load, P, Row, Screen } from "@/components/ui";
import { useI18n } from "@/lib/i18n";
import { useApi } from "@/lib/useApi";

const ORDER = ["uses", "how_to_take", "common_side_effects", "contraindications", "precautions",
  "pregnancy_breastfeeding", "alcohol", "missed_dose"] as const;

const BRAND_TONE = { verified: "green", unverified: "amber", withdrawn: "red" } as const;

export default function MedicineScreen() {
  const { slug } = useLocalSearchParams<{ slug: string }>();
  const { t, lang } = useI18n();
  const router = useRouter();
  const res = useApi<DrugDetail>(`/medicines/${slug}`, { lang });
  return (
    <Screen>
      <Stack.Screen options={{ title: res.data?.generic_name ?? t("med.title") }} />
      <Load {...res}>
        {(d) => (
          <>
            <Card>
              <H1>{d.generic_name}</H1>
              {d.name_hi && <P muted>{d.name_hi}</P>}
              <Text style={{ color: C.brand700, fontWeight: "600" }}>{d.drug_class}</Text>
              <Row wrap>
                <Chip tone={d.rx_required ? "amber" : "green"} text={d.rx_required ? t("med.rx") : t("med.otc")} />
                {d.nlem_listed && <Chip tone="brand" text={t("med.nlem")} />}
                {d.atc_code && <Chip text={`ATC ${d.atc_code}`} />}
              </Row>
              {d.forms.length > 0 && <P small muted>{t("med.forms")}: {d.forms.join(", ")}</P>}
              {d.summary && <P>{d.summary}</P>}
              <ReviewLine reviewer={d.reviewer_name} reviewedAt={d.reviewed_at} nextDue={d.next_review_due} />
            </Card>
            {d.fallback_fields.length > 0 && <Alert kind="info">{t("cond.fallback")}</Alert>}
            <Alert kind="info">{t("med.doseNote")}</Alert>

            <KbSection field="serious_side_effects" items={d.sections.serious_side_effects} tone="danger" />
            {ORDER.map((f) => <KbSection key={f} field={f} items={d.sections[f]} />)}

            <Card>
              <H2>{t("med.interactions")}</H2>
              {d.interactions.length === 0 && <P muted small>{t("ix.none")}</P>}
              {d.interactions.map((ix) => (
                <View key={ix.with_slug} style={{ gap: 4, paddingVertical: 6, borderTopWidth: 1, borderTopColor: C.line }}>
                  <Row style={{ justifyContent: "space-between" }}>
                    <Pressable onPress={() => router.push(`/medicine/${ix.with_slug}`)} accessibilityRole="link" style={{ flex: 1 }}>
                      <Text style={{ fontWeight: "700", color: C.brand700, fontSize: 15.5 }}>{ix.with_name}</Text>
                    </Pressable>
                    <SeverityBadge severity={ix.severity} />
                  </Row>
                  <P small>{ix.effect}</P>
                </View>
              ))}
              <Btn kind="outline" icon="shuffle-outline" title={t("med.checkInteractions")}
                onPress={() => router.push({ pathname: "/interactions", params: { add: d.slug } })} />
            </Card>

            {d.brands.length > 0 && (
              <Card>
                <H2>{t("med.brands")}</H2>
                <P small muted>{t("med.brandNote")}</P>
                {d.brands.map((b) => (
                  <View key={b.id} style={{ gap: 2, paddingVertical: 8, borderTopWidth: 1, borderTopColor: C.line }}>
                    <Row style={{ justifyContent: "space-between" }}>
                      <Text style={{ fontWeight: "700", color: C.navy900, flex: 1 }}>{b.brand_name}</Text>
                      <Chip tone={BRAND_TONE[b.status]} text={t(`med.${b.status}`)} />
                    </Row>
                    <P small muted>
                      {[b.dosage_form, b.strength, b.manufacturer].filter(Boolean).join(" · ")}
                    </P>
                    {b.ingredients.length > 1 && <P small muted>{b.ingredients.map((i) => `${i.generic_name} ${i.strength}`).join(" + ")}</P>}
                  </View>
                ))}
              </Card>
            )}
            <References refs={d.references} />
          </>
        )}
      </Load>
    </Screen>
  );
}
