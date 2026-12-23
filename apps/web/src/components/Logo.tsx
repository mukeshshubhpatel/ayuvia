export function Logo({ light = false }: { light?: boolean }) {
  return (
    <span className="flex items-center gap-2.5">
      <svg viewBox="0 0 40 40" className="size-9" aria-hidden>
        <rect width="40" height="40" rx="11" fill="#087E8B" />
        <path d="M17 9h6v8h8v6h-8v8h-6v-8H9v-6h8z" fill="#fff" />
        <circle cx="31" cy="31" r="5" fill="#123B50" stroke="#fff" strokeWidth="2" />
      </svg>
      <span className="leading-tight">
        <span className={`block text-[17px] font-bold tracking-tight ${light ? "text-white" : "text-navy-800"}`}>
          Aarogya <span className={light ? "text-brand-200" : "text-brand-600"}>Connect</span>
        </span>
      </span>
    </span>
  );
}
