"use client";

import Link from "next/link";
import { useI18n } from "@/lib/i18n";
import { Logo } from "./Logo";

export function Footer() {
  const { t } = useI18n();
  return (
    <footer className="mt-20 bg-navy-900 text-slate-300">
      <div className="container-page grid gap-10 py-12 sm:grid-cols-2 lg:grid-cols-4">
        <div className="space-y-3">
          <Logo light />
          <p className="text-sm">{t("brand.tagline")}</p>
        </div>
        <div>
          <h2 className="mb-3 text-sm font-semibold text-white">Aarogya Connect</h2>
          <ul className="space-y-2 text-sm">
            <li><Link className="hover:text-white" href="/doctors">{t("nav.doctors")}</Link></li>
            <li><Link className="hover:text-white" href="/hospitals">{t("nav.hospitals")}</Link></li>
            <li><Link className="hover:text-white" href="/symptom-checker">{t("nav.symptoms")}</Link></li>
            <li><Link className="hover:text-white" href="/conditions">{t("nav.conditions")}</Link></li>
            <li><Link className="hover:text-white" href="/medicines">{t("nav.medicines")}</Link></li>
            <li><Link className="hover:text-white" href="/health">{t("nav.health")}</Link></li>
          </ul>
        </div>
        <div>
          <h2 className="mb-3 text-sm font-semibold text-white">{t("nav.emergency")}</h2>
          <ul className="space-y-2 text-sm">
            <li><a className="hover:text-white" href="tel:112">112 – National emergency</a></li>
            <li><a className="hover:text-white" href="tel:108">108 – Ambulance</a></li>
            <li><a className="hover:text-white" href="tel:14416">14416 – Tele-MANAS mental health</a></li>
            <li><Link className="hover:text-white" href="/emergency">{t("nav.emergency")} →</Link></li>
          </ul>
        </div>
        <p className="text-xs leading-relaxed text-slate-400">{t("health.disclaimer")}</p>
      </div>
      <div className="border-t border-white/10">
        <p className="container-page py-4 text-xs text-slate-400">
          © Aarogya Connect (working name). {t("common.demo")}
        </p>
      </div>
    </footer>
  );
}
