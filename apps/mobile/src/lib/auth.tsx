import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { TokenResponse, User } from "@shared/types";
import { api, getToken, loadToken, onTokenChange, setToken } from "./api";

interface Auth {
  user: User | null;
  ready: boolean; // false until the saved session has been checked
  signIn: (t: TokenResponse) => Promise<void>;
  signOut: () => Promise<void>;
  refresh: () => Promise<void>;
}

const AuthContext = createContext<Auth | null>(null);

async function fetchMe(): Promise<User | null> {
  try {
    return await api<User>("/auth/me");
  } catch {
    return null;
  }
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);

  const refresh = useCallback(async () => {
    setUser(await fetchMe());
    setReady(true);
  }, []);

  useEffect(() => {
    loadToken().then((t) => (t ? refresh() : setReady(true)));
    // A 401 anywhere clears the token; drop the user with it.
    return onTokenChange(() => {
      if (!getToken()) setUser(null);
    });
  }, [refresh]);

  const signIn = useCallback(async (t: TokenResponse) => {
    await setToken(t.access_token);
    setUser(t.user);
    setReady(true);
  }, []);

  const signOut = useCallback(async () => {
    try {
      await api("/auth/logout", { method: "POST" });
    } catch {
      /* token may already be invalid */
    }
    await setToken(null);
    setUser(null);
  }, []);

  const value = useMemo<Auth>(() => ({ user, ready, signIn, signOut, refresh }), [user, ready, signIn, signOut, refresh]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): Auth {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
