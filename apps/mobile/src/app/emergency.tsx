import { Stack, useRouter } from "expo-router";
import { Linking, Pressable, Text, View } from "react-native";
import { Bullets, C, CallBtn, Card, H2, Icon, type IconName, P, Screen } from "@/components/ui";
import { useI18n } from "@/lib/i18n";

// Same numbers and warning signs as the website's emergency page.
const NUMBERS: { n: string; en: string; hi: string; icon: IconName }[] = [
  { n: "112", en: "National emergency number (police, fire, ambulance)", hi: "राष्ट्रीय आपातकालीन नंबर (पुलिस, अग्निशमन, एम्बुलेंस)", icon: "alert-circle" },
  { n: "108", en: "Emergency ambulance (most states)", hi: "आपातकालीन एम्बुलेंस (अधिकांश राज्य)", icon: "car" },
  { n: "102", en: "Ambulance for pregnant women and infants", hi: "गर्भवती महिलाओं और शिशुओं के लिए एम्बुलेंस", icon: "heart" },
  { n: "14416", en: "Tele-MANAS mental health support, 24×7", hi: "टेली-मानस मानसिक स्वास्थ्य सहायता, 24×7", icon: "chatbubbles" },
];

const SIGNS = {
  en: [
    "Chest pain or pressure lasting more than a few minutes",
    "Sudden weakness or numbness of the face, arm or leg, slurred speech or confusion",
    "Severe difficulty breathing, or blue lips",
    "Unconsciousness, a seizure, or not responding normally",
    "Heavy bleeding that does not stop with pressure",
    "Severe burns, a serious injury or a road accident",
    "Thoughts of harming yourself or ending your life",
  ],
  hi: [
    "सीने में दर्द या दबाव जो कुछ मिनट से अधिक रहे",
    "चेहरे, हाथ या पैर में अचानक कमज़ोरी या सुन्नपन, अस्पष्ट बोली या भ्रम",
    "साँस लेने में गंभीर कठिनाई, या होंठ नीले पड़ना",
    "बेहोशी, दौरा पड़ना, या सामान्य रूप से प्रतिक्रिया न देना",
    "दबाने पर भी न रुकने वाला भारी रक्तस्राव",
    "गंभीर जलन, गंभीर चोट या सड़क दुर्घटना",
    "ख़ुद को नुकसान पहुँचाने या जीवन समाप्त करने के विचार",
  ],
};

export default function Emergency() {
  const { t, lang } = useI18n();
  const router = useRouter();
  return (
    <Screen>
      <Stack.Screen options={{ title: t("nav.emergency"), headerStyle: { backgroundColor: C.red700 } }} />
      <View style={{ backgroundColor: C.red700, borderRadius: 16, padding: 18, gap: 12 }}>
        <Text style={{ color: C.white, fontSize: 17, lineHeight: 24, fontWeight: "600" }}>{t("emergency.strip")}</Text>
        <CallBtn number="112" kind="white" label={t("emergency.call")} />
      </View>
      {NUMBERS.map(({ n, icon, ...label }) => (
        <Pressable key={n} onPress={() => Linking.openURL(`tel:${n}`)} accessibilityRole="button" accessibilityLabel={`${n}, ${label[lang]}`}
          style={({ pressed }) => ({
            flexDirection: "row", alignItems: "center", gap: 14, backgroundColor: pressed ? C.red50 : C.white,
            borderRadius: 16, borderWidth: 1, borderColor: C.line, padding: 14,
          })}>
          <View style={{ width: 48, height: 48, borderRadius: 12, backgroundColor: C.red50, alignItems: "center", justifyContent: "center" }}>
            <Icon name={icon} size={24} color={C.red700} />
          </View>
          <View style={{ flex: 1 }}>
            <Text style={{ fontSize: 22, fontWeight: "800", color: C.navy900 }}>{n}</Text>
            <Text style={{ color: C.muted, lineHeight: 19 }}>{label[lang]}</Text>
          </View>
          <Icon name="call" color={C.red700} />
        </Pressable>
      ))}
      <Card>
        <H2>{lang === "hi" ? "तुरंत मदद लें अगर किसी को:" : "Call for help immediately if someone has:"}</H2>
        <Bullets items={SIGNS[lang]} />
        <P small muted>{lang === "hi" ? "नज़दीकी आपातकालीन सेवा वाला अस्पताल खोजें:" : "Find a nearby hospital with emergency services:"}</P>
        <Pressable onPress={() => router.push({ pathname: "/hospitals", params: { emergency: "true" } })} accessibilityRole="link">
          <Text style={{ color: C.brand700, fontWeight: "700", fontSize: 16 }}>{t("nav.hospitals")} →</Text>
        </Pressable>
      </Card>
    </Screen>
  );
}
