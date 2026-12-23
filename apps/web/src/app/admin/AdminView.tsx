"use client";

import { CheckCircle2, ShieldAlert } from "lucide-react";
import { useEffect, useState } from "react";
import { Alert, EmptyState, PageHeader, Spinner, StatusBadge } from "@/components/ui";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { fmtDateTime, titleCase } from "@/lib/format";
import type { DoctorDetail, HospitalCard, Page } from "@/lib/types";
import { useApi } from "@/lib/useApi";
import { KnowledgeReview } from "./KnowledgeReview";

type Tab = "overview" | "doctors" | "hospitals" | "articles" | "knowledge" | "users" | "audit";

interface Dashboard {
  users_total: number;
  patients_total: number;
  doctors_by_status: Record<string, number>;
  hospitals_by_status: Record<string, number>;
  appointments_by_status: Record<string, number>;
  appointments_last_7_days: number;
  articles_by_status: Record<string, number>;
  deletion_requests: number;
  audit_chain_intact: boolean;
}

export function AdminView() {
  const { hasRole } = useAuth();
  const isAdmin = hasRole("platform_admin");
  const tabs: [Tab, string][] = isAdmin
    ? [["overview", "Overview"], ["doctors", "Doctor verification"], ["hospitals", "Hospital verification"],
       ["articles", "Content review"], ["knowledge", "Medical knowledge"], ["users", "Users"], ["audit", "Audit log"]]
    : [["articles", "Content review"], ["knowledge", "Medical knowledge"]];
  const [tab, setTab] = useState<Tab>(tabs[0][0]);

  return (
    <>
      <PageHeader title="Administration" subtitle="Every action on this page is recorded in the audit log.">
        <div className="mt-6 flex gap-1 overflow-x-auto" role="tablist">
          {tabs.map(([id, label]) => (
            <button key={id} role="tab" aria-selected={tab === id} onClick={() => setTab(id)}
              className={`shrink-0 rounded-xl px-4 py-2 text-sm font-semibold transition ${tab === id ? "bg-white text-brand-700 shadow-sm" : "text-navy-700 hover:bg-white/60"}`}>
              {label}
            </button>
          ))}
        </div>
      </PageHeader>
      <div className="container-page py-8">
        {tab === "overview" && <Overview />}
        {tab === "doctors" && <VerificationQueue kind="doctors" />}
        {tab === "hospitals" && <VerificationQueue kind="hospitals" />}
        {tab === "articles" && <ArticleQueue />}
        {tab === "knowledge" && <KnowledgeReview />}
        {tab === "users" && <Users />}
        {tab === "audit" && <Audit />}
      </div>
    </>
  );
}

function Stat({ label, value, sub }: { label: string; value: number | string; sub?: string }) {
  return (
    <div className="card p-5">
      <p className="text-sm text-slate-600">{label}</p>
      <p className="mt-1 text-3xl font-bold tabular-nums">{value}</p>
      {sub && <p className="mt-1 text-xs text-slate-500">{sub}</p>}
    </div>
  );
}

function Overview() {
  const [d, setD] = useState<Dashboard | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    api<Dashboard>("/admin/dashboard").then(setD).catch((e) => setError(e.message));
  }, []);
  if (error) return <Alert>{error}</Alert>;
  if (!d) return <Spinner />;
  const fmt = (r: Record<string, number>) => Object.entries(r).map(([k, v]) => `${v} ${k.replace("_", " ")}`).join(" · ");
  return (
    <div className="space-y-6">
      <div className={`flex items-center gap-3 rounded-xl border p-4 text-sm ${d.audit_chain_intact ? "border-emerald-200 bg-emerald-50 text-emerald-800" : "border-red-200 bg-red-50 text-red-800"}`}>
        {d.audit_chain_intact ? <CheckCircle2 className="size-5" aria-hidden /> : <ShieldAlert className="size-5" aria-hidden />}
        {d.audit_chain_intact ? "Audit log integrity check passed." : "Audit log integrity check FAILED. Investigate immediately."}
      </div>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Users" value={d.users_total} sub={`${d.patients_total} with patient access`} />
        <Stat label="Pending doctors" value={d.doctors_by_status.pending ?? 0} sub={fmt(d.doctors_by_status)} />
        <Stat label="Pending hospitals" value={d.hospitals_by_status.pending ?? 0} sub={fmt(d.hospitals_by_status)} />
        <Stat label="Appointments (7 days)" value={d.appointments_last_7_days} sub={fmt(d.appointments_by_status)} />
        <Stat label="Articles in review" value={d.articles_by_status.in_review ?? 0} sub={fmt(d.articles_by_status)} />
        <Stat label="Deletion requests" value={d.deletion_requests} />
      </div>
    </div>
  );
}

function VerificationQueue({ kind }: { kind: "doctors" | "hospitals" }) {
  const [status, setStatus] = useState("pending");
  const q = useApi<Page<DoctorDetail | HospitalCard>>(`/admin/${kind}`, { status, page_size: 50 });
  const items = q.data?.items;
  const load = q.reload;
  const [evidence, setEvidence] = useState<Record<string, string>>({});
  const [actionError, setError] = useState<string | null>(null);
  const error = actionError ?? q.error;

  async function decide(id: string, decision: string) {
    setError(null);
    try {
      await api(`/admin/${kind}/${id}/verification`, { method: "POST", body: { decision, evidence: evidence[id] || null } });
      load();
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex gap-2">
        {["pending", "verified", "rejected", "suspended"].map((s) => (
          <button key={s} onClick={() => setStatus(s)} aria-pressed={status === s}
            className={`rounded-full border px-4 py-1.5 text-sm font-medium ${status === s ? "border-brand-600 bg-brand-600 text-white" : "border-slate-300 bg-white"}`}>
            {titleCase(s)}
          </button>
        ))}
      </div>
      {kind === "doctors" && status === "pending" && (
        <Alert kind="info">
          A registration number on its own is not proof. Look the doctor up in the National Medical Register / state council register and record what you checked before verifying.
        </Alert>
      )}
      {error && <Alert>{error}</Alert>}
      {!items && <Spinner />}
      {items?.length === 0 && <EmptyState>Queue is empty.</EmptyState>}
      <ul className="space-y-3">
        {items?.map((x) => {
          const isDoc = "full_name" in x;
          return (
            <li key={x.id} className="card space-y-3 p-5">
              <div className="flex flex-wrap items-center gap-2">
                <h3 className="font-semibold">{isDoc ? x.full_name : x.name}</h3>
                <StatusBadge status={x.verification_status} />
              </div>
              {isDoc ? (
                <dl className="grid gap-x-6 gap-y-1 text-sm sm:grid-cols-2">
                  <div><dt className="inline text-slate-500">Registration: </dt><dd className="inline font-mono">{x.registration_number}</dd></div>
                  <div><dt className="inline text-slate-500">Council: </dt><dd className="inline">{x.registration_council}</dd></div>
                  <div><dt className="inline text-slate-500">Qualification: </dt><dd className="inline">{x.qualification}</dd></div>
                  <div><dt className="inline text-slate-500">Specialty: </dt><dd className="inline">{x.specialties.map((s) => s.name).join(", ")}</dd></div>
                </dl>
              ) : (
                <p className="text-sm text-slate-600">{x.hospital_type} · {x.address}, {x.city}, {x.state}</p>
              )}
              <div className="flex flex-col gap-2 sm:flex-row">
                <input className="input flex-1 py-2 text-sm" placeholder="What did you check? e.g. NMC register lookup, 22 Dec 2026"
                  value={evidence[x.id] ?? ""} onChange={(e) => setEvidence({ ...evidence, [x.id]: e.target.value })} />
                {x.verification_status !== "verified" && <button className="btn-primary py-2 text-sm" onClick={() => decide(x.id, "verified")}>Verify</button>}
                {x.verification_status === "pending" && <button className="btn-outline py-2 text-sm" onClick={() => decide(x.id, "rejected")}>Reject</button>}
                {x.verification_status === "verified" && <button className="btn-outline py-2 text-sm text-red-700" onClick={() => decide(x.id, "suspended")}>Suspend</button>}
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

interface AdminArticle { id: string; slug: string; language: string; title: string; category: string; review_status: string; missing_sections: string[]; updated_at: string }

function ArticleQueue() {
  const [status, setStatus] = useState("in_review");
  const { data: items, error: loadError, reload: load } = useApi<AdminArticle[]>("/admin/articles", { status });
  const [actionError, setError] = useState<string | null>(null);
  const error = actionError ?? loadError;

  async function review(id: string, decision: string) {
    setError(null);
    try {
      await api(`/admin/articles/${id}/review`, { method: "POST", body: { decision } });
      load();
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex gap-2">
        {["in_review", "draft", "published", "archived"].map((s) => (
          <button key={s} onClick={() => setStatus(s)} aria-pressed={status === s}
            className={`rounded-full border px-4 py-1.5 text-sm font-medium ${status === s ? "border-brand-600 bg-brand-600 text-white" : "border-slate-300 bg-white"}`}>
            {titleCase(s)}
          </button>
        ))}
      </div>
      {error && <Alert>{error}</Alert>}
      {!items && <Spinner />}
      {items?.length === 0 && <EmptyState>Nothing in this list.</EmptyState>}
      <ul className="space-y-3">
        {items?.map((a) => (
          <li key={a.id} className="card space-y-2 p-5">
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="font-semibold">{a.title}</h3>
              <span className="chip bg-slate-100 text-slate-700">{a.language.toUpperCase()}</span>
              <span className="chip bg-brand-50 text-brand-700">{a.category}</span>
            </div>
            {a.missing_sections.length > 0 && (
              <p className="text-sm text-amber-800">Missing before it can be published: {a.missing_sections.map(titleCase).join(", ")}</p>
            )}
            <div className="flex flex-wrap gap-2">
              {a.review_status !== "published" && <button className="btn-primary py-1.5 text-sm" onClick={() => review(a.id, "publish")}>Approve &amp; publish</button>}
              {a.review_status !== "draft" && <button className="btn-outline py-1.5 text-sm" onClick={() => review(a.id, "return_to_draft")}>Return to author</button>}
              {a.review_status !== "archived" && <button className="btn-outline py-1.5 text-sm" onClick={() => review(a.id, "archive")}>Archive</button>}
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}

interface UserRow { id: string; full_name: string; phone_masked: string; roles: string[]; status: string; created_at: string }

function Users() {
  const [status, setStatus] = useState("");
  const q = useApi<Page<UserRow>>("/admin/users", { status, page_size: 50 });
  const data = q.data?.items;
  const load = q.reload;
  const [actionError, setError] = useState<string | null>(null);
  const error = actionError ?? q.error;

  async function setUserStatus(u: UserRow, to: "active" | "suspended") {
    const reason = window.prompt(`Reason for setting ${u.full_name} to ${to}:`);
    if (!reason) return;
    try {
      await api(`/admin/users/${u.id}/status`, { method: "POST", body: { status: to, reason } });
      load();
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex gap-2">
        {[["", "All"], ["active", "Active"], ["suspended", "Suspended"], ["deletion_requested", "Deletion requested"]].map(([v, l]) => (
          <button key={v} onClick={() => setStatus(v)} aria-pressed={status === v}
            className={`rounded-full border px-4 py-1.5 text-sm font-medium ${status === v ? "border-brand-600 bg-brand-600 text-white" : "border-slate-300 bg-white"}`}>{l}</button>
        ))}
      </div>
      {error && <Alert>{error}</Alert>}
      {!data && <Spinner />}
      {data && (
        <div className="card overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 text-slate-500">
              <tr><th className="p-3 font-medium">Name</th><th className="p-3 font-medium">Mobile</th><th className="p-3 font-medium">Roles</th><th className="p-3 font-medium">Status</th><th className="p-3 font-medium">Joined</th><th className="p-3" /></tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.map((u) => (
                <tr key={u.id}>
                  <td className="p-3 font-medium">{u.full_name}</td>
                  <td className="p-3 font-mono text-xs">{u.phone_masked}</td>
                  <td className="p-3">{u.roles.map(titleCase).join(", ")}</td>
                  <td className="p-3"><StatusBadge status={u.status === "active" ? "verified" : "suspended"} label={titleCase(u.status)} /></td>
                  <td className="p-3 text-slate-600">{fmtDateTime(u.created_at, "en")}</td>
                  <td className="p-3 text-right">
                    {u.status === "suspended"
                      ? <button className="text-brand-700 hover:underline" onClick={() => setUserStatus(u, "active")}>Reactivate</button>
                      : <button className="text-red-700 hover:underline" onClick={() => setUserStatus(u, "suspended")}>Suspend</button>}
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

interface AuditRow { seq: number; actor_id: string | null; action: string; resource_type: string; resource_id: string | null; details: Record<string, unknown> | null; created_at: string }

function Audit() {
  const [rows, setRows] = useState<AuditRow[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    api<AuditRow[]>("/admin/audit-logs", { query: { limit: 200 } }).then(setRows).catch((e) => setError(e.message));
  }, []);
  if (error) return <Alert>{error}</Alert>;
  if (!rows) return <Spinner />;
  return (
    <div className="card overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-slate-200 text-slate-500">
          <tr><th className="p-3 font-medium">#</th><th className="p-3 font-medium">When</th><th className="p-3 font-medium">Action</th><th className="p-3 font-medium">Resource</th><th className="p-3 font-medium">Actor</th><th className="p-3 font-medium">Details</th></tr>
        </thead>
        <tbody className="divide-y divide-slate-100 font-mono text-xs">
          {rows.map((r) => (
            <tr key={r.seq}>
              <td className="p-3">{r.seq}</td>
              <td className="whitespace-nowrap p-3">{fmtDateTime(r.created_at, "en")}</td>
              <td className="p-3 font-semibold">{r.action}</td>
              <td className="p-3">{r.resource_type}{r.resource_id ? ` ${r.resource_id.slice(0, 8)}…` : ""}</td>
              <td className="p-3">{r.actor_id ? `${r.actor_id.slice(0, 8)}…` : "system"}</td>
              <td className="p-3 text-slate-600">{r.details ? JSON.stringify(r.details) : ""}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
