"use client";

import { AlertTriangle, BadgeCheck, ExternalLink, Phone } from "lucide-react";
import { fmtDate } from "@/lib/format";
import { type MsgKey, useI18n } from "@/lib/i18n";
import type { KbReference, Lang } from "@/lib/types";

/** Body-system names are stored in English; these are the Hindi labels shown in the library. */
const BODY_SYSTEM_HI: Record<string, string> = {
  Blood: "रक्त",
  "Bones & muscles": "हड्डियाँ और मांसपेशियाँ",
  "Brain & nerves": "मस्तिष्क और नसें",
  Digestive: "पाचन तंत्र",
  Eyes: "आँखें",
  "Heart & blood vessels": "हृदय और रक्त वाहिकाएँ",
  "Hormones & metabolism": "हार्मोन और चयापचय",
  Infections: "संक्रमण",
  "Injuries & bites": "चोट और काटना",
  "Kidney & urinary": "गुर्दे और मूत्र",
  "Mental health": "मानसिक स्वास्थ्य",
  Respiratory: "श्वसन तंत्र",
  Skin: "त्वचा",
  "Women's health": "महिला स्वास्थ्य",
};

export function bodySystemName(name: string, lang: Lang): string {
  return lang === "hi" ? (BODY_SYSTEM_HI[name] ?? name) : name;
}

/** A titled bullet list for one knowledge-base field ("kb.<field>" label). */
export function KbSection({ field, items, tone = "plain" }: { field: string; items: string[]; tone?: "plain" | "danger" | "note" }) {
  const { t } = useI18n();
  if (!items.length) return null;
  const title = t(`kb.${field}` as MsgKey);
  if (tone === "danger") {
    return (
      <section className="rounded-[var(--radius-card)] border border-red-200 bg-red-50 p-6">
        <h2 className="flex items-center gap-2 text-lg font-bold text-red-800">
          <AlertTriangle className="size-5" aria-hidden /> {title}
        </h2>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-red-900">
          {items.map((p, i) => <li key={i}>{p}</li>)}
        </ul>
        <a href="tel:112" className="btn mt-4 bg-red-700 text-white hover:bg-red-800">
          <Phone className="size-4" aria-hidden /> {t("emergency.call")}
        </a>
      </section>
    );
  }
  return (
    <section className={tone === "note" ? "rounded-[var(--radius-card)] border border-amber-200 bg-amber-50 p-6" : ""}>
      <h2 className="mb-3 text-xl font-bold">{title}</h2>
      <ul className="list-disc space-y-2 pl-5 text-slate-700 marker:text-brand-600">
        {items.map((p, i) => <li key={i}>{p}</li>)}
      </ul>
    </section>
  );
}

export function ReviewLine({ reviewer, reviewedAt, nextDue }: { reviewer: string | null; reviewedAt: string | null; nextDue: string | null }) {
  const { t, lang } = useI18n();
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-2 text-sm">
      <span className="chip bg-emerald-50 py-1 text-emerald-700"><BadgeCheck className="size-4" aria-hidden />{t("health.reviewed")}</span>
      {reviewer && <span className="text-slate-600">{t("health.reviewedBy")}: {reviewer}</span>}
      {reviewedAt && <span className="text-slate-600">· {t("health.lastReviewed")}: {fmtDate(reviewedAt, lang)}</span>}
      {nextDue && <span className="text-slate-500">· {t("cond.nextReview")}: {fmtDate(`${nextDue}T12:00:00+05:30`, lang)}</span>}
    </div>
  );
}

export function References({ refs }: { refs: KbReference[] }) {
  const { t } = useI18n();
  return (
    <section className="mt-10 border-t border-slate-200 pt-6">
      <h2 className="mb-3 font-semibold">{t("health.sources")}</h2>
      <ol className="list-decimal space-y-1.5 pl-5 text-sm">
        {refs.map((s) => (
          <li key={s.url}>
            <a href={s.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-brand-700 hover:underline">
              {s.title}{s.publisher ? ` – ${s.publisher}` : ""} <ExternalLink className="size-3" aria-hidden />
            </a>
          </li>
        ))}
      </ol>
      <p className="mt-6 rounded-xl bg-slate-100 p-4 text-sm text-slate-600">{t("health.disclaimer")}</p>
    </section>
  );
}

const SEVERITY_STYLE: Record<string, string> = {
  contraindicated: "bg-red-700 text-white",
  major: "bg-red-50 text-red-800 ring-1 ring-red-200",
  moderate: "bg-amber-50 text-amber-800 ring-1 ring-amber-200",
  minor: "bg-slate-100 text-slate-700",
};

export function SeverityBadge({ severity }: { severity: string }) {
  const { t } = useI18n();
  return <span className={`chip ${SEVERITY_STYLE[severity] ?? "bg-slate-100 text-slate-700"}`}>{t(`sev.${severity}` as MsgKey)}</span>;
}
