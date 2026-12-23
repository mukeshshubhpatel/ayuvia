// API client: same behaviour and error messages as the website's (apps/web/src/lib/api.ts).
import { API_URL } from "./config";
import { readItem, writeItem } from "./storage";

const TOKEN_KEY = "ac_token";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

// The token is read once at start-up and then kept in memory, so requests never wait on storage.
let token: string | null = null;
const listeners = new Set<() => void>();

export async function loadToken(): Promise<string | null> {
  token = await readItem(TOKEN_KEY);
  return token;
}

export function getToken(): string | null {
  return token;
}

export async function setToken(value: string | null): Promise<void> {
  token = value;
  listeners.forEach((l) => l());
  await writeItem(TOKEN_KEY, value);
}

export function onTokenChange(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

function messageFrom(body: unknown, status: number): string {
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail: unknown }).detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail.length) {
      return detail
        .map((d: { msg?: string }) => (d.msg ?? "").replace(/^Value error, /, ""))
        .filter(Boolean)
        .join(". ");
    }
    if (detail && typeof detail === "object" && "message" in detail) {
      const d = detail as { message: string; problems?: string[] };
      return d.problems?.length ? `${d.message}: ${d.problems.join("; ")}` : d.message;
    }
  }
  if (status === 0) return "Cannot reach the server. Check your internet connection.";
  return "Something went wrong. Please try again.";
}

export type Query = Record<string, string | number | boolean | null | undefined>;

export async function api<T>(
  path: string,
  opts: { method?: string; body?: unknown; query?: Query; headers?: Record<string, string> } = {},
): Promise<T> {
  const params = Object.entries(opts.query ?? {})
    .filter(([, v]) => v !== undefined && v !== null && v !== "")
    .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`)
    .join("&");
  const url = API_URL + path + (params ? `?${params}` : "");
  const headers: Record<string, string> = { Accept: "application/json", ...opts.headers };
  if (opts.body !== undefined) headers["Content-Type"] = "application/json";
  const sent = token;
  if (sent) headers.Authorization = `Bearer ${sent}`;

  // Phones lose signal: give up after 20 seconds rather than spin forever.
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 20_000);
  let res: Response;
  try {
    res = await fetch(url, {
      method: opts.method ?? "GET",
      headers,
      body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
      signal: controller.signal,
    });
  } catch {
    throw new ApiError(0, messageFrom(null, 0));
  } finally {
    clearTimeout(timer);
  }
  if (res.status === 401 && sent) await setToken(null); // expired, or signed out on another device
  if (res.status === 204) return undefined as T;
  const body = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(res.status, messageFrom(body, res.status));
  return body as T;
}

/** Random key for the Idempotency-Key header, so a retried booking is not booked twice. */
export function newIdempotencyKey(): string {
  const c = globalThis.crypto as Crypto | undefined;
  if (c?.randomUUID) return c.randomUUID();
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}-${Math.random().toString(36).slice(2)}`;
}
