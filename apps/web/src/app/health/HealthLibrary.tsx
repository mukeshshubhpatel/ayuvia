"use client";

import { ArrowRight } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { Alert, EmptyState, PageHeader, Spinner } from "@/components/ui";
import { fmtDate } from "@/lib/format";
import { useI18n } from "@/lib/i18n";
import type { ArticleCard, Category, Page } from "@/lib/types";
import { useApi } from "@/lib/useApi";

export function HealthLibrary() {
  const { t, lang } = useI18n();
  const params = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();
  const category = params.get("category") ?? "";
  const categories = useApi<Category[]>("/articles/categories").data ?? [];
  const { data, error, reload } = useApi<Page<ArticleCard>>("/articles", { lang, category, page_size: 50 });

  const pick = (slug: string) => router.replace(slug ? `${pathname}?category=${slug}` : pathname, { scroll: false });

  return (
    <>
      <PageHeader title={t("health.title")} subtitle={t("health.subtitle")} />
      <div className="container-page py-8">
        <div className="-mx-1 mb-6 flex gap-2 overflow-x-auto px-1 pb-2" role="tablist">
          {[{ slug: "", name: t("health.all"), name_hi: t("health.all") }, ...categories].map((c) => (
            <button key={c.slug} role="tab" aria-selected={category === c.slug} onClick={() => pick(c.slug)}
              className={`shrink-0 rounded-full border px-4 py-1.5 text-sm font-medium transition ${
                category === c.slug ? "border-brand-600 bg-brand-600 text-white" : "border-slate-300 bg-white hover:border-brand-600"
              }`}>
              {lang === "hi" ? c.name_hi : c.name}
            </button>
          ))}
        </div>

        <div aria-live="polite">
          {error && <Alert onRetry={reload}>{error}</Alert>}
          {!error && !data && <Spinner />}
          {data && data.items.length === 0 && (
            <EmptyState>{lang === "hi" ? "इस विषय पर अभी कोई लेख नहीं है।" : "No articles on this topic yet."}</EmptyState>
          )}
          {data && data.items.length > 0 && (
            <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {data.items.map((a) => (
                <li key={a.id}>
                  <Link href={`/health/${a.slug}`} className="card group flex h-full flex-col p-6 transition hover:border-brand-200">
                    <span className="text-xs font-semibold uppercase tracking-wide text-brand-700">
                      {(() => { const c = categories.find((x) => x.slug === a.category); return c ? (lang === "hi" ? c.name_hi : c.name) : a.category; })()}
                    </span>
                    <h2 className="mt-2 text-lg font-semibold group-hover:text-brand-700">{a.title}</h2>
                    <p className="mt-2 line-clamp-3 text-sm text-slate-600">{a.summary}</p>
                    <span className="mt-auto flex items-center justify-between pt-5 text-xs text-slate-500">
                      {a.reviewed_at && <span>{t("health.lastReviewed")}: {fmtDate(a.reviewed_at, lang)}</span>}
                      <ArrowRight className="size-4 text-brand-700" aria-hidden />
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </>
  );
}
