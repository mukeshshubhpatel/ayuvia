"use client";

import { AlertTriangle, ArrowLeft, ExternalLink, Plus, Search, X } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useDeferredValue, useState } from "react";
import { SeverityBadge } from "@/components/kb";
import { Alert, PageHeader, Spinner } from "@/components/ui";
import { api } from "@/lib/api";
import { titleCase } from "@/lib/format";
import { useI18n } from "@/lib/i18n";
import type { InteractionResult, LookupItem } from "@/lib/types";
import { useApi } from "@/lib/useApi";

type Picked = Pick<LookupItem, "kind" | "id" | "label" | "detail">;
const MAX = 10;

export function InteractionChecker() {
  const { t, lang } = useI18n();
  const params = useSearchParams();
  const [items, setItems] = useState<Picked[]>(() => {
    const add = params.get("add");
    return add ? [{ kind: "drug", id: add, label: titleCase(add.replace(/-/g, " ")), detail: "" }] : [];
  });
  const [q, setQ] = useState("");
  const query = useDeferredValue(q.trim());
  const lookup = useApi<LookupItem[]>(query.length >= 2 ? "/medicines/lookup" : null, { q: query });
  const [result, setResult] = useState<InteractionResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const options = (lookup.data ?? []).filter((o) => !items.some((i) => i.kind === o.kind && i.id === o.id));

  function add(o: Picked) {
    if (items.length >= MAX) return;
    setItems([...items, { kind: o.kind, id: o.id, label: o.label, detail: o.detail }]);
    setQ("");
    setResult(null);
  }
  function remove(i: number) {
    setItems(items.filter((_, j) => j !== i));
    setResult(null);
  }
  async function check() {
    setError(null);
    if (items.length < 2) {
      setError(t("ix.needTwo"));
      return;
    }
    setBusy(true);
    try {
      setResult(await api<InteractionResult>("/medicines/interactions", {
        method: "POST", body: { items: items.map(({ kind, id }) => ({ kind, id })), lang },
      }));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PageHeader title={t("ix.title")} subtitle={t("ix.subtitle")} />
      <div className="container-page max-w-3xl space-y-6 py-8">
        <Link href="/medicines" className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-brand-700">
          <ArrowLeft className="size-4" aria-hidden /> {t("med.title")}
        </Link>

        <div className="card space-y-4 p-6">
          {items.length > 0 && (
            <ul className="flex flex-wrap gap-2">
              {items.map((it, i) => (
                <li key={`${it.kind}-${it.id}`} className="chip gap-2 bg-brand-50 py-1.5 pr-1.5 text-brand-800">
                  <span>{it.label}{it.detail && <span className="ml-1 text-xs text-brand-700/70">({it.detail})</span>}</span>
                  <button onClick={() => remove(i)} className="rounded-full p-0.5 hover:bg-brand-100" aria-label={`${t("ix.remove")} ${it.label}`}>
                    <X className="size-3.5" aria-hidden />
                  </button>
                </li>
              ))}
            </ul>
          )}

          <div className="relative">
            <label className="relative block">
              <span className="sr-only">{t("ix.add")}</span>
              <Search className="pointer-events-none absolute left-3 top-1/2 size-5 -translate-y-1/2 text-slate-400" aria-hidden />
              <input className="input pl-10" placeholder={t("ix.add")} value={q} onChange={(e) => setQ(e.target.value)}
                disabled={items.length >= MAX} autoComplete="off" role="combobox" aria-expanded={options.length > 0 && query.length >= 2}
                aria-controls="ix-options" />
            </label>
            {query.length >= 2 && (lookup.loading || options.length > 0) && (
              <ul id="ix-options" role="listbox" className="absolute z-10 mt-1 max-h-72 w-full overflow-y-auto rounded-xl border border-slate-200 bg-white shadow-lg">
                {lookup.loading && !lookup.data && <li className="p-3 text-sm text-slate-500">{t("common.loading")}</li>}
                {options.map((o) => (
                  <li key={`${o.kind}-${o.id}`} role="option" aria-selected={false}>
                    <button onClick={() => add(o)} className="flex w-full items-center gap-3 px-4 py-2.5 text-left text-sm hover:bg-brand-50">
                      <Plus className="size-4 shrink-0 text-brand-600" aria-hidden />
                      <span className="font-medium">{o.label}</span>
                      <span className="truncate text-slate-500">{o.detail}</span>
                      {o.status === "unverified" && <span className="chip ml-auto shrink-0 bg-amber-50 text-xs text-amber-800">{t("med.unverified")}</span>}
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <button className="btn-primary" onClick={check} disabled={busy}>{t("ix.check")}</button>
          {error && <Alert>{error}</Alert>}
        </div>

        {busy && <Spinner />}
        {result && !busy && <Results r={result} />}
      </div>
    </>
  );
}

function Results({ r }: { r: InteractionResult }) {
  const { t } = useI18n();
  return (
    <div className="space-y-6" aria-live="polite">
      {r.duplicates.length > 0 && (
        <section className="rounded-[var(--radius-card)] border border-red-200 bg-red-50 p-6">
          <h2 className="flex items-center gap-2 text-lg font-bold text-red-800"><AlertTriangle className="size-5" aria-hidden /> {t("ix.duplicates")}</h2>
          <ul className="mt-3 space-y-1 text-red-900">
            {r.duplicates.map((d) => (
              <li key={d.drug.slug}><strong>{d.drug.generic_name}</strong> {t("ix.duplicateNote")}: {d.items.join(", ")}</li>
            ))}
          </ul>
        </section>
      )}

      {r.interactions.length === 0 ? (
        <p className="card p-6 text-slate-700">{t("ix.none")}</p>
      ) : (
        <section className="space-y-3">
          <h2 className="text-xl font-bold">{t("ix.found")}</h2>
          {r.interactions.map((x) => (
            <article key={x.drugs.map((d) => d.slug).join("+")} className="card space-y-3 p-5">
              <div className="flex flex-wrap items-center gap-2">
                <SeverityBadge severity={x.severity} />
                <h3 className="font-semibold">{x.drugs.map((d) => d.generic_name).join(" + ")}</h3>
                <span className="text-sm text-slate-500">({x.items.join(", ")})</span>
              </div>
              <dl className="space-y-2 text-sm">
                <div><dt className="font-semibold">{t("ix.what")}</dt><dd className="text-slate-700">{x.effect}</dd></div>
                {x.mechanism && <div><dt className="font-semibold">{t("ix.why")}</dt><dd className="text-slate-700">{x.mechanism}</dd></div>}
                <div><dt className="font-semibold">{t("ix.manage")}</dt><dd className="text-slate-700">{x.management}</dd></div>
              </dl>
              {x.references.length > 0 && (
                <p className="flex flex-wrap gap-3 text-xs">
                  {x.references.map((ref) => (
                    <a key={ref.url} href={ref.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-brand-700 hover:underline">
                      {ref.title} <ExternalLink className="size-3" aria-hidden />
                    </a>
                  ))}
                </p>
              )}
            </article>
          ))}
        </section>
      )}
      <p className="text-sm text-slate-500">{r.pairs_checked} {t("ix.pairs")}</p>
      <p className="rounded-xl bg-slate-100 p-4 text-sm text-slate-600">{r.disclaimer}</p>
    </div>
  );
}
