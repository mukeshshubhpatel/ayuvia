"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState, useSyncExternalStore } from "react";
import { api, getToken, setToken } from "./api";
import type { TokenResponse, User } from "./types";

interface Auth {
  user: User | null;
  ready: boolean; // false until we know whether a saved session is valid
  signIn: (t: TokenResponse) => void;
  signOut: () => Promise<void>;
  refresh: () => Promise<void>;
  hasRole: (...roles: string[]) => boolean;
}

const AuthContext = createContext<Auth | null>(null);

async function fetchMe(): Promise<User | null> {
  if (!getToken()) return null;
  try {
    return await api<User>("/auth/me");
  } catch {
    return null;
  }
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);

  const refresh = useCallback(
    () =>
      fetchMe().then((u) => {
        setUser(u);
        setReady(true);
      }),
    [],
  );

  useEffect(() => {
    refresh();
    const onChange = () => {
      if (!getToken()) setUser(null);
    };
    window.addEventListener("ac-auth", onChange);
    return () => window.removeEventListener("ac-auth", onChange);
  }, [refresh]);

  const signIn = useCallback((t: TokenResponse) => {
    setToken(t.access_token);
    setUser(t.user);
    setReady(true);
  }, []);

  const signOut = useCallback(async () => {
    try {
      await api("/auth/logout", { method: "POST" });
    } catch {
      /* token may already be invalid */
    }
    setToken(null);
    setUser(null);
  }, []);

  const value = useMemo<Auth>(
    () => ({
      user,
      ready,
      signIn,
      signOut,
      refresh,
      hasRole: (...roles) => !!user && roles.some((r) => user.roles.includes(r)),
    }),
    [user, ready, signIn, signOut, refresh],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

const noSubscribe = () => () => {};

/**
 * The session check can finish while parts of the page are still hydrating. Until this component has
 * hydrated, report "not ready" so it renders exactly what the server sent (no session known yet).
 */
export function useAuth(): Auth {
  const ctx = useContext(AuthContext);
  const hydrated = useSyncExternalStore(noSubscribe, () => true, () => false);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return hydrated ? ctx : { ...ctx, user: null, ready: false, hasRole: () => false };
}
