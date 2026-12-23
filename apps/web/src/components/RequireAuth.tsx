"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import { useAuth } from "@/lib/auth";
import { Alert, Spinner } from "./ui";

/** Client-side gate for signed-in pages. The API enforces every permission; this only routes the user. */
export function RequireAuth({ roles, children }: { roles?: string[]; children: React.ReactNode }) {
  const { user, ready, hasRole } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (ready && !user) router.replace(`/login?next=${encodeURIComponent(pathname)}`);
  }, [ready, user, router, pathname]);

  if (!ready || !user) return <Spinner />;
  if (roles && !hasRole(...roles)) {
    return <div className="container-page py-10"><Alert>You do not have access to this page.</Alert></div>;
  }
  return <>{children}</>;
}
