"use client";

import {
  Activity, Baby, Bone, Brain, CalendarClock, Droplet, Ear, Eye, Flower2, HeartPulse, Hospital as HospitalIcon,
  Languages, MapPin, Navigation, Phone, Siren, Smile, Sparkles, Stethoscope, Video, Wind,
} from "lucide-react";
import Link from "next/link";
import { fmtDateTime, fmtInr, titleCase } from "@/lib/format";
import { languageName, useI18n } from "@/lib/i18n";
import type { DoctorCard as Doctor, HospitalCard as Hospital, Specialty } from "@/lib/types";
import { VerifiedBadge } from "./ui";

const ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  stethoscope: Stethoscope, heart: HeartPulse, brain: Brain, baby: Baby, droplet: Droplet, bone: Bone,
  sparkles: Sparkles, flower: Flower2, wind: Wind, smile: Smile, eye: Eye, ear: Ear,
};

export function SpecialtyIcon({ icon, className = "size-5" }: { icon: string | null; className?: string }) {
  const Icon = (icon && ICONS[icon]) || Activity;
  return <Icon className={className} aria-hidden />;
}

export function specialtyName(s: Pick<Specialty, "name" | "name_hi">, lang: string) {
  return lang === "hi" && s.name_hi ? s.name_hi : s.name;
}

function initials(name: string) {
  return name.replace(/^Dr\.?\s*/i, "").split(/\s+/).map((p) => p[0]).slice(0, 2).join("");
}

export function Avatar({ name, size = "md" }: { name: string; size?: "md" | "lg" }) {
  const cls = size === "lg" ? "size-20 text-2xl" : "size-14 text-lg";
  return (
    <div className={`${cls} grid shrink-0 place-items-center rounded-2xl bg-gradient-to-br from-brand-100 to-brand-200 font-bold text-brand-700`} aria-hidden>
      {initials(name)}
    </div>
  );
}

export function DoctorCardView({ d }: { d: Doctor }) {
  const { t, lang } = useI18n();
  return (
    <article className="card flex flex-col gap-4 p-5 sm:flex-row">
      <Avatar name={d.full_name} />
      <div className="min-w-0 flex-1 space-y-2">
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="text-lg font-semibold">
            <Link href={`/doctors/${d.id}`} className="hover:text-brand-700">{d.full_name}</Link>
          </h3>
          {d.verification_status === "verified" && <VerifiedBadge />}
        </div>
        <p className="text-sm text-slate-600">
          {d.specialties.map((s) => specialtyName(s, lang)).join(", ")} · {d.qualification}
        </p>
        <ul className="flex flex-wrap gap-x-4 gap-y-1 text-sm text-slate-600">
          {d.experience_years != null && <li>{d.experience_years} {t("doctor.years")}</li>}
          {d.hospitals[0] && (
            <li className="flex items-center gap-1"><HospitalIcon className="size-3.5" aria-hidden />{d.hospitals[0].name}</li>
          )}
          {d.city && <li className="flex items-center gap-1"><MapPin className="size-3.5" aria-hidden />{d.city}</li>}
          <li className="flex items-center gap-1">
            <Languages className="size-3.5" aria-hidden />
            {d.languages.map((l) => languageName(l, lang)).join(", ")}
          </li>
        </ul>
        <div className="flex flex-wrap gap-1.5">
          {d.offers_in_person && <span className="chip bg-brand-50 text-brand-700">{t("common.inPerson")}</span>}
          {d.offers_online && (
            <span className="chip bg-indigo-50 text-indigo-700"><Video className="size-3" aria-hidden />{t("common.online")}</span>
          )}
        </div>
      </div>
      <div className="flex shrink-0 flex-col justify-between gap-3 border-t border-slate-100 pt-3 sm:w-52 sm:border-l sm:border-t-0 sm:pl-5 sm:pt-0">
        <div className="space-y-1 text-sm">
          {d.consultation_fee_inr != null && (
            <p><span className="text-slate-500">{t("doctor.fee")}: </span><strong>{fmtInr(d.consultation_fee_inr, lang)}</strong></p>
          )}
          <p className="flex items-start gap-1.5 text-slate-600">
            <CalendarClock className="mt-0.5 size-4 shrink-0 text-brand-600" aria-hidden />
            {d.next_available_at ? (
              <span>{t("doctor.nextAvailable")}: <strong className="text-navy-800">{fmtDateTime(d.next_available_at, lang)}</strong></span>
            ) : (
              <span>{t("doctor.noSlots")}</span>
            )}
          </p>
        </div>
        <Link href={`/doctors/${d.id}#book`} className="btn-primary w-full">{t("doctor.book")}</Link>
      </div>
    </article>
  );
}

export function HospitalCardView({ h }: { h: Hospital }) {
  const { t, lang } = useI18n();
  return (
    <article className="card flex flex-col gap-4 p-5">
      <div className="flex items-start gap-4">
        <div className="grid size-14 shrink-0 place-items-center rounded-2xl bg-navy-800 text-white" aria-hidden>
          <HospitalIcon className="size-7" />
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-lg font-semibold">
              <Link href={`/hospitals/${h.id}`} className="hover:text-brand-700">{h.name}</Link>
            </h3>
            {h.verification_status === "verified" && <VerifiedBadge />}
          </div>
          <p className="mt-0.5 text-sm text-slate-600">
            {h.hospital_type ? titleCase(h.hospital_type) + " · " : ""}{h.address}, {h.city}, {h.state}
          </p>
        </div>
      </div>
      <div className="flex flex-wrap gap-1.5">
        {h.has_emergency && (
          <span className="chip bg-red-50 text-red-700"><Siren className="size-3" aria-hidden />{t("hospital.emergency")}</span>
        )}
        {h.departments.slice(0, 5).map((s) => (
          <span key={s.id} className="chip bg-brand-50 text-brand-700">{specialtyName(s, lang)}</span>
        ))}
        {h.departments.length > 5 && <span className="chip bg-slate-100 text-slate-600">+{h.departments.length - 5}</span>}
      </div>
      <div className="mt-auto flex flex-wrap gap-2">
        <Link href={`/hospitals/${h.id}`} className="btn-primary flex-1">{t("doctor.viewProfile")}</Link>
        <a href={h.maps_url} target="_blank" rel="noopener noreferrer" className="btn-outline" aria-label={t("hospital.directions")}>
          <Navigation className="size-4" aria-hidden />
        </a>
        {h.phone && (
          <a href={`tel:${h.phone}`} className="btn-outline" aria-label={t("hospital.call")}>
            <Phone className="size-4" aria-hidden />
          </a>
        )}
      </div>
    </article>
  );
}
