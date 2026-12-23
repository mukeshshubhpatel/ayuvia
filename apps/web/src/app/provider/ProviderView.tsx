"use client";

import { Phone } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Alert, EmptyState, PageHeader, Spinner, StatusBadge } from "@/components/ui";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { fmtDateTime, fmtTime, istDay } from "@/lib/format";
import { type MsgKey, useI18n } from "@/lib/i18n";
import type { Appointment, DoctorDetail, Slot } from "@/lib/types";
import { useApi } from "@/lib/useApi";

const ACTIONS: Record<string, { to: string; label: string; style: string }[]> = {
  requested: [
    { to: "confirmed", label: "Confirm", style: "btn-primary" },
    { to: "cancelled", label: "Decline", style: "btn-outline" },
  ],
  rescheduled: [
    { to: "confirmed", label: "Confirm new time", style: "btn-primary" },
    { to: "cancelled", label: "Decline", style: "btn-outline" },
  ],
  confirmed: [
    { to: "completed", label: "Mark completed", style: "btn-navy" },
    { to: "no_show", label: "No-show", style: "btn-outline" },
    { to: "cancelled", label: "Cancel", style: "btn-outline" },
  ],
};

export function ProviderView() {
  const { hasRole } = useAuth();
  return (
    <>
      <PageHeader title="Provider portal" subtitle="Review appointment requests and manage your availability." />
      <div className="container-page grid gap-8 py-8 lg:grid-cols-[1fr_340px]">
        <Requests />
        {hasRole("doctor") && <DoctorPanel />}
      </div>
    </>
  );
}

function Requests() {
  const { t, lang } = useI18n();
  const [filter, setFilter] = useState("requested");
  const { data: items, error: loadError, reload: load } = useApi<Appointment[]>("/appointments/provider", { status: filter || undefined });
  const [actionError, setActionError] = useState<string | null>(null);
  const error = actionError ?? loadError;

  async function act(a: Appointment, to: string) {
    let note: string | null = null;
    if (to === "cancelled") {
      note = window.prompt("Reason shown to the patient (optional):") ?? null;
    }
    try {
      setActionError(null);
      await api(`/appointments/${a.id}/status`, { method: "POST", body: { status: to, note } });
      load();
    } catch (e) {
      setActionError((e as Error).message);
    }
  }

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap gap-2">
        {[["requested", "New requests"], ["rescheduled", "Rescheduled"], ["confirmed", "Confirmed"], ["", "All upcoming"]].map(([v, label]) => (
          <button key={v} onClick={() => setFilter(v)} aria-pressed={filter === v}
            className={`rounded-full border px-4 py-1.5 text-sm font-medium ${filter === v ? "border-brand-600 bg-brand-600 text-white" : "border-slate-300 bg-white"}`}>
            {label}
          </button>
        ))}
      </div>
      {error && <Alert onRetry={load}>{error}</Alert>}
      {!items && !error && <Spinner />}
      {items?.length === 0 && <EmptyState>Nothing here right now.</EmptyState>}
      <ul className="space-y-3">
        {items?.map((a) => (
          <li key={a.id} className="card space-y-3 p-5">
            <div className="flex flex-wrap items-center gap-2">
              <p className="font-semibold">{fmtDateTime(a.start_at, lang)}</p>
              <StatusBadge status={a.status} label={t(`status.${a.status}` as MsgKey)} />
              <span className="chip bg-slate-100 text-slate-700">{a.appointment_type === "online" ? t("common.online") : t("common.inPerson")}</span>
            </div>
            <div className="text-sm">
              <p><strong>{a.patient_name}</strong>{" "}
                {a.patient_phone && (
                  <a href={`tel:${a.patient_phone}`} className="ml-2 inline-flex items-center gap-1 text-brand-700 hover:underline">
                    <Phone className="size-3.5" aria-hidden />{a.patient_phone}
                  </a>
                )}
              </p>
              <p className="text-slate-600">{a.doctor.name}{a.hospital ? ` · ${a.hospital.name}` : ""}</p>
              {a.reason && <p className="mt-1 rounded-lg bg-slate-50 p-2 text-slate-700">Reason: {a.reason}</p>}
            </div>
            {ACTIONS[a.status] && (
              <div className="flex flex-wrap gap-2">
                {ACTIONS[a.status].map((x) => (
                  <button key={x.to} className={`${x.style} py-1.5 text-sm`} onClick={() => act(a, x.to)}>{x.label}</button>
                ))}
              </div>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}

function DoctorPanel() {
  const { lang } = useI18n();
  const [doc, setDoc] = useState<DoctorDetail | null>(null);
  const [slots, setSlots] = useState<Slot[]>([]);
  const [form, setForm] = useState({ date: "", time: "10:00", duration: 30, count: 4, type: "in_person" });
  const [msg, setMsg] = useState<{ kind: "error" | "success"; text: string } | null>(null);
  const [notDoctor, setNotDoctor] = useState(false);

  const load = useCallback(() => {
    api<DoctorDetail>("/doctors/me").then(setDoc).catch(() => setNotDoctor(true));
    api<Slot[]>("/doctors/me/slots", { query: { days: 7 } }).then(setSlots).catch(() => {});
  }, []);
  useEffect(load, [load]);

  async function addSlots(e: React.FormEvent) {
    e.preventDefault();
    setMsg(null);
    try {
      const start = new Date(`${form.date}T${form.time}:00+05:30`).toISOString();
      const created = await api<Slot[]>("/doctors/me/slots", {
        method: "POST",
        body: { start_at: start, duration_minutes: form.duration, count: form.count, consultation_type: form.type,
          hospital_id: form.type === "in_person" ? doc?.hospitals[0]?.id ?? null : null },
      });
      setMsg({ kind: "success", text: `Added ${created.length} slots.` });
      load();
    } catch (err) {
      setMsg({ kind: "error", text: (err as Error).message });
    }
  }

  if (notDoctor) return null;
  if (!doc) return <Spinner />;

  const byDay = new Map<string, Slot[]>();
  for (const s of slots) byDay.set(istDay(s.start_at), [...(byDay.get(istDay(s.start_at)) ?? []), s]);

  return (
    <aside className="space-y-4">
      <section className="card p-5">
        <h2 className="font-semibold">{doc.full_name}</h2>
        <p className="mt-1 text-sm">Verification: <StatusBadge status={doc.verification_status} /></p>
      </section>

      {doc.verification_status === "verified" && (
        <form onSubmit={addSlots} className="card space-y-3 p-5">
          <h2 className="font-semibold">Add availability</h2>
          <div className="grid grid-cols-2 gap-2">
            <label className="col-span-2 text-sm">Date<input type="date" required className="input mt-1" value={form.date} onChange={(e) => setForm({ ...form, date: e.target.value })} /></label>
            <label className="text-sm">Start (IST)<input type="time" required className="input mt-1" value={form.time} onChange={(e) => setForm({ ...form, time: e.target.value })} /></label>
            <label className="text-sm">Minutes each<input type="number" min={5} max={120} className="input mt-1" value={form.duration} onChange={(e) => setForm({ ...form, duration: +e.target.value })} /></label>
            <label className="text-sm">How many<input type="number" min={1} max={48} className="input mt-1" value={form.count} onChange={(e) => setForm({ ...form, count: +e.target.value })} /></label>
            <label className="text-sm">Type
              <select className="input mt-1" value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })}>
                <option value="in_person">In person</option>
                <option value="online">Online</option>
              </select>
            </label>
          </div>
          {msg && <Alert kind={msg.kind}>{msg.text}</Alert>}
          <button className="btn-primary w-full">Add slots</button>
        </form>
      )}

      <section className="card p-5">
        <h2 className="mb-3 font-semibold">Next 7 days</h2>
        {byDay.size === 0 && <p className="text-sm text-slate-600">No slots.</p>}
        <ul className="space-y-3 text-sm">
          {[...byDay.entries()].map(([day, list]) => (
            <li key={day}>
              <p className="font-medium">{day}</p>
              <p className="mt-1 flex flex-wrap gap-1">
                {list.map((s) => (
                  <span key={s.id} className={`chip ${s.status === "available" ? "bg-brand-50 text-brand-700" : "bg-amber-50 text-amber-800"}`}>
                    {fmtTime(s.start_at, lang)}
                  </span>
                ))}
              </p>
            </li>
          ))}
        </ul>
      </section>
    </aside>
  );
}
