import { Stack, useLocalSearchParams } from "expo-router";
import { useState } from "react";
import { Pressable, Text } from "react-native";
import type { HospitalCard, Page } from "@shared/types";
import { HospitalItem } from "@/components/cards";
import { C, Field, Icon, Load, Pager, P, Screen } from "@/components/ui";
import { useI18n } from "@/lib/i18n";
import { useApi } from "@/lib/useApi";
import { useDebounced } from "@/lib/useDebounced";

export default function Hospitals() {
  const { t } = useI18n();
  const params = useLocalSearchParams<{ emergency?: string }>();
  const [q, setQ] = useState("");
  const [city, setCity] = useState("");
  const [emergency, setEmergency] = useState(params.emergency === "true");
  const [page, setPage] = useState(1);
  const dq = useDebounced(q.trim());
  const dcity = useDebounced(city.trim());
  const res = useApi<Page<HospitalCard>>("/hospitals", { q: dq, city: dcity, emergency: emergency || undefined, page, page_size: 20 });

  return (
    <Screen>
      <Stack.Screen options={{ title: t("nav.hospitals") }} />
      <Field label={t("home.findHospital")} value={q} onChangeText={(v) => { setQ(v); setPage(1); }} returnKeyType="search" />
      <Field label={t("search.city")} placeholder={t("home.cityPlaceholder")} value={city} onChangeText={(v) => { setCity(v); setPage(1); }} />
      <Pressable onPress={() => { setEmergency(!emergency); setPage(1); }} accessibilityRole="checkbox" accessibilityState={{ checked: emergency }}
        style={{ flexDirection: "row", alignItems: "center", gap: 10, minHeight: 44 }}>
        <Icon name={emergency ? "checkbox" : "square-outline"} size={24} color={C.red700} />
        <Text style={{ fontSize: 15.5, color: C.text }}>{t("search.emergencyOnly")}</Text>
      </Pressable>
      <Load {...res}>
        {(r) => (
          <>
            <P muted small>{r.total} {t("search.results")}</P>
            {r.items.length === 0 && <P muted>{t("search.noHospitals")}</P>}
            {r.items.map((h) => <HospitalItem key={h.id} h={h} />)}
            <Pager page={r.page} pageSize={r.page_size} total={r.total} onPage={setPage} />
          </>
        )}
      </Load>
    </Screen>
  );
}
