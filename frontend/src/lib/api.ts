// Shared API client for the Django backend.
//
// Every backend response uses the standard envelope:
//   { success, message, data, errors }
// This module unwraps `data`, raises ApiError with `message`/`errors`,
// and transparently refreshes expired access tokens once.

export const API_BASE =
  process.env.NEXT_PUBLIC_DJANGO_API_URL ?? "http://localhost:8000";

const ACCESS_KEY = "astra_access";
const REFRESH_KEY = "astra_refresh";

export type FieldErrors = Record<string, string[]>;

export interface Envelope<T> {
  success: boolean;
  message: string;
  data: T | null;
  errors: FieldErrors | null;
}

export class ApiError extends Error {
  status: number;
  errors: FieldErrors | null;

  constructor(message: string, status: number, errors: FieldErrors | null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.errors = errors;
  }

  /** First error message for a field, or the general message. */
  fieldError(field: string): string | undefined {
    return this.errors?.[field]?.[0];
  }
}

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(ACCESS_KEY);
}

export function setTokens(access: string, refresh: string): void {
  window.localStorage.setItem(ACCESS_KEY, access);
  window.localStorage.setItem(REFRESH_KEY, refresh);
}

export function clearTokens(): void {
  window.localStorage.removeItem(ACCESS_KEY);
  window.localStorage.removeItem(REFRESH_KEY);
}

export function isAuthenticated(): boolean {
  return getAccessToken() !== null;
}

export interface CaptchaChallenge {
  id: string;
  svg: string;
}

/** Fetch a fresh login captcha challenge (GET /api/v1/auth/captcha/). */
export async function fetchCaptcha(): Promise<CaptchaChallenge> {
  const res = await fetch(`${API_BASE}/api/v1/auth/captcha/`);
  const body = await parseEnvelope<CaptchaChallenge>(res);
  if (!res.ok || !body.success || !body.data) {
    throw new ApiError(
      body.message || "Could not load captcha",
      res.status,
      body.errors,
    );
  }
  return body.data;
}

async function parseEnvelope<T>(res: Response): Promise<Envelope<T>> {
  try {
    return await res.json();
  } catch {
    return { success: res.ok, message: res.statusText, data: null, errors: null };
  }
}

/** Attempt one access-token refresh using the stored refresh token. */
async function tryRefresh(): Promise<boolean> {
  const refresh =
    typeof window !== "undefined"
      ? window.localStorage.getItem(REFRESH_KEY)
      : null;
  if (!refresh) return false;

  const res = await fetch(`${API_BASE}/api/v1/auth/jwt/refresh/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh }),
  });
  if (!res.ok) return false;

  // TokenRefreshView returns a raw payload ({access, refresh?}), not the envelope.
  const body = (await res.json()) as { access?: string; refresh?: string };
  if (!body.access) return false;
  window.localStorage.setItem(ACCESS_KEY, body.access);
  if (body.refresh) window.localStorage.setItem(REFRESH_KEY, body.refresh);
  return true;
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
  allowRetry = true,
): Promise<T> {
  const headers = new Headers(options.headers);
  const token = getAccessToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });

  // Access token expired — refresh once and replay the original request.
  if (res.status === 401 && allowRetry && (await tryRefresh())) {
    return apiFetch<T>(path, options, false);
  }
  if (res.status === 401 && !allowRetry) {
    clearTokens();
  }

  const body = await parseEnvelope(res);
  if (!res.ok || !body.success) {
    throw new ApiError(
      body.message || `Request failed (${res.status})`,
      res.status,
      body.errors,
    );
  }
  return body.data as T;
}
