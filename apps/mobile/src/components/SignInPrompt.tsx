import { useRouter } from "expo-router";
import { View } from "react-native";
import { useI18n } from "@/lib/i18n";
import { Btn, Card, Icon, P, C } from "./ui";

/** Shown instead of a screen that needs an account. Signing in returns to the screen underneath. */
export function SignInPrompt() {
  const { t } = useI18n();
  const router = useRouter();
  return (
    <Card style={{ alignItems: "center", gap: 12, paddingVertical: 28 }}>
      <Icon name="lock-closed-outline" size={36} color={C.brand600} />
      <P style={{ textAlign: "center" }}>{t("app.signInFor")}</P>
      <View style={{ alignSelf: "stretch", gap: 10 }}>
        <Btn title={t("nav.login")} onPress={() => router.push("/login")} />
        <Btn kind="outline" title={t("nav.register")} onPress={() => router.push("/register")} />
      </View>
    </Card>
  );
}
