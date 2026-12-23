"use client";

import { Ambulance, Brain, HeartPulse, Phone, Siren } from "lucide-react";
import Link from "next/link";
import { useI18n } from "@/lib/i18n";

const NUMBERS = [
  { n: "112", en: "National emergency number (police, fire, ambulance)", hi: "राष्ट्रीय आपातकालीन नंबर (पुलिस, अग्निशमन, एम्बुलेंस)", icon: Siren },
  { n: "108", en: "Emergency ambulance (most states)", hi: "आपातकालीन एम्बुलेंस (अधिकांश राज्य)", icon: Ambulance },
  { n: "102", en: "Ambulance for pregnant women and infants", hi: "गर्भवती महिलाओं और शिशुओं के लिए एम्बुलेंस", icon: HeartPulse },
  { n: "14416", en: "Tele-MANAS mental health support, 24×7", hi: "टेली-मानस मानसिक स्वास्थ्य सहायता, 24×7", icon: Brain },
];

const SIGNS = {
  en: [
    "Chest pain or pressure lasting more than a few minutes",
    "Sudden weakness or numbness of the face, arm or leg, slurred speech or confusion",
    "Severe difficulty breathing, or blue lips",
    "Unconsciousness, a seizure, or not responding normally",
    "Heavy bleeding that does not stop with pressure",
    "Severe burns, a serious injury or a road accident",
    "Thoughts of harming yourself or ending your life",
  ],
  hi: [
    "सीने में दर्द या दबाव जो कुछ मिनट से अधिक रहे",
    "चेहरे, हाथ या पैर में अचानक कमज़ोरी या सुन्नपन, अस्पष्ट बोली या भ्रम",
    "साँस लेने में गंभीर कठिनाई, या होंठ नीले पड़ना",
    "बेहोशी, दौरा पड़ना, या सामान्य रूप से प्रतिक्रिया न देना",
    "दबाने पर भी न रुकने वाला भारी रक्तस्राव",
    "गंभीर जलन, गंभीर चोट या सड़क दुर्घटना",
    "ख़ुद को नुकसान पहुँचाने या जीवन समाप्त करने के विचार",
  ],
};

export function EmergencyView() {
  const { t, lang } = useI18n();
  return (
    <div className="container-page max-w-4xl py-10">
      <div className="rounded-[var(--radius-card)] bg-red-700 p-8 text-white">
        <h1 className="text-3xl font-bold">{t("nav.emergency")}</h1>
        <p className="mt-2 text-lg text-red-50">{t("emergency.strip")}</p>
        <a href="tel:112" className="btn mt-6 bg-white px-6 py-3 text-lg text-red-700 hover:bg-red-50">
          <Phone className="size-5" aria-hidden /> {t("emergency.call")}
        </a>
      </div>

      <ul className="mt-8 grid gap-4 sm:grid-cols-2">
        {NUMBERS.map(({ n, icon: Icon, ...label }) => (
          <li key={n}>
            <a href={`tel:${n}`} className="card flex items-center gap-4 p-5 hover:border-red-200">
              <span className="grid size-12 place-items-center rounded-xl bg-red-50 text-red-700"><Icon className="size-6" aria-hidden /></span>
              <span>
                <span className="block text-2xl font-bold">{n}</span>
                <span className="text-sm text-slate-600">{label[lang]}</span>
              </span>
            </a>
          </li>
        ))}
      </ul>

      <section className="card mt-8 p-6">
        <h2 className="text-xl font-bold">{lang === "hi" ? "तुरंत मदद लें अगर किसी को:" : "Call for help immediately if someone has:"}</h2>
        <ul className="mt-4 list-disc space-y-2 pl-5 text-slate-700">
          {SIGNS[lang].map((s) => <li key={s}>{s}</li>)}
        </ul>
        <p className="mt-6 text-sm text-slate-600">
          {lang === "hi" ? "नज़दीकी आपातकालीन सेवा वाला अस्पताल खोजें:" : "Find a nearby hospital with emergency services:"}{" "}
          <Link href="/hospitals?emergency=true" className="font-semibold text-brand-700 hover:underline">{t("nav.hospitals")} →</Link>
        </p>
      </section>
    </div>
  );
}
