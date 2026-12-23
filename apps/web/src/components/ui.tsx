"use client";

import { AlertCircle, BadgeCheck, CheckCircle2, Info, Loader2 } from "lucide-react";
import { useI18n } from "@/lib/i18n";

export function Spinner({ label }: { label?: string }) {
  const { t } = useI18n();
  return (
    <div className="flex items-center justify-center gap-2 py-12 text-slate-500" role="status">
      <Loader2 className="size-5 animate-spin" aria-hidden />
      <span>{label ?? t("common.loading")}</span>
    </div>
  );
}

export function Alert({
  kind = "error",
  children,
  onRetry,
}: {
  kind?: "error" | "success" | "info";
  children: React.ReactNode;
  onRetry?: () => void;
}) {
  const { t } = useI18n();
  const styles = {
    error: "border-red-200 bg-red-50 text-red-800",
    success: "border-emerald-200 bg-emerald-50 text-emerald-800",
    info: "border-brand-200 bg-brand-50 text-navy-800",
  }[kind];
  const Icon = { error: AlertCircle, success: CheckCircle2, info: Info }[kind];
  return (
    <div className={`flex items-start gap-3 rounded-xl border px-4 py-3 text-sm ${styles}`} role={kind === "error" ? "alert" : "status"}>
      <Icon className="mt-0.5 size-4 shrink-0" aria-hidden />
      <div className="flex-1">{children}</div>
      {onRetry && (
        <button onClick={onRetry} className="shrink-0 font-semibold underline underline-offset-2">
          {t("common.retry")}
        </button>
      )}
    </div>
  );
}

export function VerifiedBadge() {
  const { t } = useI18n();
  return (
    <span className="chip bg-emerald-50 text-emerald-700" title="Credentials checked by Aarogya Connect">
      <BadgeCheck className="size-3.5" aria-hidden /> {t("doctor.verified")}
    </span>
  );
}

const STATUS_STYLES: Record<string, string> = {
  requested: "bg-amber-50 text-amber-800",
  rescheduled: "bg-amber-50 text-amber-800",
  confirmed: "bg-emerald-50 text-emerald-700",
  completed: "bg-slate-100 text-slate-700",
  cancelled: "bg-red-50 text-red-700",
  no_show: "bg-red-50 text-red-700",
  pending: "bg-amber-50 text-amber-800",
  verified: "bg-emerald-50 text-emerald-700",
  rejected: "bg-red-50 text-red-700",
  suspended: "bg-red-50 text-red-700",
};

export function StatusBadge({ status, label }: { status: string; label?: string }) {
  return <span className={`chip ${STATUS_STYLES[status] ?? "bg-slate-100 text-slate-700"}`}>{label ?? status}</span>;
}

export function EmptyState({ children, action }: { children: React.ReactNode; action?: React.ReactNode }) {
  return (
    <div className="card flex flex-col items-center gap-4 px-6 py-14 text-center text-slate-600">
      <p className="max-w-md">{children}</p>
      {action}
    </div>
  );
}

export function PageHeader({ title, subtitle, children }: { title: string; subtitle?: string; children?: React.ReactNode }) {
  return (
    <div className="border-b border-slate-200/70 bg-gradient-to-b from-brand-50 to-transparent">
      <div className="container-page py-8 sm:py-10">
        <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">{title}</h1>
        {subtitle && <p className="mt-2 max-w-2xl text-slate-600">{subtitle}</p>}
        {children}
      </div>
    </div>
  );
}
