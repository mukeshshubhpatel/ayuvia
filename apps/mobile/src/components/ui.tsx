// Building blocks for every screen. Colours match the website (apps/web/src/app/globals.css).
import Ionicons from "@expo/vector-icons/Ionicons";
import type { ComponentProps, ReactNode } from "react";
import {
  ActivityIndicator,
  Linking,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
  type StyleProp,
  type TextInputProps,
  type ViewStyle,
} from "react-native";
import { useI18n } from "@/lib/i18n";

export const C = {
  brand50: "#e8f5f4",
  brand100: "#cdeae8",
  brand600: "#087e8b",
  brand700: "#066571",
  navy700: "#1b4e68",
  navy800: "#123b50",
  navy900: "#0b2836",
  text: "#123b50",
  muted: "#475569",
  faint: "#64748b",
  border: "#cbd5e1",
  line: "#e2e8f0",
  bg: "#f8fafc",
  white: "#ffffff",
  red50: "#fef2f2",
  red100: "#fee2e2",
  red600: "#dc2626",
  red700: "#b91c1c",
  amber50: "#fffbeb",
  amber700: "#b45309",
  green50: "#ecfdf5",
  green700: "#047857",
  blue50: "#eff6ff",
  blue700: "#1d4ed8",
};

export type IconName = ComponentProps<typeof Ionicons>["name"];

export function Icon({ name, size = 20, color = C.navy800 }: { name: IconName; size?: number; color?: string }) {
  return <Ionicons name={name} size={size} color={color} accessible={false} />;
}

/** Scrolling page body with standard padding. Headers come from the navigator. */
export function Screen({ children, padded = true }: { children: ReactNode; padded?: boolean }) {
  return (
    <ScrollView
      style={{ flex: 1, backgroundColor: C.bg }}
      contentContainerStyle={[padded && { padding: 16, gap: 14 }, { paddingBottom: 32 }]}
      keyboardShouldPersistTaps="handled"
    >
      {children}
    </ScrollView>
  );
}

export function H1({ children }: { children: ReactNode }) {
  return <Text accessibilityRole="header" style={s.h1}>{children}</Text>;
}

export function H2({ children }: { children: ReactNode }) {
  return <Text accessibilityRole="header" style={s.h2}>{children}</Text>;
}

export function P({ children, muted, small, style }: { children: ReactNode; muted?: boolean; small?: boolean; style?: object }) {
  return <Text style={[s.p, muted && { color: C.muted }, small && { fontSize: 13, lineHeight: 19 }, style]}>{children}</Text>;
}

export function Card({ children, style, onPress, label }: { children: ReactNode; style?: StyleProp<ViewStyle>; onPress?: () => void; label?: string }) {
  if (!onPress) return <View style={[s.card, style]}>{children}</View>;
  return (
    <Pressable onPress={onPress} accessibilityRole="button" accessibilityLabel={label}
      style={({ pressed }) => [s.card, style, pressed && { borderColor: C.brand600, opacity: 0.92 }]}>
      {children}
    </Pressable>
  );
}

type BtnKind = "primary" | "navy" | "outline" | "ghost" | "danger" | "white";

const BTN: Record<BtnKind, { bg: string; fg: string; border: string }> = {
  primary: { bg: C.brand600, fg: C.white, border: C.brand600 },
  navy: { bg: C.navy800, fg: C.white, border: C.navy800 },
  outline: { bg: C.white, fg: C.navy800, border: C.border },
  ghost: { bg: "transparent", fg: C.brand700, border: "transparent" },
  danger: { bg: C.red700, fg: C.white, border: C.red700 },
  white: { bg: C.white, fg: C.red700, border: C.white },
};

export function Btn({
  title, onPress, kind = "primary", icon, disabled, busy, style, small, label,
}: {
  title: string; label?: string; onPress?: () => void; kind?: BtnKind; icon?: IconName; disabled?: boolean; busy?: boolean; style?: StyleProp<ViewStyle>; small?: boolean;
}) {
  const k = BTN[kind];
  const off = disabled || busy;
  return (
    <Pressable
      onPress={off ? undefined : onPress}
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityState={{ disabled: !!off, busy: !!busy }}
      style={({ pressed }) => [
        s.btn,
        small && { minHeight: 38, paddingVertical: 6, paddingHorizontal: 12 },
        { backgroundColor: k.bg, borderColor: k.border },
        off && { opacity: 0.5 },
        pressed && !off && { opacity: 0.85 },
        style,
      ]}
    >
      {busy ? <ActivityIndicator color={k.fg} /> : icon ? <Icon name={icon} size={18} color={k.fg} /> : null}
      {title ? <Text style={[s.btnText, { color: k.fg }, small && { fontSize: 14 }]}>{title}</Text> : null}
    </Pressable>
  );
}

/** Opens the phone dialler. Used for 108/112 and hospital numbers. */
export function CallBtn({ number, label, kind = "danger", small }: { number: string; label?: string; kind?: BtnKind; small?: boolean }) {
  return <Btn kind={kind} small={small} icon="call" title={label ?? number} onPress={() => Linking.openURL(`tel:${number}`)} />;
}

export function Field({ label, hint, prefix, ...input }: TextInputProps & { label: string; hint?: string; prefix?: string }) {
  return (
    <View style={{ gap: 6 }}>
      <Text style={s.label}>{label}</Text>
      <View style={{ flexDirection: "row" }}>
        {prefix && <Text style={s.prefix}>{prefix}</Text>}
        <TextInput
          placeholderTextColor={C.faint}
          accessibilityLabel={label}
          {...input}
          style={[s.input, prefix ? { borderTopLeftRadius: 0, borderBottomLeftRadius: 0, flex: 1 } : { flex: 1 }, input.multiline && { minHeight: 90, textAlignVertical: "top" }, input.style]}
        />
      </View>
      {hint && <Text style={s.hint}>{hint}</Text>}
    </View>
  );
}

export function Label({ children }: { children: ReactNode }) {
  return <Text style={s.label}>{children}</Text>;
}

type AlertKind = "error" | "info" | "success" | "warning";
const ALERT: Record<AlertKind, { bg: string; fg: string; icon: IconName }> = {
  error: { bg: C.red50, fg: C.red700, icon: "alert-circle" },
  info: { bg: C.blue50, fg: C.blue700, icon: "information-circle" },
  success: { bg: C.green50, fg: C.green700, icon: "checkmark-circle" },
  warning: { bg: C.amber50, fg: C.amber700, icon: "warning" },
};

export function Alert({ children, kind = "error", onRetry }: { children: ReactNode; kind?: AlertKind; onRetry?: () => void }) {
  const { t } = useI18n();
  const a = ALERT[kind];
  return (
    <View accessibilityRole="alert" style={[s.alert, { backgroundColor: a.bg }]}>
      <Icon name={a.icon} color={a.fg} />
      <View style={{ flex: 1, gap: 6 }}>
        <Text style={{ color: a.fg, fontSize: 15, lineHeight: 21 }}>{children}</Text>
        {onRetry && (
          <Pressable onPress={onRetry} accessibilityRole="button">
            <Text style={{ color: a.fg, fontWeight: "700", textDecorationLine: "underline" }}>{t("common.retry")}</Text>
          </Pressable>
        )}
      </View>
    </View>
  );
}

export function Loading() {
  return (
    <View style={{ padding: 32, alignItems: "center" }}>
      <ActivityIndicator size="large" color={C.brand600} />
    </View>
  );
}

/** Loading spinner, error with retry, or the content once data has arrived. */
export function Load<T>({ data, error, reload, children }: { data: T | undefined; error?: string; reload: () => void; children: (d: T) => ReactNode }) {
  if (error) return <Alert onRetry={reload}>{error}</Alert>;
  if (data === undefined) return <Loading />;
  return <>{children(data)}</>;
}

export function Chip({ text, tone = "plain", icon }: { text: string; tone?: "plain" | "brand" | "red" | "amber" | "green" | "navy"; icon?: IconName }) {
  const map = {
    plain: [C.line, C.muted], brand: [C.brand50, C.brand700], red: [C.red100, C.red700],
    amber: [C.amber50, C.amber700], green: [C.green50, C.green700], navy: [C.navy800, C.white],
  } as const;
  const [bg, fg] = map[tone];
  return (
    <View style={[s.chip, { backgroundColor: bg }]}>
      {icon && <Icon name={icon} size={13} color={fg} />}
      <Text style={{ color: fg, fontSize: 12.5, fontWeight: "600" }}>{text}</Text>
    </View>
  );
}

export function Row({ children, gap = 8, wrap, style }: { children: ReactNode; gap?: number; wrap?: boolean; style?: StyleProp<ViewStyle> }) {
  return <View style={[{ flexDirection: "row", alignItems: "center", gap }, wrap && { flexWrap: "wrap" }, style]}>{children}</View>;
}

/** Two or more mutually exclusive options shown as buttons. */
export function Segmented<T extends string>({ value, options, onChange }: { value: T; options: { value: T; label: string }[]; onChange: (v: T) => void }) {
  return (
    <View style={{ flexDirection: "row", gap: 8, flexWrap: "wrap" }}>
      {options.map((o) => {
        const on = o.value === value;
        return (
          <Pressable key={o.value} onPress={() => onChange(o.value)} accessibilityRole="radio" accessibilityState={{ selected: on }}
            style={[s.seg, on && { borderColor: C.brand600, backgroundColor: C.brand50 }]}>
            <Text style={{ color: on ? C.brand700 : C.navy800, fontWeight: "600" }}>{o.label}</Text>
          </Pressable>
        );
      })}
    </View>
  );
}

export function Bullets({ items, color = C.text }: { items: string[]; color?: string }) {
  return (
    <View style={{ gap: 6 }}>
      {items.map((it, i) => (
        <View key={i} style={{ flexDirection: "row", gap: 8 }}>
          <Text style={{ color, fontSize: 15, lineHeight: 22 }}>•</Text>
          <Text style={{ color, fontSize: 15, lineHeight: 22, flex: 1 }}>{it}</Text>
        </View>
      ))}
    </View>
  );
}

/** Previous / next page controls for paged API results. */
export function Pager({ page, pageSize, total, onPage }: { page: number; pageSize: number; total: number; onPage: (p: number) => void }) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  if (pages <= 1) return null;
  return (
    <Row style={{ justifyContent: "space-between" }}>
      <Btn small kind="outline" icon="chevron-back" title="" label="Previous page" disabled={page <= 1} onPress={() => onPage(page - 1)} />
      <Text style={{ color: C.muted }}>{page} / {pages}</Text>
      <Btn small kind="outline" icon="chevron-forward" title="" label="Next page" disabled={page >= pages} onPress={() => onPage(page + 1)} />
    </Row>
  );
}

export const s = StyleSheet.create({
  h1: { fontSize: 24, fontWeight: "800", color: C.navy900, lineHeight: 30 },
  h2: { fontSize: 18, fontWeight: "700", color: C.navy900, lineHeight: 24 },
  p: { fontSize: 15.5, lineHeight: 23, color: C.text },
  card: { backgroundColor: C.white, borderRadius: 16, borderWidth: 1, borderColor: C.line, padding: 16, gap: 8 },
  btn: {
    minHeight: 48, borderRadius: 12, borderWidth: 1, paddingHorizontal: 16, paddingVertical: 10,
    flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 8,
  },
  btnText: { fontSize: 16, fontWeight: "700" },
  label: { fontSize: 14, fontWeight: "600", color: C.navy800 },
  hint: { fontSize: 12.5, color: C.faint, lineHeight: 18 },
  input: {
    minHeight: 48, borderWidth: 1, borderColor: C.border, borderRadius: 12, paddingHorizontal: 14, paddingVertical: 10,
    fontSize: 16, color: C.navy900, backgroundColor: C.white,
  },
  prefix: {
    borderWidth: 1, borderRightWidth: 0, borderColor: C.border, borderTopLeftRadius: 12, borderBottomLeftRadius: 12,
    paddingHorizontal: 12, textAlignVertical: "center", lineHeight: 46, color: C.muted, backgroundColor: C.bg, fontSize: 16,
  },
  alert: { flexDirection: "row", gap: 10, padding: 12, borderRadius: 12, alignItems: "flex-start" },
  chip: { flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: 9, paddingVertical: 4, borderRadius: 999, alignSelf: "flex-start" },
  seg: { minHeight: 44, paddingHorizontal: 14, justifyContent: "center", borderWidth: 1, borderColor: C.border, borderRadius: 12, backgroundColor: C.white },
});
