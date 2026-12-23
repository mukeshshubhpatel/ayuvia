// Symptom checker. Same steps and request logic as the website (apps/web/src/app/symptom-checker/SymptomChecker.tsx);
// the medical decisions are made by the API, never here.
import { useRouter } from "expo-router";
import { type ComponentRef, useRef, useState } from "react";
import { Linking, Pressable, ScrollView, Text, View } from "react-native";
import type { MsgKey } from "@shared/messages";
import type { AssessResult, Recognised, SymptomItem, TriageLevel } from "@shared/types";
import { Alert, Btn, Bullets, C, Card, Chip, Field, H2, Icon, Label, Loading, P, Row, Segmented } from "@/components/ui";
import { api } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { useApi } from "@/lib/useApi";
import { useDebounced } from "@/lib/useDebounced";

type Step = 1 | 2 | 3 | "result";
type Sex = "female" | "male" | "other" | "";
type Severity = "mild" | "moderate" | "severe" | "";

interface ParseResult {
  recognised: Recognised[];
  duration_days: number | null;
  method: "words" | "ai";
}

const LEVEL_STYLE: Record<TriageLevel, { bg: string; border: string; fg: string }> = {
  emergency: { bg: C.red700, border: C.red700, fg: C.white },
  urgent: { bg: "#fff7ed", border: "#fdba74", fg: "#9a3412" },
  soon: { bg: C.amber50, border: "#fcd34d", fg: "#78350f" },
  routine: { bg: C.brand50, border: C.brand100, fg: "#0b3f46" },
  self_care: { bg: C.green50, border: "#a7f3d0", fg: "#064e3b" },
};

const CALL_LABEL: Record<string, string> = { "112": "112", "108": "108 Ambulance", "102": "102", "14416": "Tele-MANAS 14416" };

const digits = (v: string, max: number) => {
  const d = v.replace(/\D/g, "").slice(0, 4);
  return d && Number(d) > max ? String(max) : d;
};

export default function SymptomChecker() {
  const { t, lang } = useI18n();
  const scroll = useRef<ComponentRef<typeof ScrollView>>(null);
  const [step, setStep] = useState<Step>(1);

  const [years, setYears] = useState("");
  const [months, setMonths] = useState("");
  const [sex, setSex] = useState<Sex>("");
  const [pregnant, setPregnant] = useState(false);

  const [text, setText] = useState("");
  const [parsedText, setParsedText] = useState<string | null>(null);
  const [answers, setAnswers] = useState<Record<string, boolean>>({});
  const [names, setNames] = useState<Record<string, string>>({});
  const [filter, setFilter] = useState("");
  const dfilter = useDebounced(filter.trim().toLowerCase(), 150);

  const [days, setDays] = useState("");
  const [severity, setSeverity] = useState<Severity>("");
  const [aiConsent, setAiConsent] = useState(false);

  const [result, setResult] = useState<AssessResult | null>(null);
  const [parseNote, setParseNote] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const settings = useApi<{ ai_available: boolean }>("/symptom-checker/settings").data;
  const symptoms = useApi<SymptomItem[]>("/symptom-checker/symptoms", { lang });
  const symptomList = symptoms.data;
  const aiOn = !!settings?.ai_available && aiConsent;

  const age = months ? Number(months) / 12 : years ? Number(years) : null;
  const canBePregnant = sex === "female" && (age === null || (age >= 10 && age <= 60));
  const nameOf = (code: string) => symptomList?.find((s) => s.code === code)?.name ?? names[code] ?? code.replace(/_/g, " ");
  const present = Object.entries(answers).filter(([, v]) => v).map(([c]) => c);
  const absent = Object.entries(answers).filter(([, v]) => !v).map(([c]) => c);
  const visible = (symptomList ?? []).filter((s) => !(s.code in answers) && (dfilter ? s.name.toLowerCase().includes(dfilter) : s.common));

  const goto = (s: Step) => {
    setStep(s);
    scroll.current?.scrollTo({ y: 0, animated: true });
  };

  function toggle(code: string, name?: string) {
    setAnswers((a) => {
      const next = { ...a };
      if (code in next) delete next[code];
      else next[code] = true;
      return next;
    });
    if (name) setNames((n) => ({ ...n, [code]: name }));
  }

  async function readText() {
    setError(null);
    setParseNote(null);
    setBusy(true);
    try {
      const r = await api<ParseResult>("/symptom-checker/parse", { method: "POST", body: { text, lang, ai_consent: aiOn } });
      setParsedText(text);
      setAnswers((a) => {
        const next = { ...a };
        for (const s of r.recognised) next[s.code] = s.present;
        return next;
      });
      setNames((n) => ({ ...n, ...Object.fromEntries(r.recognised.map((s) => [s.code, s.name])) }));
      if (r.duration_days != null && !days) setDays(String(r.duration_days));
      setParseNote(r.recognised.length ? t("sc.found") : t("sc.foundNone"));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function assess(extra: Record<string, boolean> = {}) {
    const all = { ...answers, ...extra };
    const freeText = text.trim() && text !== parsedText ? text.trim() : undefined;
    if (!Object.values(all).some(Boolean) && !freeText) {
      setError(t("sc.needSymptom"));
      goto(2);
      return;
    }
    setError(null);
    setBusy(true);
    try {
      const r = await api<AssessResult>("/symptom-checker/assess", {
        method: "POST",
        body: {
          age, sex: sex || null, pregnant: canBePregnant && pregnant,
          symptoms: Object.entries(all).map(([code, p]) => ({ code, present: p })),
          text: freeText, duration_days: days ? Number(days) : null, severity: severity || null,
          lang, ai_consent: aiOn,
        },
      });
      // Keep what the text was read as, so follow-up answers re-send explicit symptoms instead of the text.
      const fromText = Object.fromEntries(r.recognised_symptoms.map((s) => [s.code, s.present]));
      setAnswers({ ...fromText, ...all });
      setNames((n) => ({ ...n, ...Object.fromEntries(r.recognised_symptoms.map((s) => [s.code, s.name])) }));
      if (freeText) setParsedText(text);
      setResult(r);
      goto("result");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  function restart() {
    setYears(""); setMonths(""); setSex(""); setPregnant(false);
    setText(""); setParsedText(null); setAnswers({}); setFilter("");
    setDays(""); setSeverity(""); setAiConsent(false);
    setResult(null); setParseNote(null); setError(null);
    goto(1);
  }

  const steps: [1 | 2 | 3, MsgKey][] = [[1, "sc.step1"], [2, "sc.step2"], [3, "sc.step3"]];

  return (
    <ScrollView ref={scroll} style={{ flex: 1, backgroundColor: C.bg }} contentContainerStyle={{ padding: 16, gap: 14, paddingBottom: 40 }}
      keyboardShouldPersistTaps="handled">
      <View accessibilityRole="summary" style={{ flexDirection: "row", gap: 10, alignItems: "center", backgroundColor: C.red50,
        borderColor: C.red100, borderWidth: 1, borderRadius: 14, padding: 12 }}>
        <Icon name="warning" color={C.red700} />
        <Text style={{ flex: 1, color: C.red700, fontSize: 13.5, lineHeight: 19 }}>{t("sc.emergencyFirst")}</Text>
        <Btn small kind="danger" icon="call" title="112" onPress={() => Linking.openURL("tel:112")} />
      </View>

      {step !== "result" && (
        <View style={{ flexDirection: "row", gap: 6 }} accessibilityLabel="Steps">
          {steps.map(([n, key]) => {
            const cur = step === n;
            const done = (step as number) > n;
            return (
              <View key={n} style={{ flex: cur ? 2.4 : 1, flexDirection: "row", alignItems: "center", gap: 6, paddingHorizontal: 8, paddingVertical: 8,
                borderRadius: 12, borderWidth: 1, borderColor: cur ? C.brand600 : C.line, backgroundColor: cur ? C.brand50 : C.white }}>
                <View style={{ width: 22, height: 22, borderRadius: 11, alignItems: "center", justifyContent: "center", backgroundColor: cur ? C.brand600 : C.line }}>
                  {done ? <Icon name="checkmark" size={14} color={C.muted} /> : <Text style={{ fontSize: 12, fontWeight: "700", color: cur ? C.white : C.muted }}>{n}</Text>}
                </View>
                {cur && <Text numberOfLines={1} style={{ flex: 1, color: C.brand700, fontWeight: "600", fontSize: 13 }}>{t(key)}</Text>}
              </View>
            );
          })}
        </View>
      )}

      {step === 1 && (
        <Card style={{ gap: 16 }}>
          <Field label={`${t("sc.age")} (${t("sc.ageYears")})`} hint={t("sc.ageHint")} keyboardType="number-pad" value={years}
            onChangeText={(v) => { const d = digits(v, 120); setYears(d); if (d) setMonths(""); }} />
          <Field label={t("sc.ageMonths")} keyboardType="number-pad" value={months}
            onChangeText={(v) => { const d = digits(v, 11); setMonths(d); if (d) setYears(""); }} />
          <View style={{ gap: 6 }}>
            <Label>{t("sc.sex")}</Label>
            <Segmented<Sex> value={sex} onChange={(v) => setSex(sex === v ? "" : v)}
              options={(["female", "male", "other"] as const).map((s) => ({ value: s, label: t(`sc.${s}`) }))} />
          </View>
          {canBePregnant && <Check checked={pregnant} onChange={setPregnant} label={t("sc.pregnant")} />}
          <Btn title={t("sc.next")} icon="arrow-forward" onPress={() => goto(2)} />
        </Card>
      )}

      {step === 2 && (
        <Card style={{ gap: 16 }}>
          <Field label={t("sc.describe")} placeholder={t("sc.describeHint")} value={text} onChangeText={setText} multiline maxLength={1000} />
          <Btn kind="outline" small icon={aiOn ? "sparkles-outline" : "search-outline"} title={t("sc.readText")}
            busy={busy} disabled={text.trim().length < 2} onPress={readText} />
          {settings?.ai_available && <Check checked={aiConsent} onChange={setAiConsent} label={t("sc.aiConsent")} small />}
          {parseNote && <P small muted>{parseNote}</P>}

          {(present.length > 0 || absent.length > 0) && (
            <View style={{ gap: 8 }}>
              <Label>{t("sc.selected")}</Label>
              <Row wrap>
                {present.map((c) => (
                  <Pressable key={c} onPress={() => toggle(c)} accessibilityRole="button" accessibilityLabel={`${t("ix.remove")} ${nameOf(c)}`}
                    style={{ flexDirection: "row", alignItems: "center", gap: 4, backgroundColor: C.brand600, borderRadius: 999, paddingHorizontal: 12, paddingVertical: 7 }}>
                    <Text style={{ color: C.white, fontWeight: "600" }}>{nameOf(c)}</Text>
                    <Icon name="close" size={14} color={C.white} />
                  </Pressable>
                ))}
                {absent.map((c) => (
                  <Pressable key={c} onPress={() => toggle(c)} accessibilityRole="button" accessibilityLabel={`${t("sc.notPresent")}: ${nameOf(c)}`}
                    style={{ flexDirection: "row", alignItems: "center", gap: 4, backgroundColor: C.line, borderRadius: 999, paddingHorizontal: 12, paddingVertical: 7 }}>
                    <Text style={{ color: C.muted, textDecorationLine: "line-through" }}>{nameOf(c)}</Text>
                    <Icon name="close" size={14} color={C.muted} />
                  </Pressable>
                ))}
              </Row>
            </View>
          )}

          <View style={{ gap: 8 }}>
            <Label>{t("sc.pick")}</Label>
            <Field label={t("sc.searchSymptoms")} value={filter} onChangeText={setFilter} autoCorrect={false} />
            {symptoms.error ? <Alert onRetry={symptoms.reload}>{symptoms.error}</Alert> : !symptomList ? <Loading /> : (
              <Row wrap>
                {visible.slice(0, 60).map((s) => (
                  <Pressable key={s.code} onPress={() => toggle(s.code, s.name)} accessibilityRole="button"
                    style={({ pressed }) => ({ borderWidth: 1, borderColor: pressed ? C.brand600 : C.border, backgroundColor: C.white,
                      borderRadius: 999, paddingHorizontal: 12, paddingVertical: 7 })}>
                    <Text style={{ color: C.navy800 }}>+ {s.name}</Text>
                  </Pressable>
                ))}
              </Row>
            )}
          </View>

          {error && <Alert>{error}</Alert>}
          <Row style={{ justifyContent: "space-between" }}>
            <Btn kind="ghost" title={t("sc.back")} onPress={() => goto(1)} />
            <Btn title={t("sc.next")} icon="arrow-forward" onPress={() => {
              if (!present.length && !text.trim()) { setError(t("sc.needSymptom")); return; }
              setError(null);
              goto(3);
            }} />
          </Row>
        </Card>
      )}

      {step === 3 && (
        <Card style={{ gap: 16 }}>
          <Field label={`${t("sc.duration")} (${t("sc.days")})`} keyboardType="number-pad" value={days} onChangeText={(v) => setDays(digits(v, 3650))} />
          <View style={{ gap: 6 }}>
            <Label>{t("sc.severity")}</Label>
            <Segmented<Severity> value={severity} onChange={(v) => setSeverity(severity === v ? "" : v)}
              options={(["mild", "moderate", "severe"] as const).map((s) => ({ value: s, label: t(`sc.${s}`) }))} />
          </View>
          {settings?.ai_available && text.trim() && text !== parsedText && <Check checked={aiConsent} onChange={setAiConsent} label={t("sc.aiConsent")} small />}
          {error && <Alert>{error}</Alert>}
          <Row style={{ justifyContent: "space-between" }}>
            <Btn kind="ghost" title={t("sc.back")} onPress={() => goto(2)} />
            <Btn title={t("sc.check")} icon="pulse" busy={busy} onPress={() => assess()} />
          </Row>
        </Card>
      )}

      {step === "result" && result && (
        <ResultView r={result} busy={busy} error={error} onAnswer={(code, yes) => assess({ [code]: yes })} onRestart={restart} />
      )}
    </ScrollView>
  );
}

function Check({ checked, onChange, label, small }: { checked: boolean; onChange: (v: boolean) => void; label: string; small?: boolean }) {
  return (
    <Pressable onPress={() => onChange(!checked)} accessibilityRole="checkbox" accessibilityState={{ checked }}
      style={{ flexDirection: "row", gap: 10, alignItems: "flex-start", backgroundColor: small ? C.bg : "transparent", borderRadius: 12, padding: small ? 10 : 0 }}>
      <Icon name={checked ? "checkbox" : "square-outline"} size={24} color={C.brand600} />
      <Text style={{ flex: 1, color: C.text, lineHeight: 20, fontSize: small ? 13.5 : 15.5 }}>{label}</Text>
    </Pressable>
  );
}

const MATCH_TONE = { strong: "navy", moderate: "brand", weak: "plain" } as const;

function ResultView({ r, busy, error, onAnswer, onRestart }: {
  r: AssessResult; busy: boolean; error: string | null;
  onAnswer: (code: string, yes: boolean) => void; onRestart: () => void;
}) {
  const { t } = useI18n();
  const router = useRouter();
  const [openSigns, setOpenSigns] = useState<string | null>(null);
  const emergency = r.triage.level === "emergency";
  const style = LEVEL_STYLE[r.triage.level];
  const recognised = r.recognised_symptoms.filter((s) => s.present);

  return (
    <View style={{ gap: 14 }} accessibilityLiveRegion="polite">
      <View style={{ backgroundColor: style.bg, borderColor: style.border, borderWidth: 2, borderRadius: 16, padding: 18, gap: 8 }}>
        <Text style={{ color: style.fg, fontSize: 12.5, fontWeight: "700", letterSpacing: 0.6, opacity: 0.85 }}>{t("sc.result").toUpperCase()}</Text>
        <Text accessibilityRole="header" style={{ color: style.fg, fontSize: 22, fontWeight: "800", lineHeight: 28 }}>{r.triage.title}</Text>
        <Text style={{ color: style.fg, fontSize: 15.5, lineHeight: 22 }}>{r.triage.advice}</Text>
        {r.triage.reasons.length > 0 && <Bullets items={r.triage.reasons} color={style.fg} />}
        {emergency && (
          <Row>
            <Btn kind="white" icon="call" title="108" style={{ flex: 1 }} onPress={() => Linking.openURL("tel:108")} />
            <Btn kind="white" icon="call" title="112" style={{ flex: 1 }} onPress={() => Linking.openURL("tel:112")} />
          </Row>
        )}
      </View>

      {r.red_flags.length > 0 && (
        <View style={{ gap: 10 }}>
          <Row>
            <Icon name="warning" color={C.red700} />
            <Text accessibilityRole="header" style={{ color: C.red700, fontWeight: "800", fontSize: 19 }}>{t("sc.warnings")}</Text>
          </Row>
          {r.red_flags.map((f) => (
            <View key={f.id} style={{ backgroundColor: C.red50, borderColor: C.red100, borderWidth: 1, borderRadius: 14, padding: 14, gap: 8 }}>
              <Text style={{ color: C.red700, fontWeight: "700", fontSize: 16 }}>{f.title}</Text>
              <Text style={{ color: C.red700, lineHeight: 21 }}>{f.advice}</Text>
              {f.call.map((n) => (
                <Btn key={n} small kind="danger" icon="call" title={`${t("sc.call")} ${CALL_LABEL[n] ?? n}`} onPress={() => Linking.openURL(`tel:${n}`)} />
              ))}
            </View>
          ))}
        </View>
      )}

      {r.follow_up_questions.length > 0 && (
        <Card style={{ gap: 12 }}>
          <H2>{t("sc.questions")}</H2>
          {r.follow_up_questions.map((q, i) => (
            <View key={q.code} style={{ gap: 8, borderTopWidth: i ? 1 : 0, borderTopColor: C.line, paddingTop: i ? 12 : 0 }}>
              <P>{q.question}</P>
              <Row>
                <Btn small kind="outline" title={t("sc.yes")} disabled={busy} style={{ flex: 1 }} onPress={() => onAnswer(q.code, true)} />
                <Btn small kind="outline" title={t("sc.no")} disabled={busy} style={{ flex: 1 }} onPress={() => onAnswer(q.code, false)} />
              </Row>
            </View>
          ))}
          {busy && <Loading />}
          {error && <Alert>{error}</Alert>}
        </Card>
      )}

      <H2>{t("sc.possible")}</H2>
      {r.possible_conditions.length === 0 ? (
        <Card><P>{t("sc.noMatch")}</P></Card>
      ) : (
        <>
          <P small muted>{t("sc.possibleNote")}</P>
          {r.possible_conditions.map((c) => (
            <Card key={c.slug} style={{ gap: 10 }}>
              <Row wrap>
                <Text style={{ fontSize: 17, fontWeight: "700", color: C.navy900 }}>{c.name}</Text>
                <Chip tone={MATCH_TONE[c.match]} text={t(`sc.match.${c.match}` as MsgKey)} />
              </Row>
              {c.summary && <P small muted>{c.summary}</P>}
              {c.matched_symptoms.length > 0 && (
                <Text style={{ color: C.muted, fontSize: 14, lineHeight: 20 }}>
                  <Text style={{ fontWeight: "700", color: C.navy800 }}>{t("sc.matched")}: </Text>{c.matched_symptoms.join(", ")}
                </Text>
              )}
              {c.not_reported_key_symptoms.length > 0 && (
                <Text style={{ color: C.muted, fontSize: 14, lineHeight: 20 }}>
                  <Text style={{ fontWeight: "700", color: C.navy800 }}>{t("sc.notReported")}: </Text>{c.not_reported_key_symptoms.join(", ")}
                </Text>
              )}
              {c.emergency_signs.length > 0 && (
                <View style={{ backgroundColor: C.red50, borderRadius: 12, padding: 10, gap: 8 }}>
                  <Pressable onPress={() => setOpenSigns(openSigns === c.slug ? null : c.slug)} accessibilityRole="button"
                    accessibilityState={{ expanded: openSigns === c.slug }} style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
                    <Icon name={openSigns === c.slug ? "chevron-down" : "chevron-forward"} size={16} color={C.red700} />
                    <Text style={{ color: C.red700, fontWeight: "700" }}>{t("kb.emergency_signs")}</Text>
                  </Pressable>
                  {openSigns === c.slug && <Bullets items={c.emergency_signs} color={C.red700} />}
                </View>
              )}
              <Btn small kind="outline" icon="book-outline" title={t("sc.readMore")} onPress={() => router.push(`/condition/${c.slug}`)} />
              {c.specialty && (
                <Btn small kind="outline" icon="people-outline" title={`${t("sc.findDoctor")}: ${c.specialty.name}`}
                  onPress={() => router.navigate({ pathname: "/doctors", params: { specialty: c.specialty!.slug } })} />
              )}
            </Card>
          ))}
        </>
      )}

      {recognised.length > 0 && (
        <P small muted>
          <Text style={{ fontWeight: "700" }}>{t("sc.recognised")}:</Text> {recognised.map((s) => s.name).join(", ")}
          {r.method !== "selected" ? ` · ${t(r.method === "ai" ? "sc.method.ai" : "sc.method.words")}` : ""}
        </P>
      )}
      <View style={{ backgroundColor: C.line, borderRadius: 12, padding: 12 }}>
        <P small muted>{r.disclaimer}</P>
      </View>
      <Row style={{ justifyContent: "space-between" }}>
        <Btn kind="outline" icon="refresh" title={t("sc.startOver")} onPress={onRestart} />
        <Text style={{ color: C.faint, fontSize: 11 }}>{r.engine_version}</Text>
      </Row>
    </View>
  );
}
