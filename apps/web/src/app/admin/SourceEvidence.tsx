"use client";

import { ExternalLink, RefreshCw } from "lucide-react";
import { useState } from "react";
import { Alert, EmptyState, Spinner } from "@/components/ui";
import { api } from "@/lib/api";
import { titleCase } from "@/lib/format";
import { CODE_SYSTEM_NAMES, type SourceCode, type SourceInfo, type SourceRecord } from "@/lib/types";
import { useApi } from "@/lib/useApi";

const REUSE_LABEL: Record<SourceInfo["reuse"], string> = {
  show: "May show with attribution",
  evidence: "Reviewer evidence + link",
  link: "Link only",
  licence: "Needs licence / onboarding",
};

const KIND_LABEL: Record<string, string> = {
  terminology: "RxNorm concept",
  label: "US label",
  label_list: "US label list",
  approval: "Approval",
  safety_notice: "Safety notice",
  recall: "US recalls",
  adverse_event_summary: "Adverse-event reports",
  patient_info_link: "Patient leaflet link",
  chemistry: "Chemistry",
  registry_entry: "ABDM registry entry",
};

export function SourceEvidence() {
  const [part, setPart] = useState<"records" | "codes" | "sources">("records");
  return (
    <div className="space-y-5">
      <p className="rounded-xl border border-sky-200 bg-sky-50 p-4 text-sm text-sky-900">
        Facts collected from free outside sources wait here. Accepting a record lets the medicine page show it, but only
        as far as the source&apos;s licence allows: label text is never shown, link-only sources show a link, and
        adverse-event reports and US recalls stay for reviewers. A US approval is never evidence of approval in India.
        Doses from any source are not prescribing instructions.
      </p>
      <div className="flex gap-2">
        {([["records", "Records"], ["codes", "Codes"], ["sources", "Sources & licences"]] as const).map(([v, label]) => (
          <button key={v} onClick={() => setPart(v)} aria-pressed={part === v}
            className={`rounded-full border px-3 py-1 text-sm ${part === v ? "border-navy-700 bg-navy-700 text-white" : "border-slate-300 bg-white"}`}>
            {label}
          </button>
        ))}
      </div>
      {part === "records" && <Records />}
      {part === "codes" && <Codes />}
      {part === "sources" && <Sources />}
    </div>
  );
}

function Records() {
  const [status, setStatus] = useState<SourceRecord["status"]>("new");
  const [drug, setDrug] = useState("");
  const [source, setSource] = useState("");
  const query = { status, limit: 200, ...(drug.trim() ? { drug: drug.trim().toLowerCase() } : {}), ...(source ? { source } : {}) };
  const { data, error: loadError, reload } = useApi<SourceRecord[]>("/admin/knowledge/sources/records", query);
  const sources = useApi<SourceInfo[]>("/admin/knowledge/sources");
  const [notes, setNotes] = useState<Record<string, string>>({});
  const [summaries, setSummaries] = useState<Record<string, { en?: string; hi?: string }>>({});
  const [actionError, setError] = useState<string | null>(null);
  const [fetching, setFetching] = useState(false);
  const error = actionError ?? loadError;

  async function decide(r: SourceRecord, action: "accept" | "dismiss") {
    setError(null);
    const note = (notes[r.id] ?? "").trim();
    if (action === "accept" && note.length < 10) {
      setError("Say what you checked before accepting (at least 10 characters).");
      return;
    }
    try {
      const ps = summaries[r.id];
      await api(`/admin/knowledge/sources/records/${r.id}`, {
        method: "POST",
        body: { action, note: note || null, ...(ps ? { public_summary: ps } : {}) },
      });
      reload();
    } catch (e) {
      setError((e as Error).message);
    }
  }

  async function fetchNow() {
    if (!drug.trim()) return;
    setError(null);
    setFetching(true);
    try {
      await api(`/admin/knowledge/sources/fetch/${drug.trim().toLowerCase()}`, { method: "POST", body: {} });
      setStatus("new");
      reload();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setFetching(false);
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end gap-3">
        <label className="block">
          <span className="label">Medicine (slug)</span>
          <input className="input w-48" value={drug} onChange={(e) => setDrug(e.target.value)} placeholder="e.g. metformin" />
        </label>
        <label className="block">
          <span className="label">Source</span>
          <select className="input w-56" value={source} onChange={(e) => setSource(e.target.value)}>
            <option value="">All sources</option>
            {sources.data?.map((s) => <option key={s.key} value={s.key}>{s.name}</option>)}
          </select>
        </label>
        <div className="flex gap-1">
          {(["new", "accepted", "dismissed"] as const).map((s) => (
            <button key={s} onClick={() => setStatus(s)} aria-pressed={status === s}
              className={`rounded-full border px-3 py-1 text-sm ${status === s ? "border-brand-600 bg-brand-600 text-white" : "border-slate-300 bg-white"}`}>
              {titleCase(s)}
            </button>
          ))}
        </div>
        <button className="btn-outline py-1.5 text-sm" disabled={!drug.trim() || fetching} onClick={fetchNow}>
          <RefreshCw className={`size-4 ${fetching ? "animate-spin" : ""}`} aria-hidden /> Fetch sources again
        </button>
      </div>
      {error && <Alert>{error}</Alert>}
      {!data && !loadError && <Spinner />}
      {data?.length === 0 && <EmptyState>No records in this list.</EmptyState>}
      <ul className="space-y-3">
        {data?.map((r) => (
          <li key={r.id} className="card space-y-3 p-5">
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="font-semibold">{r.title}</h3>
              <span className="chip bg-slate-100 text-slate-700">{r.drug_name}</span>
              <span className="chip bg-brand-50 text-brand-700">{KIND_LABEL[r.kind] ?? r.kind}</span>
              <span className={`chip ${r.jurisdiction === "IN" ? "bg-emerald-50 text-emerald-700" : "bg-slate-100 text-slate-700"}`}>
                {r.jurisdiction === "IN" ? "India" : r.jurisdiction === "US" ? "United States" : "International"}
              </span>
              {r.reviewer_only && <span className="chip bg-amber-50 text-amber-800">Reviewer only, never public</span>}
            </div>
            <p className="text-xs text-slate-500">
              {r.source_name} · fetched {new Date(r.fetched_at).toLocaleDateString()} · content changed {new Date(r.changed_at).toLocaleDateString()}
              {r.url && (
                <a href={r.url} target="_blank" rel="noopener noreferrer" className="ml-2 inline-flex items-center gap-1 text-brand-700 hover:underline">
                  Open source <ExternalLink className="size-3" aria-hidden />
                </a>
              )}
            </p>
            {r.review_note && <p className="text-xs text-slate-600">Note: {r.review_note}</p>}
            <RecordData r={r} />
            {r.jurisdiction === "IN" && (
              <div className="grid gap-2 sm:grid-cols-2">
                {(["en", "hi"] as const).map((l) => (
                  <label key={l} className="block">
                    <span className="label">Patient wording ({l === "en" ? "English" : "Hindi"}), in your own words</span>
                    <textarea className="input text-sm" rows={2} maxLength={600}
                      defaultValue={r.public_summary?.[l] ?? ""}
                      onChange={(e) => setSummaries({ ...summaries, [r.id]: { ...summaries[r.id], [l]: e.target.value } })} />
                  </label>
                ))}
              </div>
            )}
            <input className="input text-sm" value={notes[r.id] ?? ""} maxLength={1000}
              onChange={(e) => setNotes({ ...notes, [r.id]: e.target.value })}
              placeholder="What you checked, e.g. Matches the current label and our own wording" aria-label={`Review note for ${r.title}`} />
            <div className="flex flex-wrap gap-2">
              {r.status !== "accepted" && <button className="btn-primary py-1.5 text-sm" onClick={() => decide(r, "accept")}>Accept</button>}
              {r.status !== "dismissed" && <button className="btn-outline py-1.5 text-sm" onClick={() => decide(r, "dismiss")}>Dismiss</button>}
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** A readable view of what the source said. Long label sections are folded. */
function RecordData({ r }: { r: SourceRecord }) {
  const d = r.data as Record<string, unknown>;
  if (r.kind === "adverse_event_summary") {
    const terms = (d.top_reported_reactions as { term: string; reports: number }[]) ?? [];
    return (
      <div className="text-sm">
        <p className="mb-1 text-amber-800">{String(d.caveat)}</p>
        <p className="text-slate-700">{terms.map((x) => `${x.term.toLowerCase()} (${x.reports})`).join(", ")}</p>
      </div>
    );
  }
  if (r.kind === "label") {
    const sections = (d.sections as Record<string, string>) ?? {};
    return (
      <div className="space-y-1 text-sm">
        <p className="text-slate-600">
          {(d.brand_name as string[])?.join(", ")} · {(d.manufacturer_name as string[])?.join(", ")} · {(d.route as string[])?.join(", ")}
          {" "}· label {String(d.effective_time ?? "")}
        </p>
        {Object.entries(sections).map(([k, v]) => (
          <details key={k} className="rounded-lg bg-slate-50 px-3 py-1.5">
            <summary className="cursor-pointer font-medium">{titleCase(k.replaceAll("_", " "))}</summary>
            <p className="mt-1 whitespace-pre-line text-slate-700">{v}</p>
          </details>
        ))}
      </div>
    );
  }
  return (
    <details className="rounded-lg bg-slate-50 px-3 py-1.5 text-sm">
      <summary className="cursor-pointer font-medium">Data</summary>
      <pre className="mt-1 max-h-80 overflow-auto whitespace-pre-wrap text-xs text-slate-700">{JSON.stringify(d, null, 2)}</pre>
    </details>
  );
}

function Codes() {
  const [status, setStatus] = useState<SourceCode["status"]>("suggested");
  const { data, error: loadError, reload } = useApi<SourceCode[]>("/admin/knowledge/sources/codes", { status });
  const [actionError, setError] = useState<string | null>(null);
  const error = actionError ?? loadError;

  async function decide(c: SourceCode, action: "verify" | "reject") {
    setError(null);
    try {
      await api(`/admin/knowledge/sources/codes/${c.id}`, { method: "POST", body: { action } });
      reload();
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex gap-1">
        {(["suggested", "verified", "rejected"] as const).map((s) => (
          <button key={s} onClick={() => setStatus(s)} aria-pressed={status === s}
            className={`rounded-full border px-3 py-1 text-sm ${status === s ? "border-brand-600 bg-brand-600 text-white" : "border-slate-300 bg-white"}`}>
            {titleCase(s)}
          </button>
        ))}
      </div>
      {error && <Alert>{error}</Alert>}
      {!data && !loadError && <Spinner />}
      {data?.length === 0 && <EmptyState>No codes in this list.</EmptyState>}
      {data && data.length > 0 && (
        <div className="overflow-x-auto rounded-[var(--radius-card)] border border-slate-200 bg-white">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500">
              <tr><th className="p-3">Medicine</th><th className="p-3">System</th><th className="p-3">Code</th><th className="p-3">Name in source</th><th className="p-3" /></tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {data.map((c) => (
                <tr key={c.id}>
                  <td className="p-3 font-medium">{c.drug_name}</td>
                  <td className="p-3">{CODE_SYSTEM_NAMES[c.system] ?? c.system}</td>
                  <td className="p-3 font-mono">{c.code}</td>
                  <td className="p-3 text-slate-600">{c.display}</td>
                  <td className="space-x-2 whitespace-nowrap p-3 text-right">
                    {c.status !== "verified" && <button className="btn-primary py-1 text-xs" onClick={() => decide(c, "verify")}>Verify</button>}
                    {c.status !== "rejected" && <button className="btn-outline py-1 text-xs" onClick={() => decide(c, "reject")}>Reject</button>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function Sources() {
  const { data, error, reload } = useApi<SourceInfo[]>("/admin/knowledge/sources");
  if (error) return <Alert onRetry={reload}>{error}</Alert>;
  if (!data) return <Spinner />;
  return (
    <ul className="space-y-3">
      {data.map((s) => (
        <li key={s.key} className="card space-y-2 p-5 text-sm">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-base font-semibold">{s.name}</h3>
            <span className="chip bg-slate-100 text-slate-700">{s.jurisdiction}</span>
            <span className={`chip ${s.reuse === "licence" && !s.licence_held ? "bg-red-50 text-red-700" : s.reuse === "show" ? "bg-emerald-50 text-emerald-700" : "bg-amber-50 text-amber-800"}`}>
              {REUSE_LABEL[s.reuse]}
            </span>
            <span className="text-xs text-slate-500">{s.records} records{s.last_fetched ? ` · last fetched ${new Date(s.last_fetched).toLocaleString()}` : ""}</span>
          </div>
          <p className="text-slate-600">{s.publisher}</p>
          <p><span className="font-medium">Licence:</span> {s.licence}</p>
          <p><span className="font-medium">Commercial use:</span> {s.commercial_use}</p>
          <p><span className="font-medium">Rate limit:</span> {s.rate_limit}</p>
          <p className="text-slate-700">{s.notes}</p>
          {s.blocked_reason && <p className="text-amber-800">{s.blocked_reason}</p>}
          <p className="text-xs text-slate-500">
            Terms checked {s.terms_checked_on} ·{" "}
            <a href={s.terms_url} target="_blank" rel="noopener noreferrer" className="text-brand-700 hover:underline">terms</a> ·{" "}
            <a href={s.homepage} target="_blank" rel="noopener noreferrer" className="text-brand-700 hover:underline">site</a>
          </p>
        </li>
      ))}
    </ul>
  );
}
