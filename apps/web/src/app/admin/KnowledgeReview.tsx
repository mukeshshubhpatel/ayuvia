"use client";

import { ExternalLink } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Alert, EmptyState, Spinner, StatusBadge } from "@/components/ui";
import { api } from "@/lib/api";
import { titleCase } from "@/lib/format";
import { useApi } from "@/lib/useApi";
import { SourceEvidence } from "./SourceEvidence";

interface Summary {
  conditions_by_status: Record<string, number>;
  medicines_by_status: Record<string, number>;
  interactions_by_status: Record<string, number>;
  brands_by_status: Record<string, number>;
  review_due_within_30_days: number;
}

interface QueueItem {
  kind: "condition" | "medicine";
  slug: string;
  name: string;
  status: string;
  source: string | null;
  problems: string[];
}

interface BrandItem {
  id: string;
  brand_name: string;
  strength: string;
  dosage_form: string;
  manufacturer: string | null;
  ingredients: string[];
  source: string | null;
}

type View = "queue" | "due" | "published" | "brands" | "sources";

const fmt = (r: Record<string, number>) =>
  Object.entries(r).map(([k, v]) => `${v} ${k.replace("_", " ")}`).join(" · ") || "none";

export function KnowledgeReview() {
  const summary = useApi<Summary>("/admin/knowledge/summary");
  const [view, setView] = useState<View>("queue");
  const s = summary.data;

  return (
    <div className="space-y-6">
      <p className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
        Publishing puts content in front of patients. Check every fact against the cited references, and record a medical
        reviewer before publishing. Imported records always arrive as drafts. Brand entries stay unverified until checked
        against the pack label and the CDSCO approval.
      </p>

      {summary.error && <Alert onRetry={summary.reload}>{summary.error}</Alert>}
      {s && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {([["Conditions", s.conditions_by_status], ["Medicines", s.medicines_by_status],
             ["Interactions", s.interactions_by_status], ["Brands", s.brands_by_status]] as const).map(([label, r]) => (
            <div key={label} className="card p-5">
              <p className="text-sm text-slate-600">{label}</p>
              <p className="mt-1 text-3xl font-bold tabular-nums">{Object.values(r).reduce((a, b) => a + b, 0)}</p>
              <p className="mt-1 text-xs text-slate-500">{fmt(r)}</p>
            </div>
          ))}
          <div className="card p-5">
            <p className="text-sm text-slate-600">Review due in 30 days</p>
            <p className="mt-1 text-3xl font-bold tabular-nums">{s.review_due_within_30_days}</p>
          </div>
        </div>
      )}

      <div className="flex flex-wrap gap-2">
        {([["queue", "Drafts to review"], ["due", "Review due"], ["published", "Due within a year"], ["brands", "Brand verification"], ["sources", "Source evidence"]] as const).map(([v, label]) => (
          <button key={v} onClick={() => setView(v)} aria-pressed={view === v}
            className={`rounded-full border px-4 py-1.5 text-sm font-medium ${view === v ? "border-brand-600 bg-brand-600 text-white" : "border-slate-300 bg-white"}`}>
            {label}
          </button>
        ))}
      </div>

      {view === "queue" && <Records path="/admin/knowledge/queue" onChange={summary.reload} empty="No drafts waiting for review." />}
      {view === "due" && <Records path="/admin/knowledge/review-due" query={{ within_days: 30 }} onChange={summary.reload} empty="Nothing is due for review in the next 30 days." />}
      {view === "published" && <Records path="/admin/knowledge/review-due" query={{ within_days: 365 }} onChange={summary.reload} empty="Nothing published." />}
      {view === "brands" && <Brands onChange={summary.reload} />}
      {view === "sources" && <SourceEvidence />}
    </div>
  );
}

function Records({ path, query, onChange, empty }: { path: string; query?: Record<string, number>; onChange: () => void; empty: string }) {
  const { data, error: loadError, reload } = useApi<QueueItem[]>(path, query);
  const [actionError, setError] = useState<string | null>(null);
  const [note, setNote] = useState("");
  const error = actionError ?? loadError;

  async function decide(item: QueueItem, action: "publish" | "unpublish") {
    setError(null);
    try {
      const segment = item.kind === "condition" ? "conditions" : "medicines";
      await api(`/admin/knowledge/${segment}/${item.slug}`, { method: "POST", body: { action, note: note || null } });
      reload();
      onChange();
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <div className="space-y-4">
      <label className="block max-w-xl">
        <span className="label">Review note (saved in the audit log with your decision)</span>
        <input className="input" maxLength={1000} value={note} onChange={(e) => setNote(e.target.value)}
          placeholder="e.g. Checked against WHO fact sheet and NCVBDC guideline" />
      </label>
      {error && <Alert>{error}</Alert>}
      {!data && !loadError && <Spinner />}
      {data?.length === 0 && <EmptyState>{empty}</EmptyState>}
      <ul className="space-y-3">
        {data?.map((item) => {
          const published = item.status.startsWith("due");
          const href = item.kind === "condition" ? `/conditions/${item.slug}` : `/medicines/${item.slug}`;
          return (
            <li key={`${item.kind}-${item.slug}`} className="card space-y-2 p-5">
              <div className="flex flex-wrap items-center gap-2">
                <h3 className="font-semibold">{item.name}</h3>
                <span className="chip bg-slate-100 text-slate-700">{titleCase(item.kind)}</span>
                <StatusBadge status={published ? "confirmed" : "pending"} label={titleCase(item.status)} />
                {published && (
                  <Link href={href} target="_blank" className="inline-flex items-center gap-1 text-sm text-brand-700 hover:underline">
                    View <ExternalLink className="size-3" aria-hidden />
                  </Link>
                )}
              </div>
              {item.source && <p className="text-xs text-slate-500">Source: {item.source}</p>}
              {item.problems.length > 0 && (
                <div className="text-sm text-amber-800">
                  <p className="font-medium">Fix before publishing:</p>
                  <ul className="list-disc pl-5">{item.problems.map((p) => <li key={p}>{p}</li>)}</ul>
                </div>
              )}
              <div className="flex flex-wrap gap-2">
                {!published && (
                  <button className="btn-primary py-1.5 text-sm" disabled={item.problems.length > 0} onClick={() => decide(item, "publish")}>
                    Approve &amp; publish
                  </button>
                )}
                {published && (
                  <>
                    <button className="btn-primary py-1.5 text-sm" onClick={() => decide(item, "publish")}>Re-reviewed: renew for a year</button>
                    <button className="btn-outline py-1.5 text-sm" onClick={() => decide(item, "unpublish")}>Unpublish</button>
                  </>
                )}
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

function Brands({ onChange }: { onChange: () => void }) {
  const [status, setStatus] = useState<"unverified" | "verified" | "withdrawn">("unverified");
  const { data, error: loadError, reload } = useApi<BrandItem[]>("/admin/knowledge/brands", { status_: status });
  const [evidence, setEvidence] = useState<Record<string, string>>({});
  const [actionError, setError] = useState<string | null>(null);
  const error = actionError ?? loadError;

  async function decide(b: BrandItem, next: "verified" | "withdrawn" | "unverified") {
    setError(null);
    const ev = (evidence[b.id] ?? "").trim();
    if (ev.length < 10) {
      setError(`Write the evidence for ${b.brand_name} first (at least 10 characters), e.g. the CDSCO approval or label you checked.`);
      return;
    }
    try {
      await api(`/admin/knowledge/brands/${b.id}`, { method: "POST", body: { status: next, evidence: ev } });
      reload();
      onChange();
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex gap-2">
        {(["unverified", "verified", "withdrawn"] as const).map((s) => (
          <button key={s} onClick={() => setStatus(s)} aria-pressed={status === s}
            className={`rounded-full border px-3 py-1 text-sm ${status === s ? "border-navy-700 bg-navy-700 text-white" : "border-slate-300 bg-white"}`}>
            {titleCase(s)}
          </button>
        ))}
      </div>
      {error && <Alert>{error}</Alert>}
      {!data && !loadError && <Spinner />}
      {data?.length === 0 && <EmptyState>No brands in this list.</EmptyState>}
      <ul className="space-y-3">
        {data?.map((b) => (
          <li key={b.id} className="card space-y-3 p-5">
            <div className="flex flex-wrap items-baseline gap-2">
              <h3 className="font-semibold">{b.brand_name}</h3>
              <span className="text-sm text-slate-600">{b.strength} · {b.dosage_form}</span>
              <span className="text-sm text-slate-600">· {b.ingredients.join(" + ")}</span>
              {b.manufacturer && <span className="text-sm text-slate-500">· {b.manufacturer}</span>}
            </div>
            {b.source && <p className="text-xs text-slate-500">Source: {b.source}</p>}
            <label className="block">
              <span className="sr-only">Evidence for {b.brand_name}</span>
              <input className="input text-sm" value={evidence[b.id] ?? ""} maxLength={1000}
                onChange={(e) => setEvidence({ ...evidence, [b.id]: e.target.value })}
                placeholder="Evidence: CDSCO approval / pack label checked, manufacturer, date" />
            </label>
            <div className="flex flex-wrap gap-2">
              {status !== "verified" && <button className="btn-primary py-1.5 text-sm" onClick={() => decide(b, "verified")}>Mark verified</button>}
              {status !== "withdrawn" && <button className="btn-outline py-1.5 text-sm" onClick={() => decide(b, "withdrawn")}>Mark withdrawn</button>}
              {status !== "unverified" && <button className="btn-outline py-1.5 text-sm" onClick={() => decide(b, "unverified")}>Back to unverified</button>}
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
