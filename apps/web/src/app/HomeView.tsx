"use client";

import { ArrowRight, BadgeCheck, BookOpen, BookOpenCheck, Bot, Hospital, MapPin, Pill, Search, ShieldCheck, Shuffle, Siren, Stethoscope } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { SpecialtyIcon, specialtyName } from "@/components/cards";
import { api } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import type { ArticleCard, Page, Specialty } from "@/lib/types";

export function HomeView() {
  const { t, lang } = useI18n();
  const router = useRouter();
  const [q, setQ] = useState("");
  const [city, setCity] = useState("");
  const [specialties, setSpecialties] = useState<Specialty[]>([]);
  const [articles, setArticles] = useState<ArticleCard[]>([]);

  useEffect(() => {
    api<Specialty[]>("/specialties").then(setSpecialties).catch(() => setSpecialties([]));
  }, []);
  useEffect(() => {
    api<Page<ArticleCard>>("/articles", { query: { lang, page_size: 3 } })
      .then((p) => setArticles(p.items))
      .catch(() => setArticles([]));
  }, [lang]);

  function go(kind: "doctors" | "hospitals") {
    const params = new URLSearchParams();
    if (q.trim()) params.set("q", q.trim());
    if (city.trim()) params.set("city", city.trim());
    router.push(`/${kind}${params.size ? `?${params}` : ""}`);
  }

  return (
    <>
      {/* Hero */}
      <section className="relative overflow-hidden bg-gradient-to-br from-brand-50 via-white to-brand-50">
        <div className="pointer-events-none absolute -right-24 -top-24 size-96 rounded-full bg-brand-100/60 blur-3xl" aria-hidden />
        <div className="container-page relative grid items-center gap-10 py-14 sm:py-20 lg:grid-cols-[1.2fr_1fr]">
          <div>
            <p className="mb-4 inline-flex items-center gap-2 rounded-full bg-white px-3 py-1 text-sm font-medium text-brand-700 shadow-sm">
              <ShieldCheck className="size-4" aria-hidden /> {t("brand.tagline")}
            </p>
            <h1 className="text-4xl font-bold leading-tight tracking-tight sm:text-5xl">{t("home.title")}</h1>
            <p className="mt-4 max-w-xl text-lg text-slate-600">{t("home.subtitle")}</p>

            <form
              className="card mt-8 flex flex-col gap-2 p-2 sm:flex-row"
              onSubmit={(e) => { e.preventDefault(); go("doctors"); }}
              role="search"
            >
              <label className="relative flex-1">
                <span className="sr-only">{t("home.searchPlaceholder")}</span>
                <Search className="pointer-events-none absolute left-3 top-1/2 size-5 -translate-y-1/2 text-slate-400" aria-hidden />
                <input className="input border-transparent pl-10 focus:ring-0" placeholder={t("home.searchPlaceholder")}
                  value={q} onChange={(e) => setQ(e.target.value)} />
              </label>
              <label className="relative sm:w-40">
                <span className="sr-only">{t("home.cityPlaceholder")}</span>
                <MapPin className="pointer-events-none absolute left-3 top-1/2 size-5 -translate-y-1/2 text-slate-400" aria-hidden />
                <input className="input border-transparent pl-10 focus:ring-0 sm:border-l sm:border-l-slate-200" placeholder={t("home.cityPlaceholder")}
                  value={city} onChange={(e) => setCity(e.target.value)} />
              </label>
              <button type="submit" className="btn-primary">{t("home.findDoctor")}</button>
            </form>
            <div className="mt-3 flex flex-wrap gap-2 text-sm">
              <button onClick={() => go("hospitals")} className="btn-outline py-1.5 text-sm">
                <Hospital className="size-4" aria-hidden /> {t("home.findHospital")}
              </button>
              <Link href="/emergency" className="btn-outline py-1.5 text-sm text-red-700 hover:border-red-600 hover:text-red-700">
                <Siren className="size-4" aria-hidden /> {t("nav.emergency")}
              </Link>
            </div>
          </div>

          <div className="hidden lg:block">
            <div className="card space-y-4 p-6">
              {[
                { icon: BadgeCheck, title: t("home.trust1"), body: t("home.trust1b") },
                { icon: ShieldCheck, title: t("home.trust2"), body: t("home.trust2b") },
                { icon: BookOpenCheck, title: t("home.trust3"), body: t("home.trust3b") },
              ].map(({ icon: Icon, title, body }) => (
                <div key={title} className="flex gap-4">
                  <div className="grid size-11 shrink-0 place-items-center rounded-xl bg-brand-50 text-brand-600">
                    <Icon className="size-5" aria-hidden />
                  </div>
                  <div>
                    <h2 className="font-semibold">{title}</h2>
                    <p className="text-sm text-slate-600">{body}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Health tools */}
      <section className="container-page pt-14">
        <h2 className="mb-6 text-2xl font-bold tracking-tight">{t("home.tools")}</h2>
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { href: "/symptom-checker", icon: Stethoscope, title: t("home.tool.symptoms"), body: t("home.tool.symptomsB") },
            { href: "/conditions", icon: BookOpen, title: t("home.tool.conditions"), body: t("home.tool.conditionsB") },
            { href: "/medicines", icon: Pill, title: t("home.tool.medicines"), body: t("home.tool.medicinesB") },
            { href: "/medicines/interactions", icon: Shuffle, title: t("home.tool.interactions"), body: t("home.tool.interactionsB") },
          ].map(({ href, icon: Icon, title, body }) => (
            <li key={href}>
              <Link href={href} className="card group flex h-full flex-col p-6 transition hover:-translate-y-0.5 hover:border-brand-200">
                <span className="grid size-12 place-items-center rounded-2xl bg-brand-50 text-brand-600 transition group-hover:bg-brand-600 group-hover:text-white">
                  <Icon className="size-6" aria-hidden />
                </span>
                <h3 className="mt-4 font-semibold group-hover:text-brand-700">{title}</h3>
                <p className="mt-1 text-sm text-slate-600">{body}</p>
                <ArrowRight className="mt-auto size-4 self-end text-brand-700" aria-hidden />
              </Link>
            </li>
          ))}
        </ul>
      </section>

      {/* Specialties */}
      <section className="container-page py-14">
        <div className="mb-6 flex items-end justify-between">
          <h2 className="text-2xl font-bold tracking-tight">{t("home.explore")}</h2>
          <Link href="/doctors" className="text-sm font-semibold text-brand-700 hover:underline">{t("home.viewAll")} →</Link>
        </div>
        <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
          {specialties.map((s) => (
            <li key={s.id}>
              <Link href={`/doctors?specialty=${s.slug}`}
                className="card group flex h-full flex-col items-center gap-3 px-3 py-5 text-center transition hover:-translate-y-0.5 hover:border-brand-200">
                <span className="grid size-12 place-items-center rounded-2xl bg-brand-50 text-brand-600 transition group-hover:bg-brand-600 group-hover:text-white">
                  <SpecialtyIcon icon={s.icon} className="size-6" />
                </span>
                <span className="text-sm font-medium">{specialtyName(s, lang)}</span>
              </Link>
            </li>
          ))}
        </ul>
      </section>

      {/* AI assistant + articles */}
      <section className="container-page grid gap-6 pb-6 lg:grid-cols-[1fr_2fr]">
        <div className="relative overflow-hidden rounded-[var(--radius-card)] bg-navy-800 p-7 text-white">
          <div className="absolute -bottom-16 -right-16 size-56 rounded-full bg-brand-600/40 blur-2xl" aria-hidden />
          <div className="relative">
            <span className="grid size-12 place-items-center rounded-2xl bg-white/10"><Bot className="size-6" aria-hidden /></span>
            <h2 className="mt-5 text-xl font-bold">{t("home.assistantTitle")}</h2>
            <p className="mt-2 text-sm text-slate-300">{t("home.assistantBody")}</p>
            <span className="chip mt-5 bg-white/10 text-brand-100">{t("home.assistantSoon")}</span>
          </div>
        </div>

        <div>
          <div className="mb-4 flex items-end justify-between">
            <h2 className="text-2xl font-bold tracking-tight">{t("home.articles")}</h2>
            <Link href="/health" className="text-sm font-semibold text-brand-700 hover:underline">{t("home.viewAll")} →</Link>
          </div>
          <ul className="grid gap-4 sm:grid-cols-3">
            {articles.map((a) => (
              <li key={a.id}>
                <Link href={`/health/${a.slug}`} className="card group flex h-full flex-col p-5 transition hover:border-brand-200">
                  <span className="chip w-fit bg-brand-50 text-brand-700">{t("health.reviewed")}</span>
                  <h3 className="mt-3 font-semibold group-hover:text-brand-700">{a.title}</h3>
                  <p className="mt-2 line-clamp-3 text-sm text-slate-600">{a.summary}</p>
                  <span className="mt-auto flex items-center gap-1 pt-4 text-sm font-semibold text-brand-700">
                    {lang === "hi" ? "पढ़ें" : "Read"} <ArrowRight className="size-4" aria-hidden />
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      </section>
    </>
  );
}
