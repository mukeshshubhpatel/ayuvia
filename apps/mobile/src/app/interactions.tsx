import { Stack, useLocalSearchParams } from "expo-router";
import { useState } from "react";
import { Linking, Pressable, Text, View } from "react-native";
import { titleCase } from "@shared/format";
import type { InteractionResult, LookupItem } from "@shared/types";
import { SeverityBadge } from "@/components/cards";
import { Alert, Btn, C, Card, Chip, Field, H2, Icon, Loading, P, Row, Screen } from "@/components/ui";
import { api } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { useApi } from "@/lib/useApi";
import { useDebounced } from "@/lib/useDebounced";

type Picked = Pick<LookupItem, "kind" | "id" | "label" | "detail">;
const MAX = 10;

export default function Interactions() {
  const { t, lang } = useI18n();
  const params = useLocalSearchParams<{ add?: string }>();
  const [items, setItems] = useState<Picked[]>(() =>
    params.add ? [{ kind: "drug", id: params.add, label: titleCase(params.add.replace(/-/g, " ")), detail: "" }] : [],
  );
  const [q, setQ] = useState("");
  const query = useDebounced(q.trim(), 250);
  const lookup = useApi<LookupItem[]>(query.length >= 2 ? "/medicines/lookup" : null, { q: query });
  const [result, setResult] = useState<InteractionResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const options = (lookup.data ?? []).filter((o) => !items.some((i) => i.kind === o.kind && i.id === o.id));

  function add(o: Picked) {
    if (items.length >= MAX) return;
    setItems([...items, { kind: o.kind, id: o.id, label: o.label, detail: o.detail }]);
    setQ("");
    setResult(null);
  }

  function remove(i: number) {
    setItems(items.filter((_, j) => j !== i));
    setResult(null);
  }

  async function check() {
    setError(null);
    if (items.length < 2) {
      setError(t("ix.needTwo"));
      return;
    }
    setBusy(true);
    try {
      setResult(await api<InteractionResult>("/medicines/interactions", {
        method: "POST", body: { items: items.map(({ kind, id }) => ({ kind, id })), lang },
      }));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Screen>
      <Stack.Screen options={{ title: t("ix.title") }} />
      <P muted>{t("ix.subtitle")}</P>
      <Card style={{ gap: 12 }}>
        {items.length > 0 && (
          <Row wrap>
            {items.map((it, i) => (
              <Pressable key={`${it.kind}-${it.id}`} onPress={() => remove(i)} accessibilityRole="button" accessibilityLabel={`${t("ix.remove")} ${it.label}`}
                style={{ flexDirection: "row", alignItems: "center", gap: 6, backgroundColor: C.brand50, borderRadius: 999, paddingLeft: 12, paddingRight: 8, paddingVertical: 7 }}>
                <Text style={{ color: C.brand700, fontWeight: "600" }}>{it.label}</Text>
                <Icon name="close-circle" size={18} color={C.brand700} />
              </Pressable>
            ))}
          </Row>
        )}

        <Field label={t("ix.add")} placeholder="Dolo, Combiflam, warfarin…" value={q} onChangeText={setQ}
          editable={items.length < MAX} autoCapitalize="none" autoCorrect={false} />
        {query.length >= 2 && lookup.loading && <Loading />}
        {query.length >= 2 && options.length > 0 && (
          <View style={{ borderWidth: 1, borderColor: C.line, borderRadius: 12, overflow: "hidden" }}>
            {options.map((o, i) => (
              <Pressable key={`${o.kind}-${o.id}`} onPress={() => add(o)} accessibilityRole="button"
                style={({ pressed }) => ({ flexDirection: "row", alignItems: "center", gap: 10, padding: 12, minHeight: 48,
                  borderTopWidth: i ? 1 : 0, borderTopColor: C.line, backgroundColor: pressed ? C.brand50 : C.white })}>
                <Icon name="add-circle-outline" color={C.brand600} />
                <View style={{ flex: 1 }}>
                  <Text style={{ fontWeight: "600", color: C.navy900 }}>{o.label}</Text>
                  {o.detail ? <Text style={{ color: C.faint, fontSize: 13 }} numberOfLines={1}>{o.detail}</Text> : null}
                </View>
                {o.status === "unverified" && <Chip tone="amber" text={t("med.unverified")} />}
              </Pressable>
            ))}
          </View>
        )}

        <Btn title={t("ix.check")} icon="shield-checkmark-outline" busy={busy} onPress={check} />
        {error && <Alert>{error}</Alert>}
      </Card>

      {result && !busy && <Results r={result} />}
    </Screen>
  );
}

function Results({ r }: { r: InteractionResult }) {
  const { t } = useI18n();
  return (
    <View style={{ gap: 12 }} accessibilityLiveRegion="polite">
      {r.duplicates.length > 0 && (
        <View style={{ backgroundColor: C.red50, borderColor: C.red100, borderWidth: 1, borderRadius: 16, padding: 16, gap: 8 }}>
          <Row>
            <Icon name="warning" color={C.red700} />
            <Text style={{ color: C.red700, fontWeight: "800", fontSize: 17, flex: 1 }}>{t("ix.duplicates")}</Text>
          </Row>
          {r.duplicates.map((d) => (
            <Text key={d.drug.slug} style={{ color: C.red700, lineHeight: 21 }}>
              <Text style={{ fontWeight: "700" }}>{d.drug.generic_name}</Text> {t("ix.duplicateNote")}: {d.items.join(", ")}
            </Text>
          ))}
        </View>
      )}

      {r.interactions.length === 0 ? (
        <Card><P>{t("ix.none")}</P></Card>
      ) : (
        <>
          <H2>{t("ix.found")}</H2>
          {r.interactions.map((x) => (
            <Card key={x.drugs.map((d) => d.slug).join("+")}>
              <SeverityBadge severity={x.severity} />
              <Text style={{ fontWeight: "700", fontSize: 16, color: C.navy900 }}>{x.drugs.map((d) => d.generic_name).join(" + ")}</Text>
              <P small muted>({x.items.join(", ")})</P>
              <Text style={{ fontWeight: "700", color: C.navy800 }}>{t("ix.what")}</Text>
              <P small>{x.effect}</P>
              {x.mechanism && (
                <>
                  <Text style={{ fontWeight: "700", color: C.navy800 }}>{t("ix.why")}</Text>
                  <P small>{x.mechanism}</P>
                </>
              )}
              <Text style={{ fontWeight: "700", color: C.navy800 }}>{t("ix.manage")}</Text>
              <P small>{x.management}</P>
              {x.references.map((ref) => (
                <Pressable key={ref.url} onPress={() => Linking.openURL(ref.url)} accessibilityRole="link">
                  <Text style={{ color: C.brand700, fontSize: 13 }}>{ref.title} ↗</Text>
                </Pressable>
              ))}
            </Card>
          ))}
        </>
      )}
      <P small muted>{r.pairs_checked} {t("ix.pairs")}</P>
      <View style={{ backgroundColor: C.line, borderRadius: 12, padding: 12 }}>
        <P small muted>{r.disclaimer}</P>
      </View>
    </View>
  );
}
