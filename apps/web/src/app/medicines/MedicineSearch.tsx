"use client";

import { ArrowRight, Pill, Search, Shuffle } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useDeferredValue, useState } from "react";
import { Alert, EmptyState, PageHeader, Spinner } from "@/components/ui";
import { useI18n } from "@/lib/i18n";
import type { DrugCard, Page } from "@/lib/types";
import { useApi } from "@/lib/useApi";

const PAGE_SIZE = 30;

export function MedicineSearch() {
  const { t, lang } = useI18n();
  const params = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();
  const page = Number(params.get("page") ?? "1") || 1;
  const [q, setQ] = useState(params.get("q") ?? "");
  const query = useDeferredValue(q.trim());
  const { data, error, reload } = useApi<Page<DrugCard>>("/medicines", { lang, q: query || undefined, page, page_size: PAGE_SIZE });
  const pages = data ? Math.ceil(data.total / data.page_size) : 1;
  const goPage = (p: number) => router.replace(p > 1 ? `${pathname}?page=${p}` : pathname, { scroll: false });

  return (
    <>
      <PageHeader title={t("med.title")} subtitle={t("med.subtitle")}>
        <div className="mt-6 flex flex-col gap-3 sm:flex-row">
          <label className="relative flex-1">
            <span className="sr-only">{t("med.search")}</span>
            <Search className="pointer-events-none absolute left-3 top-1/2 size-5 -translate-y-1/2 text-slate-400" aria-hidden />
            <input className="input pl-10" type="search" placeholder={t("med.search")} value={q}
              onChange={(e) => { setQ(e.target.value); if (page !== 1) goPage(1); }} />
          </label>
          <Link href="/medicines/interactions" className="btn-navy">
            <Shuffle className="size-4" aria-hidden /> {t("med.checkInteractions")}
          </Link>
        </div>
      </PageHeader>

      <div className="container-page py-8" aria-live="polite">
        {error && <Alert onRetry={reload}>{error}</Alert>}
        {!error && !data && <Spinner />}
        {data && data.items.length === 0 && <EmptyState>{t("med.none")}</EmptyState>}
        {data && data.items.length > 0 && (
          <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {data.items.map((d) => (
              <li key={d.slug}>
                <Link href={`/medicines/${d.slug}`} className="card group flex h-full flex-col p-6 transition hover:border-brand-200">
                  <span className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-brand-700">
                    <Pill className="size-4" aria-hidden /> {d.drug_class}
                  </span>
                  <h2 className="mt-2 text-lg font-semibold group-hover:text-brand-700">
                    {d.generic_name}
                    {lang === "hi" && d.name_hi && <span className="ml-2 font-normal text-slate-500">{d.name_hi}</span>}
                  </h2>
                  {d.brand_examples.length > 0 && (
                    <p className="mt-0.5 text-sm text-slate-500">{t("med.alsoSold")}: {d.brand_examples.join(", ")}</p>
                  )}
                  <p className="mt-2 line-clamp-3 text-sm text-slate-600">{d.summary}</p>
                  <span className="mt-auto flex items-center gap-2 pt-5 text-xs">
                    <span className={`chip ${d.rx_required ? "bg-amber-50 text-amber-800" : "bg-emerald-50 text-emerald-700"}`}>
                      {d.rx_required ? t("med.rx") : t("med.otc")}
                    </span>
                    <ArrowRight className="ml-auto size-4 text-brand-700" aria-hidden />
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
        {pages > 1 && (
          <nav className="mt-8 flex items-center justify-center gap-3" aria-label="Pages">
            <button className="btn-outline py-1.5 text-sm" disabled={page <= 1} onClick={() => goPage(page - 1)}>←</button>
            <span className="text-sm text-slate-600">{page} / {pages}</span>
            <button className="btn-outline py-1.5 text-sm" disabled={page >= pages} onClick={() => goPage(page + 1)}>→</button>
          </nav>
        )}
      </div>
    </>
  );
}
