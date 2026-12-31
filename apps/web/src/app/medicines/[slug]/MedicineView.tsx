"use client";

import { ArrowLeft, ExternalLink, Info, Shuffle } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { KbSection, References, ReviewLine, SeverityBadge } from "@/components/kb";
import { Alert, Spinner } from "@/components/ui";
import { type MsgKey, useI18n } from "@/lib/i18n";
import { CODE_SYSTEM_NAMES, type DrugDetail } from "@/lib/types";
import { useApi } from "@/lib/useApi";

const ORDER = ["uses", "how_to_take", "common_side_effects", "contraindications", "precautions",
  "pregnancy_breastfeeding", "alcohol", "missed_dose"] as const;

const BRAND_STYLE: Record<string, string> = {
  verified: "bg-emerald-50 text-emerald-700",
  unverified: "bg-amber-50 text-amber-800",
  withdrawn: "bg-red-50 text-red-700",
};

export function MedicineView() {
  const { slug } = useParams<{ slug: string }>();
  const { t, lang } = useI18n();
  const { data: d, error, reload } = useApi<DrugDetail>(`/medicines/${slug}`, { lang });

  if (error) return <div className="container-page py-10"><Alert onRetry={reload}>{error}</Alert></div>;
  if (!d) return <Spinner />;
  const s = d.sections;

  return (
    <article className="container-page max-w-3xl py-8">
      <Link href="/medicines" className="mb-6 inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-brand-700">
        <ArrowLeft className="size-4" aria-hidden /> {t("med.title")}
      </Link>

      <header className="space-y-4" lang={d.language}>
        <p className="text-xs font-semibold uppercase tracking-wide text-brand-700">
          {d.drug_class}
          {d.atc_code && <span className="ml-3 font-mono normal-case text-slate-500">ATC {d.atc_code}</span>}
        </p>
        <h1 className="text-3xl font-bold leading-tight tracking-tight sm:text-4xl">
          {d.generic_name}
          {d.name_hi && <span className="ml-3 text-2xl font-semibold text-slate-500">{d.name_hi}</span>}
        </h1>
        {d.summary && <p className="text-lg text-slate-700">{d.summary}</p>}
        <div className="flex flex-wrap gap-2">
          <span className={`chip ${d.rx_required ? "bg-amber-50 text-amber-800" : "bg-emerald-50 text-emerald-700"}`}>
            {d.rx_required ? t("med.rx") : t("med.otc")}
          </span>
          {d.nlem_listed && <span className="chip bg-brand-50 text-brand-700">{t("med.nlem")}</span>}
          {d.forms.length > 0 && <span className="chip bg-slate-100 text-slate-700">{t("med.forms")}: {d.forms.join(", ")}</span>}
        </div>
        <ReviewLine reviewer={d.reviewer_name} reviewedAt={d.reviewed_at} nextDue={d.next_review_due} />
      </header>

      {d.fallback_fields.length > 0 && (
        <p className="mt-6 flex items-start gap-2 rounded-xl bg-slate-100 p-3 text-sm text-slate-600">
          <Info className="mt-0.5 size-4 shrink-0" aria-hidden /> {t("cond.fallback")}
        </p>
      )}
      <p className="mt-6 rounded-xl border border-brand-100 bg-brand-50 p-3 text-sm text-brand-900">{t("med.doseNote")}</p>

      <div className="mt-8 space-y-8">
        <KbSection field="serious_side_effects" items={s.serious_side_effects ?? []} tone="danger" />
        {ORDER.map((f) => <KbSection key={f} field={f} items={s[f] ?? []} />)}

        {d.interactions.length > 0 && (
          <section>
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-xl font-bold">{t("med.interactions")}</h2>
              <Link href={`/medicines/interactions?add=${d.slug}`} className="btn-outline py-1.5 text-sm">
                <Shuffle className="size-4" aria-hidden /> {t("med.checkInteractions")}
              </Link>
            </div>
            <ul className="divide-y divide-slate-200 rounded-[var(--radius-card)] border border-slate-200 bg-white">
              {d.interactions.map((x) => (
                <li key={x.with_slug} className="flex flex-col gap-1 p-4 sm:flex-row sm:items-start sm:gap-4">
                  <div className="flex shrink-0 items-center gap-2 sm:w-56">
                    <SeverityBadge severity={x.severity} />
                    <Link href={`/medicines/${x.with_slug}`} className="font-semibold text-brand-700 hover:underline">{x.with_name}</Link>
                  </div>
                  <p className="text-sm text-slate-700">{x.effect}</p>
                </li>
              ))}
            </ul>
          </section>
        )}

        {d.brands.length > 0 && (
          <section>
            <h2 className="mb-1 text-xl font-bold">{t("med.brands")}</h2>
            <p className="mb-3 text-sm text-slate-600">{t("med.brandNote")}</p>
            <div className="overflow-x-auto rounded-[var(--radius-card)] border border-slate-200 bg-white">
              <table className="w-full text-left text-sm">
                <tbody className="divide-y divide-slate-200">
                  {d.brands.map((b) => (
                    <tr key={b.id}>
                      <td className="p-3 font-semibold">{b.brand_name}</td>
                      <td className="p-3 text-slate-600">{b.strength} · {b.dosage_form}</td>
                      <td className="p-3 text-slate-600">
                        {b.ingredients.length > 1 ? b.ingredients.map((i) => i.generic_name).join(" + ") : ""}
                        {b.manufacturer && <span className="block text-xs text-slate-500">{b.manufacturer}</span>}
                      </td>
                      <td className="p-3 text-right">
                        <span className={`chip ${BRAND_STYLE[b.status]}`}>{t(`med.${b.status}` as MsgKey)}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}
      </div>

      <SourceFacts d={d} />
      <References refs={d.references} />
    </article>
  );
}

/** Facts from outside sources that a reviewer accepted. India first; US items are labelled as US. */
function SourceFacts({ d }: { d: DrugDetail }) {
  const { t } = useI18n();
  if (!d.regulatory.length && !d.more_info.length && !d.identifiers.length) return null;
  return (
    <div className="mt-10 space-y-8">
      {d.regulatory.length > 0 && (
        <section>
          <h2 className="mb-3 text-xl font-bold">{t("med.regulatory")}</h2>
          <ul className="space-y-3">
            {d.regulatory.map((r, i) => (
              <li key={i} className="rounded-[var(--radius-card)] border border-slate-200 bg-white p-4">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                  {r.jurisdiction === "IN" ? t("med.regIN") : t("med.regUS")} · {r.authority}
                </p>
                <p className="mt-1 text-sm text-slate-800">{r.summary}</p>
                <p className="mt-2 flex flex-wrap gap-x-4 text-xs text-slate-500">
                  <span>{t("med.checkedOn")} {r.checked_on}</span>
                  {r.url && (
                    <a href={r.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-brand-700 hover:underline">
                      {new URL(r.url).hostname} <ExternalLink className="size-3" aria-hidden />
                    </a>
                  )}
                </p>
              </li>
            ))}
          </ul>
        </section>
      )}

      {d.more_info.length > 0 && (
        <section>
          <h2 className="mb-1 text-xl font-bold">{t("med.moreInfo")}</h2>
          <p className="mb-3 text-sm text-slate-600">{t("med.externalNote")}</p>
          <ul className="space-y-2">
            {d.more_info.map((m) => (
              <li key={m.url}>
                <a href={m.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1.5 font-medium text-brand-700 hover:underline">
                  {m.title} <ExternalLink className="size-3.5" aria-hidden />
                </a>
                <span className="ml-2 text-xs text-slate-500">{m.publisher}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {d.identifiers.length > 0 && (
        <section>
          <h2 className="mb-3 text-xl font-bold">{t("med.identifiers")}</h2>
          <dl className="grid grid-cols-[max-content_1fr] gap-x-4 gap-y-1 text-sm">
            {d.identifiers.map((c) => (
              <div key={`${c.system}-${c.code}`} className="contents">
                <dt className="text-slate-500">{CODE_SYSTEM_NAMES[c.system] ?? c.system}</dt>
                <dd className="font-mono">
                  {c.url ? <a href={c.url} target="_blank" rel="noopener noreferrer" className="text-brand-700 hover:underline">{c.code}</a> : c.code}
                  {c.display && <span className="ml-2 font-sans text-slate-500">{c.display}</span>}
                </dd>
              </div>
            ))}
          </dl>
        </section>
      )}

      {d.attributions.length > 0 && (
        <section className="border-t border-slate-200 pt-4">
          <h2 className="mb-2 text-sm font-semibold text-slate-700">{t("med.dataSources")}</h2>
          <ul className="space-y-1 text-xs text-slate-500">
            {d.attributions.map((a) => <li key={a.source}>{a.text}</li>)}
          </ul>
        </section>
      )}
    </div>
  );
}
