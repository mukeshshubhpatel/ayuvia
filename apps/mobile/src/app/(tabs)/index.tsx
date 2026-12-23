import { useRouter } from "expo-router";
import { useState } from "react";
import { Pressable, Text, View } from "react-native";
import type { MsgKey } from "@shared/messages";
import type { Specialty } from "@shared/types";
import { EmergencyStrip } from "@/components/cards";
import { Btn, C, Card, Chip, Field, H1, H2, Icon, type IconName, Load, P, Row, Screen } from "@/components/ui";
import { useI18n } from "@/lib/i18n";
import { useApi } from "@/lib/useApi";

const TOOLS: { href: "/check" | "/conditions" | "/medicines" | "/interactions"; icon: IconName; title: MsgKey; body: MsgKey }[] = [
  { href: "/check", icon: "pulse", title: "home.tool.symptoms", body: "home.tool.symptomsB" },
  { href: "/conditions", icon: "book", title: "home.tool.conditions", body: "home.tool.conditionsB" },
  { href: "/medicines", icon: "medkit", title: "home.tool.medicines", body: "home.tool.medicinesB" },
  { href: "/interactions", icon: "shuffle", title: "home.tool.interactions", body: "home.tool.interactionsB" },
];

export default function Home() {
  const { t, lang } = useI18n();
  const router = useRouter();
  const [q, setQ] = useState("");
  const specialties = useApi<Specialty[]>("/specialties");

  return (
    <Screen>
      <EmergencyStrip />

      <View style={{ gap: 6 }}>
        <H1>{t("home.title")}</H1>
        <P muted>{t("home.subtitle")}</P>
      </View>

      <Card>
        <Field label={t("home.findDoctor")} placeholder={t("home.searchPlaceholder")} value={q} onChangeText={setQ}
          returnKeyType="search" onSubmitEditing={() => router.push({ pathname: "/doctors", params: { q } })} />
        <Btn icon="search" title={t("home.findDoctor")} onPress={() => router.push({ pathname: "/doctors", params: { q } })} />
        <Btn kind="outline" icon="business-outline" title={t("home.findHospital")} onPress={() => router.push("/hospitals")} />
      </Card>

      <H2>{t("home.tools")}</H2>
      <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 10 }}>
        {TOOLS.map((tool) => (
          <Pressable key={tool.href} onPress={() => router.push(tool.href)} accessibilityRole="button"
            style={({ pressed }) => ({
              width: "48%", flexGrow: 1, backgroundColor: C.white, borderRadius: 16, borderWidth: 1,
              borderColor: pressed ? C.brand600 : C.line, padding: 14, gap: 6,
            })}>
            <View style={{ width: 40, height: 40, borderRadius: 12, backgroundColor: C.brand50, alignItems: "center", justifyContent: "center" }}>
              <Icon name={tool.icon} color={C.brand700} />
            </View>
            <Text style={{ fontWeight: "700", color: C.navy900, fontSize: 15 }}>{t(tool.title)}</Text>
            <Text style={{ color: C.muted, fontSize: 13, lineHeight: 18 }}>{t(tool.body)}</Text>
          </Pressable>
        ))}
      </View>

      <H2>{t("home.explore")}</H2>
      <Load {...specialties}>
        {(list) => (
          <Row wrap>
            {list.map((sp) => (
              <Pressable key={sp.id} accessibilityRole="button" onPress={() => router.push({ pathname: "/doctors", params: { specialty: sp.slug } })}>
                <Chip tone="brand" text={(lang === "hi" && sp.name_hi) || sp.name} />
              </Pressable>
            ))}
          </Row>
        )}
      </Load>
    </Screen>
  );
}
