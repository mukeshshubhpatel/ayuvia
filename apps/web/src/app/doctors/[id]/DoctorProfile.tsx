"use client";

import { ArrowLeft, Hospital as HospitalIcon, Languages, MapPin, ShieldCheck } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { Avatar, specialtyName } from "@/components/cards";
import { Alert, Spinner, VerifiedBadge } from "@/components/ui";
import { fmtDate, fmtInr } from "@/lib/format";
import { languageName, useI18n } from "@/lib/i18n";
import type { DoctorDetail } from "@/lib/types";
import { useApi } from "@/lib/useApi";
import { BookingWidget } from "./BookingWidget";

export function DoctorProfile() {
  const { id } = useParams<{ id: string }>();
  const { t, lang } = useI18n();
  const { data: doc, error, reload } = useApi<DoctorDetail>(`/doctors/${id}`);

  if (error) return <div className="container-page py-10"><Alert onRetry={reload}>{error}</Alert></div>;
  if (!doc) return <Spinner />;

  return (
    <div className="container-page py-8">
      <Link href="/doctors" className="mb-6 inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-brand-700">
        <ArrowLeft className="size-4" aria-hidden /> {t("nav.doctors")}
      </Link>

      <div className="grid gap-8 lg:grid-cols-[1fr_400px]">
        <div className="space-y-6">
          <section className="card flex flex-col gap-5 p-6 sm:flex-row">
            <Avatar name={doc.full_name} size="lg" />
            <div className="space-y-2">
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="text-2xl font-bold tracking-tight">{doc.full_name}</h1>
                {doc.verification_status === "verified" && <VerifiedBadge />}
              </div>
              <p className="text-slate-600">{doc.specialties.map((s) => specialtyName(s, lang)).join(", ")}</p>
              <p className="text-sm text-slate-600">{doc.qualification}</p>
              <ul className="flex flex-wrap gap-x-5 gap-y-1 pt-1 text-sm text-slate-600">
                {doc.experience_years != null && <li><strong className="text-navy-800">{doc.experience_years}</strong> {t("doctor.years")}</li>}
                {doc.city && <li className="flex items-center gap-1"><MapPin className="size-4" aria-hidden />{doc.city}, {doc.state}</li>}
                <li className="flex items-center gap-1">
                  <Languages className="size-4" aria-hidden />
                  {t("doctor.speaks")}: {doc.languages.map((l) => languageName(l, lang)).join(", ")}
                </li>
              </ul>
              {doc.consultation_fee_inr != null && (
                <p className="pt-1 text-sm">{t("doctor.fee")}: <strong>{fmtInr(doc.consultation_fee_inr, lang)}</strong></p>
              )}
            </div>
          </section>

          {doc.bio && (
            <section className="card p-6">
              <h2 className="mb-2 font-semibold">{t("doctor.about")}</h2>
              <p className="text-slate-700">{doc.bio}</p>
            </section>
          )}

          {doc.hospitals.length > 0 && (
            <section className="card p-6">
              <h2 className="mb-3 font-semibold">{t("doctor.practicesAt")}</h2>
              <ul className="space-y-3">
                {doc.hospitals.map((h) => (
                  <li key={h.id}>
                    <Link href={`/hospitals/${h.id}`} className="flex items-center gap-3 rounded-xl border border-slate-200 p-3 hover:border-brand-200">
                      <span className="grid size-10 place-items-center rounded-xl bg-navy-800 text-white"><HospitalIcon className="size-5" aria-hidden /></span>
                      <span>
                        <span className="block font-medium">{h.name}</span>
                        <span className="text-sm text-slate-600">{h.department ? `${h.department} · ` : ""}{h.city}</span>
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            </section>
          )}

          <section className="card flex gap-3 p-5 text-sm text-slate-600">
            <ShieldCheck className="size-5 shrink-0 text-emerald-600" aria-hidden />
            <p>
              {t("doctor.registration")}: <strong className="text-navy-800">{doc.registration_number}</strong>, {doc.registration_council}.
              {doc.verified_at && <> {t("doctor.verified")} {fmtDate(doc.verified_at, lang)}.</>}
            </p>
          </section>
        </div>

        <aside id="book" className="scroll-mt-28">
          <BookingWidget doctor={doc} />
        </aside>
      </div>
    </div>
  );
}
