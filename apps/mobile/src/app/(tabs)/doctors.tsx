import { useLocalSearchParams } from "expo-router";
import { useState } from "react";
import { Pressable, ScrollView, Text, View } from "react-native";
import type { DoctorCard, Page, Specialty } from "@shared/types";
import { DoctorItem } from "@/components/cards";
import { Alert, C, Field, Load, Pager, P, Screen, Segmented } from "@/components/ui";
import { useI18n } from "@/lib/i18n";
import { useApi } from "@/lib/useApi";
import { useDebounced } from "@/lib/useDebounced";

type Consult = "" | "in_person" | "online";

export default function Doctors() {
  const { t, lang } = useI18n();
  const params = useLocalSearchParams<{ q?: string; specialty?: string }>();
  const [q, setQ] = useState(params.q ?? "");
  const [city, setCity] = useState("");
  const [specialty, setSpecialty] = useState(params.specialty ?? "");
  const [consult, setConsult] = useState<Consult>("");
  const [page, setPage] = useState(1);
  // The tab stays mounted, so a search sent from another screen (a specialty chip, a condition page)
  // arrives as new params: apply it when it changes.
  const [seen, setSeen] = useState(params);
  if (seen.q !== params.q || seen.specialty !== params.specialty) {
    setSeen(params);
    setQ(params.q ?? "");
    setSpecialty(params.specialty ?? "");
    setPage(1);
  }
  // Wait until typing pauses before searching.
  const dq = useDebounced(q.trim());
  const dcity = useDebounced(city.trim());

  const specialties = useApi<Specialty[]>("/specialties");
  const res = useApi<Page<DoctorCard>>("/doctors", {
    q: dq, city: dcity, specialty, consultation_type: consult, page, page_size: 20,
  });

  const reset = <T,>(fn: (v: T) => void) => (v: T) => {
    fn(v);
    setPage(1);
  };

  return (
    <Screen>
      <Field label={t("home.findDoctor")} placeholder={t("home.searchPlaceholder")} value={q} onChangeText={reset(setQ)} returnKeyType="search" />
      <Field label={t("search.city")} placeholder={t("home.cityPlaceholder")} value={city} onChangeText={reset(setCity)} />

      <View style={{ gap: 6 }}>
        <Text style={{ fontWeight: "600", color: C.navy800 }}>{t("search.specialty")}</Text>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8 }}>
          {[{ slug: "", label: t("search.allSpecialties") }, ...(specialties.data ?? []).map((s) => ({ slug: s.slug, label: (lang === "hi" && s.name_hi) || s.name }))].map((s) => {
            const on = s.slug === specialty;
            return (
              <Pressable key={s.slug || "all"} onPress={() => reset(setSpecialty)(s.slug)} accessibilityRole="radio" accessibilityState={{ selected: on }}
                style={{ paddingHorizontal: 14, paddingVertical: 9, borderRadius: 999, borderWidth: 1,
                  borderColor: on ? C.brand600 : C.border, backgroundColor: on ? C.brand600 : C.white }}>
                <Text style={{ color: on ? C.white : C.navy800, fontWeight: "600" }}>{s.label}</Text>
              </Pressable>
            );
          })}
        </ScrollView>
      </View>

      <Segmented<Consult> value={consult} onChange={reset(setConsult)} options={[
        { value: "", label: t("search.any") }, { value: "in_person", label: t("search.inPerson") }, { value: "online", label: t("search.online") },
      ]} />

      {specialties.error && <Alert onRetry={specialties.reload}>{specialties.error}</Alert>}
      <Load {...res}>
        {(r) => (
          <>
            <P muted small>{r.total} {t("search.results")}</P>
            {r.items.length === 0 && <P muted>{t("search.noDoctors")}</P>}
            {r.items.map((d) => <DoctorItem key={d.id} d={d} />)}
            <Pager page={r.page} pageSize={r.page_size} total={r.total} onPage={setPage} />
          </>
        )}
      </Load>
    </Screen>
  );
}
