"use client";

import { CheckCircle2, Video } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useMemo, useRef, useState } from "react";
import { Alert, Spinner } from "@/components/ui";
import { api, ApiError, newIdempotencyKey } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { fmtDateTime, fmtDayLabel, fmtTime, istDay } from "@/lib/format";
import { useI18n } from "@/lib/i18n";
import type { Appointment, DoctorDetail, Slot } from "@/lib/types";
import { useApi } from "@/lib/useApi";

export function BookingWidget({ doctor }: { doctor: DoctorDetail }) {
  const { t, lang } = useI18n();
  const { user, ready } = useAuth();
  const pathname = usePathname();

  const types = [doctor.offers_in_person && "in_person", doctor.offers_online && "online"].filter(Boolean) as Slot["consultation_type"][];
  const [type, setType] = useState<Slot["consultation_type"]>(types[0] ?? "in_person");
  const { data: slots, error: slotsError, reload: loadSlots } = useApi<Slot[]>(`/doctors/${doctor.id}/slots`, { days: 14, consultation_type: type });
  const [pickedDay, setDay] = useState<string | null>(null);
  const [slotId, setSlotId] = useState<string | null>(null);
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [booked, setBooked] = useState<Appointment | null>(null);
  // One key per chosen slot, so a retry after a network error cannot create a second booking.
  const keyRef = useRef<{ slot: string; key: string } | null>(null);

  const days = useMemo(() => {
    const map = new Map<string, Slot[]>();
    for (const s of slots ?? []) {
      const d = istDay(s.start_at);
      map.set(d, [...(map.get(d) ?? []), s]);
    }
    return map;
  }, [slots]);
  // Keep the user's chosen day if it still has times; otherwise show the first day with times.
  const day = pickedDay && days.has(pickedDay) ? pickedDay : (days.keys().next().value ?? null);

  async function book() {
    if (!slotId) return;
    if (keyRef.current?.slot !== slotId) keyRef.current = { slot: slotId, key: newIdempotencyKey() };
    setBusy(true);
    setError(null);
    try {
      const appt = await api<Appointment>("/appointments", {
        method: "POST",
        body: { slot_id: slotId, reason: reason.trim() || null },
        headers: { "Idempotency-Key": keyRef.current.key },
      });
      setBooked(appt);
    } catch (e) {
      setError((e as Error).message);
      if (e instanceof ApiError && e.status === 409) {
        setSlotId(null);
        loadSlots();
      }
    } finally {
      setBusy(false);
    }
  }

  if (booked) {
    return (
      <div className="card space-y-4 p-6 text-center">
        <CheckCircle2 className="mx-auto size-12 text-emerald-600" aria-hidden />
        <h2 className="text-xl font-bold">{t("book.requested")}</h2>
        <p className="text-slate-600">
          {booked.doctor.name} · <strong className="text-navy-800">{fmtDateTime(booked.start_at, lang)}</strong>
        </p>
        <p className="text-sm text-slate-600">{t("book.requestedBody")}</p>
        <Link href="/account" className="btn-primary w-full">{t("account.appointments")}</Link>
      </div>
    );
  }

  return (
    <div className="card sticky top-28 space-y-5 p-6">
      <h2 className="text-lg font-bold">{t("book.title")}</h2>

      {types.length > 1 && (
        <fieldset>
          <legend className="label">{t("book.type")}</legend>
          <div className="grid grid-cols-2 gap-2">
            {types.map((ty) => (
              <button key={ty} type="button" onClick={() => { setType(ty); setSlotId(null); }} aria-pressed={type === ty}
                className={`flex items-center justify-center gap-1.5 rounded-xl border px-3 py-2 text-sm font-medium transition ${
                  type === ty ? "border-brand-600 bg-brand-50 text-brand-700" : "border-slate-300 hover:border-brand-600"
                }`}>
                {ty === "online" && <Video className="size-4" aria-hidden />}
                {ty === "online" ? t("common.online") : t("common.inPerson")}
              </button>
            ))}
          </div>
        </fieldset>
      )}

      {!slots && !slotsError && <Spinner />}
      {slotsError && <Alert onRetry={loadSlots}>{slotsError}</Alert>}
      {slots && slots.length === 0 && <p className="text-sm text-slate-600">{t("doctor.noSlots")}</p>}

      {slots && slots.length > 0 && (
        <>
          <fieldset>
            <legend className="label">{t("book.date")}</legend>
            <div className="-mx-1 flex gap-2 overflow-x-auto px-1 pb-1">
              {[...days.keys()].map((d) => {
                const { weekday, date } = fmtDayLabel(d, lang);
                return (
                  <button key={d} type="button" onClick={() => { setDay(d); setSlotId(null); }} aria-pressed={day === d}
                    className={`flex min-w-16 flex-col items-center rounded-xl border px-3 py-2 text-sm transition ${
                      day === d ? "border-brand-600 bg-brand-600 text-white" : "border-slate-300 hover:border-brand-600"
                    }`}>
                    <span className="text-xs opacity-80">{weekday}</span>
                    <span className="font-semibold">{date}</span>
                  </button>
                );
              })}
            </div>
          </fieldset>

          <fieldset>
            <legend className="label">{t("book.time")}</legend>
            {day && days.get(day)?.length ? (
              <div className="grid grid-cols-3 gap-2">
                {days.get(day)!.map((s) => (
                  <button key={s.id} type="button" onClick={() => setSlotId(s.id)} aria-pressed={slotId === s.id}
                    className={`rounded-lg border px-2 py-2 text-sm font-medium transition ${
                      slotId === s.id ? "border-brand-600 bg-brand-600 text-white" : "border-slate-300 hover:border-brand-600"
                    }`}>
                    {fmtTime(s.start_at, lang)}
                  </button>
                ))}
              </div>
            ) : (
              <p className="text-sm text-slate-600">{t("book.noTimes")}</p>
            )}
          </fieldset>

          <div>
            <label className="label" htmlFor="reason">{t("book.reason")}</label>
            <textarea id="reason" className="input min-h-20" maxLength={500} value={reason} onChange={(e) => setReason(e.target.value)} />
            <p className="mt-1 text-xs text-slate-500">{t("book.reasonHint")}</p>
          </div>
        </>
      )}

      {error && <Alert>{error}</Alert>}

      {ready && !user ? (
        <Link href={`/login?next=${encodeURIComponent(pathname + "#book")}`} className="btn-primary w-full">
          {t("book.signInToBook")}
        </Link>
      ) : (
        <button className="btn-primary w-full" disabled={!slotId || busy} onClick={book}>
          {busy ? t("common.loading") : t("book.confirm")}
        </button>
      )}
      <p className="text-xs text-slate-500">{t("book.manualNote")}</p>
    </div>
  );
}
