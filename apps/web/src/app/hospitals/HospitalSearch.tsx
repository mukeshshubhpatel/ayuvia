"use client";

import { Search } from "lucide-react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";
import { HospitalCardView, specialtyName } from "@/components/cards";
import { Alert, EmptyState, PageHeader, Spinner } from "@/components/ui";
import { useI18n } from "@/lib/i18n";
import type { HospitalCard, Page, Specialty } from "@/lib/types";
import { useApi } from "@/lib/useApi";

const FILTERS = ["q", "city", "specialty", "hospital_type", "emergency"] as const;
const TYPES = ["multispecialty", "clinic", "government", "nursing_home"];

export function HospitalSearch() {
  const { t, lang } = useI18n();
  const params = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();
  const specialties = useApi<Specialty[]>("/specialties").data ?? [];
  const query: Record<string, string | number> = { page_size: 30 };
  for (const k of FILTERS) if (params.get(k)) query[k] = params.get(k)!;
  const { data, error, reload } = useApi<Page<HospitalCard>>("/hospitals", query);
  const [q, setQ] = useState(params.get("q") ?? "");
  const [city, setCity] = useState(params.get("city") ?? "");

  const get = (k: string) => params.get(k) ?? "";
  const setParam = (updates: Record<string, string>) => {
    const next = new URLSearchParams(params);
    for (const [k, v] of Object.entries(updates)) {
      if (v) next.set(k, v);
      else next.delete(k);
    }
    router.replace(`${pathname}${next.size ? `?${next}` : ""}`, { scroll: false });
  };


  return (
    <>
      <PageHeader title={t("nav.hospitals")}>
        <form className="mt-6 grid max-w-3xl gap-2 sm:grid-cols-[1fr_180px_auto]" role="search"
          onSubmit={(e) => { e.preventDefault(); setParam({ q: q.trim(), city: city.trim() }); }}>
          <label className="relative">
            <span className="sr-only">{t("home.searchPlaceholder")}</span>
            <Search className="pointer-events-none absolute left-3 top-1/2 size-5 -translate-y-1/2 text-slate-400" aria-hidden />
            <input className="input pl-10" value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("home.searchPlaceholder")} />
          </label>
          <label>
            <span className="sr-only">{t("search.city")}</span>
            <input className="input" value={city} onChange={(e) => setCity(e.target.value)} placeholder={t("search.city")} />
          </label>
          <button className="btn-primary">{t("home.findHospital")}</button>
        </form>
        <div className="mt-4 flex flex-wrap items-center gap-2">
          <select aria-label={t("search.specialty")} className="input w-auto py-1.5 text-sm" value={get("specialty")}
            onChange={(e) => setParam({ specialty: e.target.value })}>
            <option value="">{t("search.allSpecialties")}</option>
            {specialties.map((s) => <option key={s.id} value={s.slug}>{specialtyName(s, lang)}</option>)}
          </select>
          <select aria-label={t("search.type")} className="input w-auto py-1.5 text-sm" value={get("hospital_type")}
            onChange={(e) => setParam({ hospital_type: e.target.value })}>
            <option value="">{t("search.type")}: {t("search.any")}</option>
            {TYPES.map((ty) => <option key={ty} value={ty}>{ty.replace("_", " ")}</option>)}
          </select>
          <label className="flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-sm">
            <input type="checkbox" className="accent-brand-600" checked={get("emergency") === "true"}
              onChange={(e) => setParam({ emergency: e.target.checked ? "true" : "" })} />
            {t("search.emergencyOnly")}
          </label>
        </div>
      </PageHeader>

      <section className="container-page py-8" aria-live="polite">
        {error && <Alert onRetry={reload}>{error}</Alert>}
        {!error && !data && <Spinner />}
        {data && (
          <>
            <p className="mb-4 text-sm text-slate-600">{data.total} {t("search.results")}</p>
            {data.items.length === 0 ? (
              <EmptyState>{t("search.noHospitals")}</EmptyState>
            ) : (
              <ul className="grid gap-4 md:grid-cols-2">
                {data.items.map((h) => <li key={h.id} className="flex"><HospitalCardView h={h} /></li>)}
              </ul>
            )}
          </>
        )}
      </section>
    </>
  );
}
