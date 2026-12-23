import { Field } from "./ui";

export function OtpField({ label, value, onChange }: { label: string; value: string; onChange: (v: string) => void }) {
  return (
    <Field label={label} value={value} onChangeText={(v) => onChange(v.replace(/\D/g, "").slice(0, 6))}
      keyboardType="number-pad" autoComplete="sms-otp" textContentType="oneTimeCode" maxLength={6}
      style={{ fontSize: 24, letterSpacing: 8, textAlign: "center", fontWeight: "700" }} />
  );
}
