"use client";

import { ArrowLeft, Check, Hospital as HospitalIcon, Mail, MapPin, Navigation, Phone, Siren } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { DoctorCardView, SpecialtyIcon, specialtyName } from "@/components/cards";
import { Alert, Spinner, VerifiedBadge } from "@/components/ui";
import { titleCase } from "@/lib/format";
import { useI18n } from "@/lib/i18n";
import type { HospitalDetail } from "@/lib/types";
import { useApi } from "@/lib/useApi";

export function HospitalProfile() {
  const { id } = useParams<{ id: string }>();
  const { t, lang } = useI18n();
  const { data: h, error, reload } = useApi<HospitalDetail>(`/hospitals/${id}`);

  if (error) return <div className="container-page py-10"><Alert onRetry={reload}>{error}</Alert></div>;
  if (!h) return <Spinner />;

  return (
    <>
      <div className="bg-gradient-to-br from-navy-800 to-navy-900 text-white">
        <div className="container-page py-10">
          <Link href="/hospitals" className="mb-6 inline-flex items-center gap-1.5 text-sm text-slate-300 hover:text-white">
            <ArrowLeft className="size-4" aria-hidden /> {t("nav.hospitals")}
          </Link>
          <div className="flex flex-col gap-5 sm:flex-row sm:items-center">
            <div className="grid size-16 shrink-0 place-items-center rounded-2xl bg-white/10"><HospitalIcon className="size-8" aria-hidden /></div>
            <div className="flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">{h.name}</h1>
                {h.verification_status === "verified" && <VerifiedBadge />}
              </div>
              <p className="mt-1 flex items-center gap-1.5 text-slate-300">
                <MapPin className="size-4" aria-hidden /> {h.address}, {h.city}, {h.state} {h.postal_code}
              </p>
            </div>
            <div className="flex gap-2">
              <a href={h.maps_url} target="_blank" rel="noopener noreferrer" className="btn bg-white text-navy-800 hover:bg-brand-50">
                <Navigation className="size-4" aria-hidden /> {t("hospital.directions")}
              </a>
              {h.phone && (
                <a href={`tel:${h.phone}`} className="btn border border-white/30 text-white hover:bg-white/10">
                  <Phone className="size-4" aria-hidden /> {t("hospital.call")}
                </a>
              )}
            </div>
          </div>
        </div>
      </div>

      <div className="container-page grid gap-8 py-8 lg:grid-cols-[1fr_320px]">
        <div className="space-y-6">
          {h.description && <p className="text-slate-700">{h.description}</p>}
          <section>
            <h2 className="mb-4 text-xl font-bold">{t("hospital.doctors")}</h2>
            <ul className="space-y-4">
              {h.doctors.map((d) => <li key={d.id}><DoctorCardView d={d} /></li>)}
            </ul>
          </section>
        </div>

        <aside className="space-y-4">
          {h.has_emergency && (
            <div className="flex items-center gap-3 rounded-[var(--radius-card)] border border-red-200 bg-red-50 p-4 text-red-800">
              <Siren className="size-6 shrink-0" aria-hidden />
              <p className="font-semibold">{t("hospital.emergency")}</p>
            </div>
          )}
          <section className="card p-5">
            <h2 className="mb-3 font-semibold">{t("hospital.departments")}</h2>
            <ul className="space-y-2">
              {h.departments.map((s) => (
                <li key={s.id}>
                  <Link href={`/doctors?specialty=${s.slug}&city=${encodeURIComponent(h.city)}`} className="flex items-center gap-2.5 text-sm hover:text-brand-700">
                    <span className="grid size-8 place-items-center rounded-lg bg-brand-50 text-brand-600"><SpecialtyIcon icon={s.icon} className="size-4" /></span>
                    {specialtyName(s, lang)}
                  </Link>
                </li>
              ))}
            </ul>
          </section>
          {h.facilities.length > 0 && (
            <section className="card p-5">
              <h2 className="mb-3 font-semibold">{t("hospital.facilities")}</h2>
              <ul className="grid grid-cols-2 gap-2 text-sm">
                {h.facilities.map((f) => (
                  <li key={f} className="flex items-center gap-1.5"><Check className="size-4 text-brand-600" aria-hidden />{titleCase(f)}</li>
                ))}
              </ul>
            </section>
          )}
          {h.email && (
            <a href={`mailto:${h.email}`} className="card flex items-center gap-2 p-4 text-sm hover:border-brand-200">
              <Mail className="size-4 text-brand-600" aria-hidden /> {h.email}
            </a>
          )}
        </aside>
      </div>
    </>
  );
}
