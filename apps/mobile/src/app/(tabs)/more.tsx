import { useRouter, type Href } from "expo-router";
import { Pressable, Text, View } from "react-native";
import type { MsgKey } from "@shared/messages";
import type { Lang } from "@shared/types";
import { SignInPrompt } from "@/components/SignInPrompt";
import { Btn, C, Card, H2, Icon, type IconName, Loading, P, Screen, Segmented } from "@/components/ui";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { API_URL } from "@/lib/config";
import { useI18n } from "@/lib/i18n";

const LINKS: { href: Href; icon: IconName; label: MsgKey }[] = [
  { href: "/hospitals", icon: "business-outline", label: "nav.hospitals" },
  { href: "/conditions", icon: "book-outline", label: "nav.conditions" },
  { href: "/medicines", icon: "medkit-outline", label: "nav.medicines" },
  { href: "/interactions", icon: "shuffle-outline", label: "ix.title" },
  { href: "/emergency", icon: "call-outline", label: "nav.emergency" },
];

export default function More() {
  const { t, lang, setLang } = useI18n();
  const { user, ready, signOut, refresh } = useAuth();
  const router = useRouter();

  async function changeLang(l: Lang) {
    setLang(l);
    // Keep the account's language in step, so SMS and future sign-ins use it too.
    if (user && user.preferred_language !== l) {
      try {
        await api("/patients/me", { method: "PATCH", body: { preferred_language: l } });
        await refresh();
      } catch {
        /* the app language still changed; the account keeps its old setting */
      }
    }
  }

  return (
    <Screen>
      {!ready ? <Loading /> : user ? (
        <Card>
          <P small muted>{t("app.signedInAs")}</P>
          <Text style={{ fontSize: 18, fontWeight: "700", color: C.navy900 }}>{user.full_name}</Text>
          <P muted>+91 {user.phone.replace(/\D/g, "").slice(-10)}</P>
          <Btn kind="outline" icon="person-outline" title={t("account.profile")} onPress={() => router.push("/profile")} />
          <Btn kind="ghost" icon="log-out-outline" title={t("nav.logout")} onPress={signOut} />
        </Card>
      ) : (
        <SignInPrompt />
      )}

      <Card>
        <H2>{t("auth.language")}</H2>
        <Segmented<Lang> value={lang} onChange={changeLang} options={[{ value: "en", label: "English" }, { value: "hi", label: "हिंदी" }]} />
      </Card>

      <Card style={{ padding: 0, gap: 0 }}>
        {LINKS.map((l, i) => (
          <Pressable key={l.label} onPress={() => router.push(l.href)} accessibilityRole="button"
            style={({ pressed }) => ({
              flexDirection: "row", alignItems: "center", gap: 12, paddingHorizontal: 16, minHeight: 54,
              borderTopWidth: i ? 1 : 0, borderTopColor: C.line, backgroundColor: pressed ? C.brand50 : "transparent",
            })}>
            <Icon name={l.icon} color={l.href === "/emergency" ? C.red700 : C.brand700} />
            <Text style={{ flex: 1, fontSize: 16, color: C.navy900, fontWeight: "600" }}>{t(l.label)}</Text>
            <Icon name="chevron-forward" size={18} color={C.faint} />
          </Pressable>
        ))}
      </Card>

      <View style={{ gap: 4, paddingHorizontal: 4 }}>
        <P small muted>{t("health.disclaimer")}</P>
        {__DEV__ && <P small muted>{t("app.server")}: {API_URL}</P>}
      </View>
    </Screen>
  );
}
