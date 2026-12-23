"use client";

import { Search, SlidersHorizontal } from "lucide-react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useCallback, useState } from "react";
import { DoctorCardView, specialtyName } from "@/components/cards";
import { Alert, EmptyState, PageHeader, Spinner } from "@/components/ui";
import { LANGUAGE_NAMES, useI18n } from "@/lib/i18n";
import type { DoctorCard, Page, Specialty } from "@/lib/types";
import { useApi } from "@/lib/useApi";

const FILTERS = ["q", "specialty", "city", "consultation_type", "language", "available_on"] as const;

export function DoctorSearch() {
  const { t, lang } = useI18n();
  const params = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();

  const [q, setQ] = useState(params.get("q") ?? "");
  const [showFilters, setShowFilters] = useState(false);

  const get = (k: string) => params.get(k) ?? "";
  const page = Number(params.get("page") ?? 1);

  const setParam = useCallback(
    (updates: Record<string, string>) => {
      const next = new URLSearchParams(params);
      for (const [k, v] of Object.entries(updates)) {
        if (v) next.set(k, v);
        else next.delete(k);
      }
      if (!("page" in updates)) next.delete("page");
      router.replace(`${pathname}${next.size ? `?${next}` : ""}`, { scroll: false });
    },
    [params, pathname, router],
  );

  const specialties = useApi<Specialty[]>("/specialties").data ?? [];
  const query: Record<string, string | number> = { page, page_size: 10 };
  for (const k of FILTERS) if (params.get(k)) query[k] = params.get(k)!;
  const { data, error, reload } = useApi<Page<DoctorCard>>("/doctors", query);

  const activeSpecialty = specialties.find((s) => s.slug === get("specialty"));
  const hasFilters = FILTERS.some((k) => params.get(k));
  const pages = data ? Math.ceil(data.total / data.page_size) : 0;

  return (
    <>
      <PageHeader
        title={activeSpecialty ? specialtyName(activeSpecialty, lang) : t("nav.doctors")}
        subtitle={activeSpecialty?.description ?? undefined}
      >
        <form className="mt-6 flex max-w-2xl gap-2" role="search"
          onSubmit={(e) => { e.preventDefault(); setParam({ q: q.trim() }); }}>
          <label className="relative flex-1">
            <span className="sr-only">{t("home.searchPlaceholder")}</span>
            <Search className="pointer-events-none absolute left-3 top-1/2 size-5 -translate-y-1/2 text-slate-400" aria-hidden />
            <input className="input pl-10" value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("home.searchPlaceholder")} />
          </label>
          <button className="btn-primary">{t("home.findDoctor")}</button>
        </form>
      </PageHeader>

      <div className="container-page grid gap-8 py-8 lg:grid-cols-[260px_1fr]">
        <aside>
          <button className="btn-outline mb-4 w-full lg:hidden" onClick={() => setShowFilters(!showFilters)} aria-expanded={showFilters}>
            <SlidersHorizontal className="size-4" aria-hidden /> {t("search.filters")}
          </button>
          <div className={`card space-y-5 p-5 ${showFilters ? "" : "hidden lg:block"}`}>
            <div>
              <label className="label" htmlFor="f-spec">{t("search.specialty")}</label>
              <select id="f-spec" className="input" value={get("specialty")} onChange={(e) => setParam({ specialty: e.target.value })}>
                <option value="">{t("search.allSpecialties")}</option>
                {specialties.map((s) => <option key={s.id} value={s.slug}>{specialtyName(s, lang)}</option>)}
              </select>
            </div>
            <div>
              <label className="label" htmlFor="f-city">{t("search.city")}</label>
              <input id="f-city" className="input" defaultValue={get("city")} placeholder="Mumbai"
                onBlur={(e) => e.target.value !== get("city") && setParam({ city: e.target.value.trim() })}
                onKeyDown={(e) => e.key === "Enter" && setParam({ city: (e.target as HTMLInputElement).value.trim() })} />
            </div>
            <fieldset>
              <legend className="label">{t("search.consultation")}</legend>
              <div className="flex gap-1.5">
                {[["", t("search.any")], ["in_person", t("search.inPerson")], ["online", t("search.online")]].map(([v, label]) => (
                  <button key={v} type="button" onClick={() => setParam({ consultation_type: v })}
                    aria-pressed={get("consultation_type") === v}
                    className={`flex-1 whitespace-nowrap rounded-lg border px-1.5 py-1.5 text-[13px] font-medium transition ${
                      get("consultation_type") === v ? "border-brand-600 bg-brand-600 text-white" : "border-slate-300 hover:border-brand-600"
                    }`}>
                    {label}
                  </button>
                ))}
              </div>
            </fieldset>
            <div>
              <label className="label" htmlFor="f-lang">{t("search.language")}</label>
              <select id="f-lang" className="input" value={get("language")} onChange={(e) => setParam({ language: e.target.value })}>
                <option value="">{t("search.any")}</option>
                {Object.entries(LANGUAGE_NAMES).map(([code, n]) => <option key={code} value={code}>{n[lang]}</option>)}
              </select>
            </div>
            <div>
              <label className="label" htmlFor="f-date">{t("search.date")}</label>
              <input id="f-date" type="date" className="input" value={get("available_on")}
                onChange={(e) => setParam({ available_on: e.target.value })} />
            </div>
            {hasFilters && (
              <button className="btn-ghost w-full" onClick={() => { setQ(""); router.replace(pathname); }}>
                {t("search.clear")}
              </button>
            )}
          </div>
        </aside>

        <section aria-live="polite">
          {error && <Alert onRetry={reload}>{error}</Alert>}
          {!error && !data && <Spinner />}
          {data && (
            <>
              <p className="mb-4 text-sm text-slate-600">{data.total} {t("search.results")}</p>
              {data.items.length === 0 ? (
                <EmptyState>{t("search.noDoctors")}</EmptyState>
              ) : (
                <ul className="space-y-4">
                  {data.items.map((d) => <li key={d.id}><DoctorCardView d={d} /></li>)}
                </ul>
              )}
              {pages > 1 && (
                <nav className="mt-6 flex items-center justify-center gap-2" aria-label="Pagination">
                  <button className="btn-outline" disabled={page <= 1} onClick={() => setParam({ page: String(page - 1) })}>←</button>
                  <span className="px-3 text-sm">{page} / {pages}</span>
                  <button className="btn-outline" disabled={page >= pages} onClick={() => setParam({ page: String(page + 1) })}>→</button>
                </nav>
              )}
            </>
          )}
        </section>
      </div>
    </>
  );
}
