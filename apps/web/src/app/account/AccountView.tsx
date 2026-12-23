"use client";

import { CalendarDays, Hospital, MapPin, ShieldCheck, UserRound, Video } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Alert, EmptyState, PageHeader, Spinner, StatusBadge } from "@/components/ui";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { fmtDateTime } from "@/lib/format";
import { type MsgKey, useI18n } from "@/lib/i18n";
import type { Appointment, PatientProfile } from "@/lib/types";
import { useApi } from "@/lib/useApi";

type Tab = "appointments" | "profile" | "privacy";

export function AccountView() {
  const { t } = useI18n();
  const { user } = useAuth();
  const [tab, setTab] = useState<Tab>("appointments");

  const tabs: { id: Tab; label: string; icon: typeof CalendarDays }[] = [
    { id: "appointments", label: t("account.appointments"), icon: CalendarDays },
    { id: "profile", label: t("account.profile"), icon: UserRound },
    { id: "privacy", label: t("account.privacy"), icon: ShieldCheck },
  ];

  return (
    <>
      <PageHeader title={`${t("account.title")}`} subtitle={user?.full_name}>
        <div className="mt-6 flex gap-1 overflow-x-auto" role="tablist">
          {tabs.map(({ id, label, icon: Icon }) => (
            <button key={id} role="tab" aria-selected={tab === id} onClick={() => setTab(id)}
              className={`flex shrink-0 items-center gap-2 rounded-xl px-4 py-2 text-sm font-semibold transition ${
                tab === id ? "bg-white text-brand-700 shadow-sm" : "text-navy-700 hover:bg-white/60"
              }`}>
              <Icon className="size-4" aria-hidden /> {label}
            </button>
          ))}
        </div>
      </PageHeader>
      <div className="container-page py-8">
        {tab === "appointments" && <Appointments />}
        {tab === "profile" && <Profile />}
        {tab === "privacy" && <Privacy />}
      </div>
    </>
  );
}

function Appointments() {
  const { t, lang } = useI18n();
  const [when, setWhen] = useState<"upcoming" | "past">("upcoming");
  const { data: items, error: loadError, reload: load } = useApi<Appointment[]>("/appointments/me", { when });
  const [actionError, setActionError] = useState<string | null>(null);
  const error = actionError ?? loadError;

  async function cancel(a: Appointment) {
    if (!window.confirm(t("account.cancelConfirm"))) return;
    try {
      setActionError(null);
      await api(`/appointments/${a.id}/cancel`, { method: "POST", body: {} });
      load();
    } catch (e) {
      setActionError((e as Error).message);
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex gap-2">
        {(["upcoming", "past"] as const).map((w) => (
          <button key={w} onClick={() => setWhen(w)} aria-pressed={when === w}
            className={`rounded-full border px-4 py-1.5 text-sm font-medium ${when === w ? "border-brand-600 bg-brand-600 text-white" : "border-slate-300 bg-white"}`}>
            {t(w === "upcoming" ? "account.upcoming" : "account.past")}
          </button>
        ))}
      </div>
      {error && <Alert onRetry={load}>{error}</Alert>}
      {!items && !error && <Spinner />}
      {items?.length === 0 && (
        <EmptyState action={<Link href="/doctors" className="btn-primary">{t("account.findDoctor")}</Link>}>{t("account.none")}</EmptyState>
      )}
      <ul className="space-y-3">
        {items?.map((a) => (
          <li key={a.id} className="card flex flex-col gap-4 p-5 sm:flex-row sm:items-center">
            <div className="grid size-14 shrink-0 place-items-center rounded-2xl bg-brand-50 text-brand-700">
              {a.appointment_type === "online" ? <Video className="size-6" aria-hidden /> : <CalendarDays className="size-6" aria-hidden />}
            </div>
            <div className="min-w-0 flex-1 space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <p className="font-semibold">{fmtDateTime(a.start_at, lang)}</p>
                <StatusBadge status={a.status} label={t(`status.${a.status}` as MsgKey)} />
              </div>
              <p className="text-sm">
                <Link href={`/doctors/${a.doctor.id}`} className="font-medium hover:text-brand-700">{a.doctor.name}</Link>
                <span className="text-slate-600"> · {a.doctor_specialties.join(", ")}</span>
              </p>
              {a.hospital ? (
                <p className="flex items-center gap-1 text-sm text-slate-600">
                  <Hospital className="size-3.5" aria-hidden /> {a.hospital.name}
                  {a.hospital_address && <><MapPin className="ml-2 size-3.5" aria-hidden /> {a.hospital_address}</>}
                </p>
              ) : (
                <p className="text-sm text-slate-600">{t("common.online")}</p>
              )}
              {a.status_note && <p className="text-sm italic text-slate-600">“{a.status_note}”</p>}
            </div>
            {["requested", "confirmed", "rescheduled"].includes(a.status) && when === "upcoming" && (
              <button className="btn-outline text-red-700 hover:border-red-600 hover:text-red-700" onClick={() => cancel(a)}>
                {t("account.cancel")}
              </button>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}

function Profile() {
  const { t, setLang } = useI18n();
  const { refresh } = useAuth();
  const [p, setP] = useState<PatientProfile | null>(null);
  const [form, setForm] = useState({ full_name: "", date_of_birth: "", gender: "", city: "", state: "", preferred_language: "en", ec_name: "", ec_phone: "" });
  const [msg, setMsg] = useState<{ kind: "error" | "success"; text: string } | null>(null);

  useEffect(() => {
    api<PatientProfile>("/patients/me").then((res) => {
      setP(res);
      setForm({
        full_name: res.user.full_name, date_of_birth: res.date_of_birth ?? "", gender: res.gender ?? "", city: res.city ?? "",
        state: res.state ?? "", preferred_language: res.user.preferred_language,
        ec_name: res.emergency_contact?.name ?? "", ec_phone: res.emergency_contact?.phone ?? "",
      });
    }).catch((e) => setMsg({ kind: "error", text: e.message }));
  }, []);

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setMsg(null);
    try {
      await api("/patients/me", {
        method: "PATCH",
        body: {
          full_name: form.full_name, preferred_language: form.preferred_language,
          date_of_birth: form.date_of_birth || null, gender: form.gender || null, city: form.city || null, state: form.state || null,
          emergency_contact: form.ec_name && form.ec_phone ? { name: form.ec_name, phone: form.ec_phone } : null,
        },
      });
      setLang(form.preferred_language as "en" | "hi");
      await refresh();
      setMsg({ kind: "success", text: t("account.saved") });
    } catch (err) {
      setMsg({ kind: "error", text: (err as Error).message });
    }
  }

  if (!p && !msg) return <Spinner />;
  const field = (k: keyof typeof form, label: string, type = "text") => (
    <div>
      <label className="label" htmlFor={k}>{label}</label>
      <input id={k} type={type} className="input" value={form[k]} onChange={(e) => setForm({ ...form, [k]: e.target.value })} />
    </div>
  );

  return (
    <form onSubmit={save} className="card max-w-2xl space-y-5 p-6">
      {field("full_name", t("auth.fullName"))}
      <div className="grid gap-4 sm:grid-cols-2">
        {field("date_of_birth", t("account.dob"), "date")}
        {field("gender", t("account.gender"))}
        {field("city", t("search.city"))}
        {field("state", t("account.state"))}
      </div>
      <div>
        <label className="label" htmlFor="pl">{t("auth.language")}</label>
        <select id="pl" className="input" value={form.preferred_language} onChange={(e) => setForm({ ...form, preferred_language: e.target.value })}>
          <option value="en">English</option>
          <option value="hi">हिंदी</option>
        </select>
      </div>
      <fieldset className="grid gap-4 rounded-xl border border-slate-200 p-4 sm:grid-cols-2">
        <legend className="px-1 text-sm font-semibold">Emergency contact (optional)</legend>
        {field("ec_name", t("auth.fullName"))}
        {field("ec_phone", t("auth.mobile"), "tel")}
      </fieldset>
      {msg && <Alert kind={msg.kind}>{msg.text}</Alert>}
      <button className="btn-primary">{t("account.save")}</button>
    </form>
  );
}

function Privacy() {
  const { t } = useI18n();
  const { refresh, user } = useAuth();
  const [consents, setConsents] = useState<{ purpose: string; status: string }[]>([]);
  const [msg, setMsg] = useState<{ kind: "error" | "success" | "info"; text: string } | null>(null);

  const load = useCallback(() => {
    api<{ purpose: string; status: string }[]>("/patients/me/consents").then(setConsents).catch(() => {});
  }, []);
  useEffect(load, [load]);

  // Rows come newest first, so the first match is the current decision.
  const current = (purpose: string) => consents.find((c) => c.purpose === purpose)?.status === "granted";

  async function toggle(purpose: string, granted: boolean) {
    await api("/patients/me/consents", { method: "POST", body: { purpose, status: granted ? "granted" : "withdrawn" } });
    load();
  }

  async function requestDeletion() {
    if (!window.confirm(t("account.deleteConfirm"))) return;
    try {
      const res = await api<{ message: string }>("/patients/me/deletion-request", { method: "POST" });
      setMsg({ kind: "info", text: res.message });
      refresh();
    } catch (e) {
      setMsg({ kind: "error", text: (e as Error).message });
    }
  }

  return (
    <div className="max-w-2xl space-y-6">
      <section className="card divide-y divide-slate-100">
        {[["appointment_reminders", t("account.reminders")], ["health_tips", t("account.tips")]].map(([purpose, label]) => (
          <label key={purpose} className="flex cursor-pointer items-center justify-between gap-4 p-5">
            <span className="font-medium">{label}</span>
            <input type="checkbox" className="size-5 accent-brand-600" checked={current(purpose)}
              onChange={(e) => toggle(purpose, e.target.checked)} />
          </label>
        ))}
      </section>
      <section className="card space-y-3 border-red-100 p-6">
        <h2 className="font-semibold text-red-800">{t("account.delete")}</h2>
        <p className="text-sm text-slate-600">{t("account.deleteBody")}</p>
        {msg && <Alert kind={msg.kind}>{msg.text}</Alert>}
        <button className="btn-outline text-red-700 hover:border-red-600 hover:text-red-700" onClick={requestDeletion}
          disabled={user?.status === "deletion_requested"}>
          {t("account.delete")}
        </button>
      </section>
    </div>
  );
}
