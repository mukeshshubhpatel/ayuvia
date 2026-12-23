"use client";

import { Menu, Phone, X } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { Logo } from "./Logo";

export function Header() {
  const { t, lang, setLang } = useI18n();
  const { user, ready, hasRole, signOut } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [open, setOpen] = useState(false);

  const links = [
    { href: "/doctors", label: t("nav.doctors") },
    { href: "/hospitals", label: t("nav.hospitals") },
    { href: "/symptom-checker", label: t("nav.symptoms") },
    { href: "/conditions", label: t("nav.conditions") },
    { href: "/medicines", label: t("nav.medicines") },
    { href: "/health", label: t("nav.health") },
  ];
  if (hasRole("doctor", "hospital_admin")) links.push({ href: "/provider", label: t("nav.provider") });
  if (hasRole("platform_admin", "content_reviewer")) links.push({ href: "/admin", label: t("nav.admin") });

  const isActive = (href: string) => pathname === href || pathname.startsWith(href + "/");

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200/70 bg-white/90 backdrop-blur">
      <div className="bg-navy-800 text-white">
        <div className="container-page flex items-center justify-between gap-3 py-1.5 text-[13px]">
          <p className="truncate">{t("emergency.strip")}</p>
          <a href="tel:112" className="flex shrink-0 items-center gap-1.5 rounded-full bg-white/10 px-3 py-0.5 font-semibold hover:bg-white/20">
            <Phone className="size-3.5" aria-hidden /> {t("emergency.call")}
          </a>
        </div>
      </div>

      <nav className="container-page flex h-16 items-center gap-4" aria-label="Main">
        <Link href="/" className="shrink-0" onClick={() => setOpen(false)}>
          <Logo />
        </Link>

        <ul className="hidden items-center gap-0.5 xl:flex">
          {links.map((l) => (
            <li key={l.href}>
              <Link
                href={l.href}
                className={`whitespace-nowrap rounded-lg px-2.5 py-2 text-[15px] font-medium transition ${
                  isActive(l.href) ? "bg-brand-50 text-brand-700" : "text-navy-700 hover:text-brand-700"
                }`}
              >
                {l.label}
              </Link>
            </li>
          ))}
        </ul>

        <div className="ml-auto flex items-center gap-2">
          <div className="flex rounded-full border border-slate-200 p-0.5 text-sm" role="group" aria-label="Language">
            {(["en", "hi"] as const).map((l) => (
              <button
                key={l}
                onClick={() => setLang(l)}
                aria-pressed={lang === l}
                className={`rounded-full px-2.5 py-1 font-medium transition ${
                  lang === l ? "bg-brand-600 text-white" : "text-navy-700 hover:text-brand-700"
                }`}
              >
                {l === "en" ? "EN" : "हिंदी"}
              </button>
            ))}
          </div>

          <div className="hidden items-center gap-2 xl:flex">
            {ready && !user && (
              <>
                <Link href="/login" className="btn-ghost whitespace-nowrap">{t("nav.login")}</Link>
                <Link href="/register" className="btn-primary whitespace-nowrap">{t("nav.register")}</Link>
              </>
            )}
            {ready && user && (
              <>
                <Link href="/account" className="btn-ghost">
                  <span className="grid size-7 place-items-center rounded-full bg-brand-100 text-sm font-bold text-brand-700">
                    {user.full_name.charAt(0)}
                  </span>
                  {t("nav.account")}
                </Link>
                <button
                  className="btn-outline"
                  onClick={async () => {
                    await signOut();
                    router.push("/");
                  }}
                >
                  {t("nav.logout")}
                </button>
              </>
            )}
          </div>

          <button className="btn-ghost p-2 xl:hidden" onClick={() => setOpen(!open)} aria-expanded={open} aria-label="Menu">
            {open ? <X className="size-5" /> : <Menu className="size-5" />}
          </button>
        </div>
      </nav>

      {open && (
        <div className="border-t border-slate-200 bg-white xl:hidden">
          <ul className="container-page flex flex-col py-2">
            {links.map((l) => (
              <li key={l.href}>
                <Link href={l.href} onClick={() => setOpen(false)} className="block rounded-lg px-3 py-3 font-medium hover:bg-brand-50">
                  {l.label}
                </Link>
              </li>
            ))}
            {ready && !user && (
              <>
                <li><Link href="/login" onClick={() => setOpen(false)} className="block rounded-lg px-3 py-3 font-medium hover:bg-brand-50">{t("nav.login")}</Link></li>
                <li><Link href="/register" onClick={() => setOpen(false)} className="block rounded-lg px-3 py-3 font-semibold text-brand-700 hover:bg-brand-50">{t("nav.register")}</Link></li>
              </>
            )}
            {ready && user && (
              <>
                <li><Link href="/account" onClick={() => setOpen(false)} className="block rounded-lg px-3 py-3 font-medium hover:bg-brand-50">{t("nav.account")}</Link></li>
                <li>
                  <button className="w-full rounded-lg px-3 py-3 text-left font-medium hover:bg-brand-50"
                    onClick={async () => { setOpen(false); await signOut(); router.push("/"); }}>
                    {t("nav.logout")}
                  </button>
                </li>
              </>
            )}
          </ul>
        </div>
      )}
    </header>
  );
}

/** Static stand-in shown while the interactive header streams in. */
export function HeaderFallback() {
  return (
    <header className="sticky top-0 z-40 border-b border-slate-200/70 bg-white/90">
      <div className="h-[30px] bg-navy-800" />
      <div className="container-page flex h-16 items-center">
        <Logo />
      </div>
    </header>
  );
}
