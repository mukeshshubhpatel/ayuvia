/** Only allow same-site relative redirects (blocks ?next=https://evil.example). */
export function safeNext(next: string | null, fallback = "/account"): string {
  return next && next.startsWith("/") && !next.startsWith("//") ? next : fallback;
}

/** Where each kind of user lands after signing in. */
export function landingFor(roles: string[]): string {
  if (roles.includes("platform_admin") || roles.includes("content_reviewer")) return "/admin";
  if (roles.includes("doctor") || roles.includes("hospital_admin")) return "/provider";
  return "/account";
}
