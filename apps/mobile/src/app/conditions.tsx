import { Stack, useRouter } from "expo-router";
import { useState } from "react";
import { Pressable, ScrollView, Text } from "react-native";
import { bodySystemName } from "@shared/messages";
import type { BodySystem, ConditionCard, Page } from "@shared/types";
import { C, Card, Chip, Field, Load, Pager, P, Row, Screen } from "@/components/ui";
import { useI18n } from "@/lib/i18n";
import { useApi } from "@/lib/useApi";
import { useDebounced } from "@/lib/useDebounced";

export default function Conditions() {
  const { t, lang } = useI18n();
  const router = useRouter();
  const [q, setQ] = useState("");
  const [system, setSystem] = useState("");
  const [page, setPage] = useState(1);
  const dq = useDebounced(q.trim());
  const systems = useApi<BodySystem[]>("/conditions/body-systems");
  const res = useApi<Page<ConditionCard>>("/conditions", { lang, q: dq, body_system: system, page, page_size: 30 });

  return (
    <Screen>
      <Stack.Screen options={{ title: t("cond.title") }} />
      <P muted>{t("cond.subtitle")}</P>
      <Field label={t("cond.search")} value={q} onChangeText={(v) => { setQ(v); setPage(1); }} returnKeyType="search" />
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8 }}>
        {[{ name: "", label: t("cond.allSystems") }, ...(systems.data ?? []).map((s) => ({ name: s.name, label: `${bodySystemName(s.name, lang)} (${s.count})` }))].map((s) => {
          const on = s.name === system;
          return (
            <Pressable key={s.name || "all"} onPress={() => { setSystem(s.name); setPage(1); }} accessibilityRole="radio" accessibilityState={{ selected: on }}
              style={{ paddingHorizontal: 14, paddingVertical: 9, borderRadius: 999, borderWidth: 1,
                borderColor: on ? C.brand600 : C.border, backgroundColor: on ? C.brand600 : C.white }}>
              <Text style={{ color: on ? C.white : C.navy800, fontWeight: "600" }}>{s.label}</Text>
            </Pressable>
          );
        })}
      </ScrollView>
      <Load {...res}>
        {(r) => (
          <>
            {r.items.length === 0 && <P muted>{t("cond.none")}</P>}
            {r.items.map((c) => (
              <Card key={c.slug} onPress={() => router.push(`/condition/${c.slug}`)} label={c.name}>
                <Text style={{ fontSize: 17, fontWeight: "700", color: C.navy900 }}>{c.name}</Text>
                {c.alternative_names.length > 0 && <P small muted>{t("cond.alsoCalled")}: {c.alternative_names.slice(0, 3).join(", ")}</P>}
                {c.summary && <Text style={{ color: C.muted, lineHeight: 20 }} numberOfLines={3}>{c.summary}</Text>}
                <Row wrap>
                  <Chip text={bodySystemName(c.body_system, lang)} />
                  {c.urgency === "emergency" && <Chip tone="red" icon="warning" text={t("nav.emergency")} />}
                  {c.india_priority && <Chip tone="amber" text={t("cond.indiaPriority")} />}
                  {c.contagious && <Chip tone="brand" text={t("cond.contagious")} />}
                </Row>
              </Card>
            ))}
            <Pager page={r.page} pageSize={r.page_size} total={r.total} onPage={setPage} />
          </>
        )}
      </Load>
    </Screen>
  );
}
