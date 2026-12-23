"use client";

import { AlertTriangle, ArrowRight, BookOpen, Check, Phone, RotateCcw, Search, Sparkles, UserRound, X } from "lucide-react";
import Link from "next/link";
import { useDeferredValue, useState } from "react";
import { Alert, PageHeader, Spinner } from "@/components/ui";
import { api } from "@/lib/api";
import { type MsgKey, useI18n } from "@/lib/i18n";
import type { AssessResult, Recognised, SymptomItem, TriageLevel } from "@/lib/types";
import { useApi } from "@/lib/useApi";

type Step = 1 | 2 | 3 | "result";
type Sex = "female" | "male" | "other" | "";
type Severity = "mild" | "moderate" | "severe" | "";

interface ParseResult {
  recognised: Recognised[];
  duration_days: number | null;
  method: "words" | "ai";
}

const LEVEL_STYLE: Record<TriageLevel, string> = {
  emergency: "border-red-700 bg-red-700 text-white",
  urgent: "border-orange-300 bg-orange-50 text-orange-900",
  soon: "border-amber-300 bg-amber-50 text-amber-900",
  routine: "border-brand-200 bg-brand-50 text-brand-900",
  self_care: "border-emerald-200 bg-emerald-50 text-emerald-900",
};

const MATCH_STYLE = {
  strong: "bg-brand-600 text-white",
  moderate: "bg-brand-50 text-brand-800",
  weak: "bg-slate-100 text-slate-600",
};

const CALL_LABEL: Record<string, string> = { "112": "112", "108": "108 Ambulance", "102": "102", "14416": "Tele-MANAS 14416" };

export function SymptomChecker() {
  const { t, lang } = useI18n();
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
  const deferredFilter = useDeferredValue(filter.trim().toLowerCase());

  const [days, setDays] = useState("");
  const [severity, setSeverity] = useState<Severity>("");
  const [aiConsent, setAiConsent] = useState(false);

  const [result, setResult] = useState<AssessResult | null>(null);
  const [parseNote, setParseNote] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const settings = useApi<{ ai_available: boolean }>("/symptom-checker/settings").data;
  const symptomList = useApi<SymptomItem[]>("/symptom-checker/symptoms", { lang }).data;
  const aiOn = !!settings?.ai_available && aiConsent;

  const age = months ? Number(months) / 12 : years ? Number(years) : null;
  const canBePregnant = sex === "female" && (age === null || (age >= 10 && age <= 60));
  const nameOf = (code: string) => symptomList?.find((s) => s.code === code)?.name ?? names[code] ?? code.replace(/_/g, " ");
  const present = Object.entries(answers).filter(([, v]) => v).map(([c]) => c);
  const absent = Object.entries(answers).filter(([, v]) => !v).map(([c]) => c);

  const visible = (symptomList ?? []).filter((s) => !(s.code in answers) &&
    (deferredFilter ? s.name.toLowerCase().includes(deferredFilter) : s.common));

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
      setStep(2);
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
      setStep("result");
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  function restart() {
    setStep(1);
    setYears(""); setMonths(""); setSex(""); setPregnant(false);
    setText(""); setParsedText(null); setAnswers({}); setFilter("");
    setDays(""); setSeverity(""); setAiConsent(false);
    setResult(null); setParseNote(null); setError(null);
  }

  const steps: [1 | 2 | 3, MsgKey][] = [[1, "sc.step1"], [2, "sc.step2"], [3, "sc.step3"]];

  return (
    <>
      <PageHeader title={t("sc.title")} subtitle={t("sc.subtitle")} />
      <div className="container-page max-w-3xl space-y-6 py-8">
        <div className="flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-900" role="note">
          <AlertTriangle className="mt-0.5 size-5 shrink-0 text-red-700" aria-hidden />
          <p className="flex-1">{t("sc.emergencyFirst")}</p>
          <a href="tel:112" className="btn shrink-0 bg-red-700 py-1.5 text-sm text-white hover:bg-red-800"><Phone className="size-4" aria-hidden /> 112</a>
        </div>

        {step !== "result" && (
          <ol className="flex gap-2" aria-label="Steps">
            {steps.map(([n, key]) => (
              <li key={n} aria-current={step === n ? "step" : undefined}
                className={`flex min-w-0 items-center gap-2 rounded-xl border px-3 py-2 text-sm font-medium ${step === n ? "flex-[2_1_0%]" : "flex-1"} ${
                  step === n ? "border-brand-600 bg-brand-50 text-brand-800" : (step as number) > n ? "border-slate-200 text-slate-500" : "border-slate-200 text-slate-400"
                }`}>
                <span className={`grid size-6 shrink-0 place-items-center rounded-full text-xs ${step === n ? "bg-brand-600 text-white" : "bg-slate-100"}`}>
                  {(step as number) > n ? <Check className="size-3.5" aria-hidden /> : n}
                </span>
                <span className={`truncate ${step === n ? "" : "hidden sm:inline"}`}>{t(key)}</span>
              </li>
            ))}
          </ol>
        )}

        {step === 1 && (
          <form className="card space-y-6 p-6" onSubmit={(e) => { e.preventDefault(); setStep(2); }}>
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="block">
                <span className="label">{t("sc.age")} ({t("sc.ageYears")})</span>
                <input className="input" type="number" inputMode="numeric" min={1} max={120} value={years}
                  onChange={(e) => { setYears(e.target.value); if (e.target.value) setMonths(""); }} />
                <span className="mt-1 block text-xs text-slate-500">{t("sc.ageHint")}</span>
              </label>
              <label className="block">
                <span className="label">{t("sc.ageMonths")}</span>
                <input className="input" type="number" inputMode="numeric" min={0} max={11} value={months}
                  onChange={(e) => { setMonths(e.target.value); if (e.target.value) setYears(""); }} />
              </label>
            </div>
            <fieldset>
              <legend className="label">{t("sc.sex")}</legend>
              <div className="flex flex-wrap gap-2">
                {(["female", "male", "other"] as const).map((s) => (
                  <button type="button" key={s} onClick={() => setSex(sex === s ? "" : s)} aria-pressed={sex === s}
                    className={`rounded-full border px-4 py-1.5 text-sm font-medium ${sex === s ? "border-brand-600 bg-brand-600 text-white" : "border-slate-300 bg-white hover:border-brand-600"}`}>
                    {t(`sc.${s}` as MsgKey)}
                  </button>
                ))}
              </div>
            </fieldset>
            {canBePregnant && (
              <label className="flex items-center gap-3 text-sm">
                <input type="checkbox" className="size-4 accent-brand-600" checked={pregnant} onChange={(e) => setPregnant(e.target.checked)} />
                {t("sc.pregnant")}
              </label>
            )}
            <div className="flex justify-end">
              <button type="submit" className="btn-primary">{t("sc.next")} <ArrowRight className="size-4" aria-hidden /></button>
            </div>
          </form>
        )}

        {step === 2 && (
          <div className="card space-y-6 p-6">
            <div>
              <label htmlFor="sc-text" className="label">{t("sc.describe")}</label>
              <textarea id="sc-text" className="input min-h-28" maxLength={1000} value={text}
                placeholder={t("sc.describeHint")} onChange={(e) => setText(e.target.value)} />
              <div className="mt-2 flex flex-wrap items-center gap-3">
                <button className="btn-outline py-1.5 text-sm" disabled={busy || text.trim().length < 2} onClick={readText}>
                  {aiOn ? <Sparkles className="size-4" aria-hidden /> : <Search className="size-4" aria-hidden />} {t("sc.readText")}
                </button>
                {busy && <span className="text-sm text-slate-500">{t("common.loading")}</span>}
              </div>
              {settings?.ai_available && <AiConsent checked={aiConsent} onChange={setAiConsent} />}
              {parseNote && <p className="mt-3 text-sm text-slate-600" aria-live="polite">{parseNote}</p>}
            </div>

            {(present.length > 0 || absent.length > 0) && (
              <div>
                <p className="label">{t("sc.selected")}</p>
                <ul className="flex flex-wrap gap-2">
                  {present.map((c) => (
                    <li key={c}>
                      <button onClick={() => toggle(c)} className="chip gap-1.5 bg-brand-600 py-1.5 text-white hover:bg-brand-700">
                        {nameOf(c)} <X className="size-3.5" aria-hidden /><span className="sr-only">{t("ix.remove")}</span>
                      </button>
                    </li>
                  ))}
                  {absent.map((c) => (
                    <li key={c}>
                      <button onClick={() => toggle(c)} className="chip gap-1.5 bg-slate-100 py-1.5 text-slate-600 line-through decoration-slate-400 hover:bg-slate-200"
                        title={t("sc.notPresent")}>
                        {nameOf(c)} <X className="size-3.5" aria-hidden /><span className="sr-only">{t("sc.notPresent")}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            <div>
              <p className="label">{t("sc.pick")}</p>
              <label className="relative mb-3 block">
                <span className="sr-only">{t("sc.searchSymptoms")}</span>
                <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-slate-400" aria-hidden />
                <input className="input py-2 pl-9 text-sm" type="search" placeholder={t("sc.searchSymptoms")} value={filter} onChange={(e) => setFilter(e.target.value)} />
              </label>
              {!symptomList ? <Spinner /> : (
                <ul className="flex max-h-64 flex-wrap gap-2 overflow-y-auto">
                  {visible.map((s) => (
                    <li key={s.code}>
                      <button onClick={() => toggle(s.code, s.name)} className="chip border border-slate-300 bg-white py-1.5 text-slate-700 hover:border-brand-600 hover:text-brand-700">
                        + {s.name}
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            {error && <Alert>{error}</Alert>}
            <div className="flex justify-between">
              <button className="btn-ghost" onClick={() => setStep(1)}>{t("sc.back")}</button>
              <button className="btn-primary" onClick={() => {
                if (!present.length && !text.trim()) { setError(t("sc.needSymptom")); return; }
                setError(null); setStep(3);
              }}>
                {t("sc.next")} <ArrowRight className="size-4" aria-hidden />
              </button>
            </div>
          </div>
        )}

        {step === 3 && (
          <div className="card space-y-6 p-6">
            <label className="block sm:w-64">
              <span className="label">{t("sc.duration")}</span>
              <span className="flex items-center gap-2">
                <input className="input" type="number" inputMode="numeric" min={0} max={3650} value={days} onChange={(e) => setDays(e.target.value)} />
                <span className="text-sm text-slate-600">{t("sc.days")}</span>
              </span>
            </label>
            <fieldset>
              <legend className="label">{t("sc.severity")}</legend>
              <div className="flex flex-wrap gap-2">
                {(["mild", "moderate", "severe"] as const).map((s) => (
                  <button type="button" key={s} onClick={() => setSeverity(severity === s ? "" : s)} aria-pressed={severity === s}
                    className={`rounded-full border px-4 py-1.5 text-sm font-medium ${severity === s ? "border-brand-600 bg-brand-600 text-white" : "border-slate-300 bg-white hover:border-brand-600"}`}>
                    {t(`sc.${s}` as MsgKey)}
                  </button>
                ))}
              </div>
            </fieldset>
            {settings?.ai_available && text.trim() && text !== parsedText && <AiConsent checked={aiConsent} onChange={setAiConsent} />}
            {error && <Alert>{error}</Alert>}
            <div className="flex justify-between">
              <button className="btn-ghost" onClick={() => setStep(2)}>{t("sc.back")}</button>
              <button className="btn-primary" disabled={busy} onClick={() => assess()}>{t("sc.check")}</button>
            </div>
            {busy && <Spinner />}
          </div>
        )}

        {step === "result" && result && (
          <ResultView r={result} busy={busy} error={error} onAnswer={(code, yes) => assess({ [code]: yes })} onRestart={restart} />
        )}
      </div>
    </>
  );
}

function AiConsent({ checked, onChange }: { checked: boolean; onChange: (v: boolean) => void }) {
  const { t } = useI18n();
  return (
    <label className="mt-3 flex items-start gap-3 rounded-xl bg-slate-50 p-3 text-sm text-slate-700">
      <input type="checkbox" className="mt-0.5 size-4 shrink-0 accent-brand-600" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      <span>{t("sc.aiConsent")}</span>
    </label>
  );
}

function ResultView({ r, busy, error, onAnswer, onRestart }: {
  r: AssessResult; busy: boolean; error: string | null;
  onAnswer: (code: string, yes: boolean) => void; onRestart: () => void;
}) {
  const { t } = useI18n();
  const emergency = r.triage.level === "emergency";
  const present = r.recognised_symptoms.filter((s) => s.present);

  return (
    <div className="space-y-6" aria-live="polite">
      <section className={`rounded-[var(--radius-card)] border-2 p-6 ${LEVEL_STYLE[r.triage.level]}`}>
        <p className="text-sm font-semibold uppercase tracking-wide opacity-80">{t("sc.result")}</p>
        <h2 className="mt-1 text-2xl font-bold">{r.triage.title}</h2>
        <p className="mt-2">{r.triage.advice}</p>
        {r.triage.reasons.length > 0 && (
          <ul className="mt-3 list-disc space-y-1 pl-5 text-sm">{r.triage.reasons.map((x) => <li key={x}>{x}</li>)}</ul>
        )}
        {emergency && (
          <div className="mt-4 flex flex-wrap gap-2">
            <a href="tel:108" className="btn bg-white text-red-800 hover:bg-red-50"><Phone className="size-4" aria-hidden /> 108</a>
            <a href="tel:112" className="btn bg-white text-red-800 hover:bg-red-50"><Phone className="size-4" aria-hidden /> 112</a>
          </div>
        )}
      </section>

      {r.red_flags.length > 0 && (
        <section className="space-y-3">
          <h2 className="flex items-center gap-2 text-xl font-bold text-red-800"><AlertTriangle className="size-5" aria-hidden /> {t("sc.warnings")}</h2>
          {r.red_flags.map((f) => (
            <div key={f.id} className="rounded-xl border border-red-200 bg-red-50 p-4 text-red-900">
              <h3 className="font-semibold">{f.title}</h3>
              <p className="mt-1 text-sm">{f.advice}</p>
              {f.call.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-2">
                  {f.call.map((n) => (
                    <a key={n} href={`tel:${n}`} className="btn bg-red-700 py-1.5 text-sm text-white hover:bg-red-800">
                      <Phone className="size-4" aria-hidden /> {t("sc.call")} {CALL_LABEL[n] ?? n}
                    </a>
                  ))}
                </div>
              )}
            </div>
          ))}
        </section>
      )}

      {r.follow_up_questions.length > 0 && (
        <section className="card space-y-3 p-6">
          <h2 className="text-lg font-bold">{t("sc.questions")}</h2>
          {r.follow_up_questions.map((q) => (
            <div key={q.code} className="flex flex-col gap-2 border-t border-slate-100 pt-3 first:border-0 first:pt-0 sm:flex-row sm:items-center sm:justify-between">
              <p className="text-slate-800">{q.question}</p>
              <div className="flex shrink-0 gap-2">
                <button className="btn-outline py-1.5 text-sm" disabled={busy} onClick={() => onAnswer(q.code, true)}>{t("sc.yes")}</button>
                <button className="btn-outline py-1.5 text-sm" disabled={busy} onClick={() => onAnswer(q.code, false)}>{t("sc.no")}</button>
              </div>
            </div>
          ))}
          {busy && <Spinner />}
          {error && <Alert>{error}</Alert>}
        </section>
      )}

      <section className="space-y-3">
        <h2 className="text-xl font-bold">{t("sc.possible")}</h2>
        {r.possible_conditions.length === 0 ? (
          <p className="card p-5 text-slate-700">{t("sc.noMatch")}</p>
        ) : (
          <>
            <p className="text-sm text-slate-600">{t("sc.possibleNote")}</p>
            <ul className="space-y-3">
              {r.possible_conditions.map((c) => (
                <li key={c.slug} className="card space-y-3 p-5">
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-lg font-semibold">{c.name}</h3>
                    <span className={`chip ${MATCH_STYLE[c.match]}`}>{t(`sc.match.${c.match}` as MsgKey)}</span>
                  </div>
                  {c.summary && <p className="text-sm text-slate-600">{c.summary}</p>}
                  <dl className="grid gap-2 text-sm sm:grid-cols-2">
                    {c.matched_symptoms.length > 0 && (
                      <div><dt className="font-semibold text-slate-700">{t("sc.matched")}</dt><dd className="text-slate-600">{c.matched_symptoms.join(", ")}</dd></div>
                    )}
                    {c.not_reported_key_symptoms.length > 0 && (
                      <div><dt className="font-semibold text-slate-700">{t("sc.notReported")}</dt><dd className="text-slate-600">{c.not_reported_key_symptoms.join(", ")}</dd></div>
                    )}
                  </dl>
                  {c.emergency_signs.length > 0 && (
                    <details className="rounded-xl bg-red-50 p-3 text-sm text-red-900">
                      <summary className="cursor-pointer font-semibold">{t("kb.emergency_signs")}</summary>
                      <ul className="mt-2 list-disc space-y-1 pl-5">{c.emergency_signs.map((s, i) => <li key={i}>{s}</li>)}</ul>
                    </details>
                  )}
                  <div className="flex flex-wrap gap-2">
                    <Link href={`/conditions/${c.slug}`} className="btn-outline py-1.5 text-sm"><BookOpen className="size-4" aria-hidden /> {t("sc.readMore")}</Link>
                    {c.specialty && (
                      <Link href={`/doctors?specialty=${c.specialty.slug}`} className="btn-outline py-1.5 text-sm">
                        <UserRound className="size-4" aria-hidden /> {t("sc.findDoctor")}: {c.specialty.name}
                      </Link>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          </>
        )}
      </section>

      {present.length > 0 && (
        <p className="text-sm text-slate-600">
          <span className="font-semibold">{t("sc.recognised")}:</span> {present.map((s) => s.name).join(", ")}
          {r.method !== "selected" && <span className="text-slate-400"> · {t(r.method === "ai" ? "sc.method.ai" : "sc.method.words")}</span>}
        </p>
      )}

      <p className="rounded-xl bg-slate-100 p-4 text-sm text-slate-600">{r.disclaimer}</p>
      <div className="flex items-center justify-between gap-3">
        <button className="btn-outline" onClick={onRestart}><RotateCcw className="size-4" aria-hidden /> {t("sc.startOver")}</button>
        <span className="text-xs text-slate-400">{r.engine_version}</span>
      </div>
    </div>
  );
}
