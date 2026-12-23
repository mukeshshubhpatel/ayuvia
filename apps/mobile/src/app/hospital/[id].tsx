import { Stack, useLocalSearchParams } from "expo-router";
import { Linking } from "react-native";
import type { HospitalDetail } from "@shared/types";
import { DoctorItem } from "@/components/cards";
import { Btn, CallBtn, Card, Chip, H1, H2, Load, P, Row, Screen } from "@/components/ui";
import { useI18n } from "@/lib/i18n";
import { useApi } from "@/lib/useApi";

export default function HospitalScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { t, lang } = useI18n();
  const res = useApi<HospitalDetail>(`/hospitals/${id}`);
  return (
    <Screen>
      <Stack.Screen options={{ title: res.data?.name ?? t("nav.hospitals") }} />
      <Load {...res}>
        {(h) => (
          <>
            <Card>
              <H1>{h.name}</H1>
              <P muted>{h.address}, {h.city}, {h.state}{h.postal_code ? ` ${h.postal_code}` : ""}</P>
              <Row wrap>
                {h.verification_status === "verified" && <Chip tone="green" icon="shield-checkmark" text={t("doctor.verified")} />}
                {h.has_emergency && <Chip tone="red" icon="medkit" text={t("hospital.emergency")} />}
                {h.hospital_type && <Chip text={h.hospital_type} />}
              </Row>
              {h.phone && <CallBtn kind="navy" number={h.phone} label={`${t("hospital.call")} ${h.phone}`} />}
              <Btn kind="outline" icon="navigate-outline" title={t("hospital.directions")} onPress={() => Linking.openURL(h.maps_url)} />
            </Card>
            {h.description && <Card><P>{h.description}</P></Card>}
            {h.departments.length > 0 && (
              <Card>
                <H2>{t("hospital.departments")}</H2>
                <Row wrap>{h.departments.map((d) => <Chip key={d.id} tone="brand" text={(lang === "hi" && d.name_hi) || d.name} />)}</Row>
              </Card>
            )}
            {h.facilities.length > 0 && (
              <Card>
                <H2>{t("hospital.facilities")}</H2>
                <Row wrap>{h.facilities.map((f) => <Chip key={f} text={f} />)}</Row>
              </Card>
            )}
            {h.doctors.length > 0 && <H2>{t("hospital.doctors")}</H2>}
            {h.doctors.map((d) => <DoctorItem key={d.id} d={d} />)}
          </>
        )}
      </Load>
    </Screen>
  );
}
