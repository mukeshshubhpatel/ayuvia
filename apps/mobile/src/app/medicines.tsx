import { Stack, useRouter } from "expo-router";
import { useState } from "react";
import { Text } from "react-native";
import type { DrugCard, Page } from "@shared/types";
import { Btn, C, Card, Chip, Field, Load, Pager, P, Row, Screen } from "@/components/ui";
import { useI18n } from "@/lib/i18n";
import { useApi } from "@/lib/useApi";
import { useDebounced } from "@/lib/useDebounced";

export default function Medicines() {
  const { t, lang } = useI18n();
  const router = useRouter();
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);
  const dq = useDebounced(q.trim());
  const res = useApi<Page<DrugCard>>("/medicines", { lang, q: dq, page, page_size: 20 });

  return (
    <Screen>
      <Stack.Screen options={{ title: t("med.title") }} />
      <P muted>{t("med.subtitle")}</P>
      <Field label={t("med.search")} value={q} onChangeText={(v) => { setQ(v); setPage(1); }} returnKeyType="search" autoCapitalize="none" />
      <Btn kind="outline" icon="shuffle-outline" title={t("med.checkInteractions")} onPress={() => router.push("/interactions")} />
      <Load {...res}>
        {(r) => (
          <>
            {r.items.length === 0 && <P muted>{t("med.none")}</P>}
            {r.items.map((d) => (
              <Card key={d.slug} onPress={() => router.push(`/medicine/${d.slug}`)} label={d.generic_name}>
                <Row style={{ justifyContent: "space-between", alignItems: "flex-start" }}>
                  <Text style={{ fontSize: 17, fontWeight: "700", color: C.navy900, flex: 1 }}>
                    {(lang === "hi" && d.name_hi) || d.generic_name}
                  </Text>
                  <Chip tone={d.rx_required ? "amber" : "green"} text={d.rx_required ? t("med.rx") : t("med.otc")} />
                </Row>
                <Text style={{ color: C.brand700, fontWeight: "600" }}>{d.drug_class}</Text>
                {d.summary && <Text style={{ color: C.muted, lineHeight: 20 }} numberOfLines={2}>{d.summary}</Text>}
                {d.brand_examples.length > 0 && <P small muted>{t("med.alsoSold")}: {d.brand_examples.join(", ")}</P>}
              </Card>
            ))}
            <Pager page={r.page} pageSize={r.page_size} total={r.total} onPage={setPage} />
          </>
        )}
      </Load>
    </Screen>
  );
}
