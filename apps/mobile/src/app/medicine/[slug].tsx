import { Stack, useLocalSearchParams, useRouter } from "expo-router";
import { Linking, Pressable, Text, View } from "react-native";
import { CODE_SYSTEM_NAMES, type DrugDetail } from "@shared/types";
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
            <SourceFacts d={d} />
            <References refs={d.references} />
          </>
        )}
      </Load>
    </Screen>
  );
}

/** Facts from outside sources that a reviewer accepted. India first; US items are labelled as US. */
function SourceFacts({ d }: { d: DrugDetail }) {
  const { t } = useI18n();
  if (!d.regulatory.length && !d.more_info.length && !d.identifiers.length) return null;
  const open = (url: string) => Linking.openURL(url);
  return (
    <>
      {d.regulatory.length > 0 && (
        <Card>
          <H2>{t("med.regulatory")}</H2>
          {d.regulatory.map((r, i) => (
            <View key={i} style={{ gap: 4, paddingVertical: 8, borderTopWidth: i ? 1 : 0, borderTopColor: C.line }}>
              <Text style={{ fontSize: 12, fontWeight: "700", color: C.faint, textTransform: "uppercase" }}>
                {r.jurisdiction === "IN" ? t("med.regIN") : t("med.regUS")} · {r.authority}
              </Text>
              <P small>{r.summary}</P>
              <Row wrap>
                <P small muted>{t("med.checkedOn")} {r.checked_on}</P>
                {r.url && (
                  <Pressable onPress={() => open(r.url!)} accessibilityRole="link">
                    <Text style={{ color: C.brand700, fontSize: 13 }}>{r.url.replace(/^https:\/\/([^/]+).*$/, "$1")}</Text>
                  </Pressable>
                )}
              </Row>
            </View>
          ))}
        </Card>
      )}
      {d.more_info.length > 0 && (
        <Card>
          <H2>{t("med.moreInfo")}</H2>
          <P small muted>{t("med.externalNote")}</P>
          {d.more_info.map((m) => (
            <Pressable key={m.url} onPress={() => open(m.url)} accessibilityRole="link" style={{ paddingVertical: 4 }}>
              <Text style={{ color: C.brand700, fontSize: 15, fontWeight: "600" }}>{m.title}</Text>
              <Text style={{ color: C.faint, fontSize: 12 }}>{m.publisher}</Text>
            </Pressable>
          ))}
        </Card>
      )}
      {d.identifiers.length > 0 && (
        <Card>
          <H2>{t("med.identifiers")}</H2>
          {d.identifiers.map((c) => (
            <Row key={`${c.system}-${c.code}`}>
              <Text style={{ color: C.faint, width: 110, fontSize: 13 }}>{CODE_SYSTEM_NAMES[c.system] ?? c.system}</Text>
              <Text style={{ color: C.navy900, fontSize: 13, fontFamily: "monospace", flex: 1 }}>{c.code}</Text>
            </Row>
          ))}
        </Card>
      )}
      {d.attributions.length > 0 && (
        <View style={{ gap: 4 }}>
          <Text style={{ fontWeight: "700", color: C.navy900, fontSize: 13 }}>{t("med.dataSources")}</Text>
          {d.attributions.map((a) => <P key={a.source} small muted>{a.text}</P>)}
        </View>
      )}
    </>
  );
}
