"use client";

import { AlertTriangle, ArrowLeft, BadgeCheck, ExternalLink, Phone } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { Alert, Spinner } from "@/components/ui";
import { fmtDate } from "@/lib/format";
import { type MsgKey, useI18n } from "@/lib/i18n";
import type { ArticleDetail, Lang } from "@/lib/types";
import { useApi } from "@/lib/useApi";

const ORDER = ["symptoms", "causes", "risk_factors", "diagnosis", "treatment", "prevention"] as const;

export function ArticleView() {
  const { slug } = useParams<{ slug: string }>();
  const { t, lang, setLang } = useI18n();
  const { data: a, error, reload } = useApi<ArticleDetail>(`/articles/${slug}`, { lang });

  if (error) return <div className="container-page py-10"><Alert onRetry={reload}>{error}</Alert></div>;
  if (!a) return <Spinner />;

  const otherLang = a.available_languages.find((l) => l !== a.language) as Lang | undefined;

  return (
    <article className="container-page max-w-3xl py-8" lang={a.language}>
      <Link href="/health" className="mb-6 inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-brand-700">
        <ArrowLeft className="size-4" aria-hidden /> {t("health.title")}
      </Link>

      <header className="space-y-4">
        <h1 className="text-3xl font-bold leading-tight tracking-tight sm:text-4xl">{a.title}</h1>
        <p className="text-lg text-slate-600">{a.summary}</p>
        <div className="flex flex-wrap items-center gap-3 text-sm">
          <span className="chip bg-emerald-50 py-1 text-emerald-700"><BadgeCheck className="size-4" aria-hidden />{t("health.reviewed")}</span>
          {a.reviewer_name && <span className="text-slate-600">{t("health.reviewedBy")}: {a.reviewer_name}</span>}
          {a.reviewed_at && <span className="text-slate-600">· {t("health.lastReviewed")}: {fmtDate(a.reviewed_at, lang)}</span>}
          {otherLang && (
            <button onClick={() => setLang(otherLang)} className="ml-auto font-semibold text-brand-700 hover:underline">
              {t("health.readIn")} {otherLang === "hi" ? "हिंदी" : "English"}
            </button>
          )}
        </div>
      </header>

      {a.content.warning_signs?.length > 0 && (
        <section className="mt-8 rounded-[var(--radius-card)] border border-red-200 bg-red-50 p-6">
          <h2 className="flex items-center gap-2 text-lg font-bold text-red-800">
            <AlertTriangle className="size-5" aria-hidden /> {t("section.warning_signs")}
          </h2>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-red-900">
            {a.content.warning_signs.map((p, i) => <li key={i}>{p}</li>)}
          </ul>
          <a href="tel:112" className="btn mt-4 bg-red-700 text-white hover:bg-red-800"><Phone className="size-4" aria-hidden /> {t("emergency.call")}</a>
        </section>
      )}

      <div className="mt-8 space-y-8">
        {ORDER.filter((k) => a.content[k]?.length).map((k) => (
          <section key={k}>
            <h2 className="mb-3 text-xl font-bold">{t(`section.${k}` as MsgKey)}</h2>
            <ul className="list-disc space-y-2 pl-5 text-slate-700 marker:text-brand-600">
              {a.content[k].map((p, i) => <li key={i}>{p}</li>)}
            </ul>
          </section>
        ))}
      </div>

      <section className="mt-10 border-t border-slate-200 pt-6">
        <h2 className="mb-3 font-semibold">{t("health.sources")}</h2>
        <ol className="list-decimal space-y-1.5 pl-5 text-sm">
          {a.sources.map((s) => (
            <li key={s.url}>
              <a href={s.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-brand-700 hover:underline">
                {s.title}{s.publisher ? ` – ${s.publisher}` : ""} <ExternalLink className="size-3" aria-hidden />
              </a>
            </li>
          ))}
        </ol>
        <p className="mt-6 rounded-xl bg-slate-100 p-4 text-sm text-slate-600">{t("health.disclaimer")}</p>
      </section>
    </article>
  );
}
