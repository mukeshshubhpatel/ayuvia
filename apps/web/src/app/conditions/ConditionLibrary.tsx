"use client";

import { ArrowRight, Search, Stethoscope } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useDeferredValue, useState } from "react";
import { bodySystemName } from "@/components/kb";
import { Alert, EmptyState, PageHeader, Spinner } from "@/components/ui";
import { useI18n } from "@/lib/i18n";
import type { BodySystem, ConditionCard, Page } from "@/lib/types";
import { useApi } from "@/lib/useApi";

const LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ".split("");
const PAGE_SIZE = 30;

export function ConditionLibrary() {
  const { t, lang } = useI18n();
  const params = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();
  const system = params.get("system") ?? "";
  const letter = params.get("letter") ?? "";
  const page = Number(params.get("page") ?? "1") || 1;
  const [q, setQ] = useState(params.get("q") ?? "");
  const query = useDeferredValue(q.trim());

  const systems = useApi<BodySystem[]>("/conditions/body-systems").data ?? [];
  const { data, error, reload } = useApi<Page<ConditionCard>>("/conditions", {
    lang, q: query || undefined, body_system: system || undefined, letter: query ? undefined : letter || undefined,
    page, page_size: PAGE_SIZE,
  });

  const setParam = (changes: Record<string, string>) => {
    const next = new URLSearchParams(params.toString());
    for (const [k, v] of Object.entries(changes)) {
      if (v) next.set(k, v);
      else next.delete(k);
    }
    if (!("page" in changes)) next.delete("page");
    const s = next.toString();
    router.replace(s ? `${pathname}?${s}` : pathname, { scroll: false });
  };

  const pages = data ? Math.ceil(data.total / data.page_size) : 1;

  return (
    <>
      <PageHeader title={t("cond.title")} subtitle={t("cond.subtitle")}>
        <div className="mt-6 flex flex-col gap-3 sm:flex-row">
          <label className="relative flex-1">
            <span className="sr-only">{t("cond.search")}</span>
            <Search className="pointer-events-none absolute left-3 top-1/2 size-5 -translate-y-1/2 text-slate-400" aria-hidden />
            <input className="input pl-10" type="search" placeholder={t("cond.search")} value={q}
              onChange={(e) => { setQ(e.target.value); if (page !== 1) setParam({ page: "" }); }} />
          </label>
          <label className="sm:w-64">
            <span className="sr-only">{t("cond.allSystems")}</span>
            <select className="input" value={system} onChange={(e) => setParam({ system: e.target.value })}>
              <option value="">{t("cond.allSystems")}</option>
              {systems.map((s) => <option key={s.name} value={s.name}>{bodySystemName(s.name, lang)} ({s.count})</option>)}
            </select>
          </label>
        </div>
        <div className="mt-4 flex flex-wrap gap-1" aria-label="A–Z">
          <button onClick={() => setParam({ letter: "" })} aria-pressed={!letter}
            className={`rounded-md px-2.5 py-1 text-sm font-semibold ${!letter ? "bg-brand-600 text-white" : "text-navy-700 hover:bg-white"}`}>
            {t("cond.all")}
          </button>
          {LETTERS.map((l) => (
            <button key={l} onClick={() => setParam({ letter: l })} aria-pressed={letter === l} disabled={!!query}
              className={`w-8 rounded-md py-1 text-sm font-semibold disabled:opacity-40 ${letter === l ? "bg-brand-600 text-white" : "text-navy-700 hover:bg-white"}`}>
              {l}
            </button>
          ))}
        </div>
      </PageHeader>

      <div className="container-page py-8" aria-live="polite">
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
          <p className="text-sm text-slate-600">{data ? `${data.total} ${t("cond.count")}` : " "}</p>
          <Link href="/symptom-checker" className="btn-outline py-1.5 text-sm">
            <Stethoscope className="size-4" aria-hidden /> {t("cond.checkSymptoms")}
          </Link>
        </div>
        {error && <Alert onRetry={reload}>{error}</Alert>}
        {!error && !data && <Spinner />}
        {data && data.items.length === 0 && <EmptyState>{t("cond.none")}</EmptyState>}
        {data && data.items.length > 0 && (
          <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {data.items.map((c) => (
              <li key={c.slug}>
                <Link href={`/conditions/${c.slug}`} className="card group flex h-full flex-col p-6 transition hover:border-brand-200">
                  <span className="text-xs font-semibold uppercase tracking-wide text-brand-700">{bodySystemName(c.body_system, lang)}</span>
                  <h2 className="mt-2 text-lg font-semibold group-hover:text-brand-700">{c.name}</h2>
                  {c.alternative_names.length > 0 && (
                    <p className="mt-0.5 text-sm text-slate-500">{t("cond.alsoCalled")}: {c.alternative_names.slice(0, 3).join(", ")}</p>
                  )}
                  <p className="mt-2 line-clamp-3 text-sm text-slate-600">{c.summary}</p>
                  <span className="mt-auto flex flex-wrap items-center gap-2 pt-5 text-xs">
                    {c.urgency === "emergency" && <span className="chip bg-red-50 text-red-700">{t("nav.emergency")}</span>}
                    {c.india_priority && <span className="chip bg-orange-50 text-orange-800">{t("cond.indiaPriority")}</span>}
                    {c.contagious && <span className="chip bg-slate-100 text-slate-700">{t("cond.contagious")}</span>}
                    <ArrowRight className="ml-auto size-4 text-brand-700" aria-hidden />
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
        {pages > 1 && (
          <nav className="mt-8 flex items-center justify-center gap-3" aria-label="Pages">
            <button className="btn-outline py-1.5 text-sm" disabled={page <= 1} onClick={() => setParam({ page: String(page - 1) })}>←</button>
            <span className="text-sm text-slate-600">{page} / {pages}</span>
            <button className="btn-outline py-1.5 text-sm" disabled={page >= pages} onClick={() => setParam({ page: String(page + 1) })}>→</button>
          </nav>
        )}
      </div>
    </>
  );
}
