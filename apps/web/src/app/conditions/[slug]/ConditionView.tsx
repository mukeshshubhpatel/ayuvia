"use client";

import { ArrowLeft, Info, Stethoscope, UserRound } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { KbSection, References, ReviewLine, bodySystemName } from "@/components/kb";
import { Alert, Spinner } from "@/components/ui";
import { useI18n } from "@/lib/i18n";
import type { ConditionDetail } from "@/lib/types";
import { useApi } from "@/lib/useApi";

const MAIN = ["symptoms", "causes", "risk_factors", "diagnosis", "treatment", "prevention"] as const;

export function ConditionView() {
  const { slug } = useParams<{ slug: string }>();
  const { t, lang } = useI18n();
  const { data: c, error, reload } = useApi<ConditionDetail>(`/conditions/${slug}`, { lang });

  if (error) return <div className="container-page py-10"><Alert onRetry={reload}>{error}</Alert></div>;
  if (!c) return <Spinner />;

  const s = c.sections;
  const specialtyName = c.specialty ? (lang === "hi" && c.specialty.name_hi ? c.specialty.name_hi : c.specialty.name) : null;

  return (
    <article className="container-page max-w-3xl py-8">
      <Link href="/conditions" className="mb-6 inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-brand-700">
        <ArrowLeft className="size-4" aria-hidden /> {t("cond.title")}
      </Link>

      <header className="space-y-4" lang={c.language}>
        <p className="text-xs font-semibold uppercase tracking-wide text-brand-700">
          {bodySystemName(c.body_system, lang)}
          {c.icd10_code && <span className="ml-3 font-mono normal-case text-slate-500">ICD-10 {c.icd10_code}</span>}
          {c.icd11_code && <span className="ml-3 font-mono normal-case text-slate-500">ICD-11 {c.icd11_code}</span>}
        </p>
        <h1 className="text-3xl font-bold leading-tight tracking-tight sm:text-4xl">{c.name}</h1>
        {c.alternative_names.length > 0 && <p className="text-slate-600">{t("cond.alsoCalled")}: {c.alternative_names.join(", ")}</p>}
        {c.summary && <p className="text-lg text-slate-700">{c.summary}</p>}
        <div className="flex flex-wrap gap-2">
          {c.india_priority && <span className="chip bg-orange-50 text-orange-800">{t("cond.indiaPriority")}</span>}
          {c.contagious && <span className="chip bg-slate-100 text-slate-700">{t("cond.contagious")}</span>}
        </div>
        <ReviewLine reviewer={c.reviewer_name} reviewedAt={c.reviewed_at} nextDue={c.next_review_due} />
      </header>

      {c.fallback_fields.length > 0 && (
        <p className="mt-6 flex items-start gap-2 rounded-xl bg-slate-100 p-3 text-sm text-slate-600">
          <Info className="mt-0.5 size-4 shrink-0" aria-hidden /> {t("cond.fallback")}
        </p>
      )}

      <div className="mt-8 space-y-8">
        <KbSection field="emergency_signs" items={s.emergency_signs ?? []} tone="danger" />

        {c.symptom_list.length > 0 && (
          <section>
            <h2 className="mb-3 text-xl font-bold">{t("cond.symptomList")}</h2>
            <ul className="flex flex-wrap gap-2">
              {c.symptom_list.map((x) => (
                <li key={x.code} className={`chip ${x.key ? "bg-brand-600 text-white" : "bg-brand-50 text-brand-800"}`}
                  title={x.key ? t("cond.keySymptom") : undefined}>
                  {x.name}{x.key && <span className="sr-only"> ({t("cond.keySymptom")})</span>}
                </li>
              ))}
            </ul>
          </section>
        )}

        {MAIN.map((f) => <KbSection key={f} field={f} items={s[f] ?? []} />)}
        <KbSection field="when_to_see_doctor" items={s.when_to_see_doctor ?? []} />
        <KbSection field="india_notes" items={s.india_notes ?? []} tone="note" />

        <div className="flex flex-wrap gap-3">
          {c.specialty && (
            <Link href={`/doctors?specialty=${c.specialty.slug}`} className="btn-primary">
              <UserRound className="size-4" aria-hidden /> {t("sc.findDoctor")}: {specialtyName}
            </Link>
          )}
          <Link href="/symptom-checker" className="btn-outline">
            <Stethoscope className="size-4" aria-hidden /> {t("cond.checkSymptoms")}
          </Link>
        </div>
      </div>

      <References refs={c.references} />
    </article>
  );
}
