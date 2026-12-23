import { Tabs } from "expo-router";
import { C, Icon, type IconName } from "@/components/ui";
import { useI18n } from "@/lib/i18n";

export default function TabLayout() {
  const { t } = useI18n();
  const icon = (name: IconName) =>
    function TabIcon({ color }: { color: unknown }) {
      return <Icon name={name} size={24} color={typeof color === "string" ? color : C.faint} />;
    };
  return (
    <Tabs
      screenOptions={{
        tabBarActiveTintColor: C.brand600,
        tabBarInactiveTintColor: C.faint,
        headerStyle: { backgroundColor: C.navy800 },
        headerTintColor: C.white,
        headerTitleStyle: { fontWeight: "700" },
        tabBarLabelStyle: { fontSize: 11.5, fontWeight: "600" },
      }}
    >
      <Tabs.Screen name="index" options={{ title: "AYUVIA", tabBarLabel: t("app.home"), tabBarIcon: icon("home-outline") }} />
      <Tabs.Screen name="doctors" options={{ title: t("nav.doctors"), tabBarIcon: icon("people-outline") }} />
      <Tabs.Screen name="check" options={{ title: t("nav.symptoms"), tabBarLabel: t("app.tabCheck"), tabBarIcon: icon("pulse-outline") }} />
      <Tabs.Screen name="appointments" options={{ title: t("account.appointments"), tabBarLabel: t("app.tabBookings"), tabBarIcon: icon("calendar-outline") }} />
      <Tabs.Screen name="more" options={{ title: t("app.more"), tabBarIcon: icon("menu-outline") }} />
    </Tabs>
  );
}
